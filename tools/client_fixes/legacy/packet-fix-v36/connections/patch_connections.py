"""Frame-scoped ownership for connecting, receiving login replies and dispatching events."""
from dataclasses import dataclass
from struct import pack


@dataclass(frozen=True)
class Frame:
    name: str
    local_size_site: int
    local_size: int
    saved_sp_site: int
    eh_cookie_site: int
    cookie_displacement: int
    unwind_map: int
    handlers: tuple
    polls: tuple

    @property
    def owner_offset(self):
        # The handler record occupies three dwords above the compiler's locals.
        return self.local_size + 16


FRAMES = (
    Frame("batch", 0x69071, 0x68, 0x69088, 0x10C684, -0x78, 0x1589E8,
          ((0x1589A4, (0x69411, 0x69425)),), (0x69265,)),
    Frame("reconnect", 0x6AA6C, 0x64, 0x6AA89, 0x10C83D, -0x74, 0x158BF0,
          ((0x158BAC, (0x6AF00, 0x6AF14)),), (0x6ACF7,)),
    Frame("tick", 0x6BBD1, 0x4C, 0x6BBE8, 0x10C988, -0x5C, 0x158E0C,
          ((0x158D8C, (0x6C1CD, 0x6C1E1)), (0x158D6C, (0x6C19D, 0x6C1B1)),
           (0x158D4C, (0x6C1E8, 0x6C1F9))), (0x6BDC8, 0x6BFA7)),
)


def arm_frame(ctx, frame, dispose):
    # Grow the locals before the saved nonvolatile registers. Keep the compiler's
    # frame pointer and every existing local at the original displacement.
    size = frame.local_size
    slot = f"[ebp - {frame.owner_offset:#x}]"
    ctx.replace(frame.local_size_site, b"\x83\xec"+bytes([size]), b"\x83\xec"+bytes([size+4]))
    d = frame.cookie_displacement
    ctx.replace(frame.eh_cookie_site, b"\x8b\x4a"+bytes([d & 255]), b"\x8b\x4a"+bytes([(d-4) & 255]))
    init = ctx.stub(frame.name+"_initialize_owner", f"""
        mov [ebp - 0x10], esp
        mov dword ptr {slot}, 0
        mov esi, ecx
        jmp {frame.saved_sp_site+5:#x}
    """)
    ctx.branch(frame.saved_sp_site, "8965f08bf1", init)
    cleanup = ctx.stub(frame.name+"_release_message", f"""
        mov ecx, {slot}
        test ecx, ecx
        jz done
        mov dword ptr {slot}, 0
        jmp {dispose:#x}
        done:
        ret
    """)
    poll = ctx.stub(frame.name+"_poll_owned", f"""
        call 0x46d0
        mov {slot}, eax
        ret
    """)
    for site in frame.polls:
        ctx.branch(site, b"\xe8"+pack("<i", 0x46D0-site-5), poll, call=True)

    # Raw control flow continues to use the compiler's legitimate unwind states.
    # The outermost unwind action and every catch entry release the frame owner.
    # Clearing the slot before deletion makes nested catches/rethrows idempotent.
    action = frame.unwind_map+4
    ctx.replace(action, bytes(4), pack("<I", ctx.base+cleanup))
    ctx.reloc(action)
    for handler_array, targets in frame.handlers:
        for index, original in enumerate(targets):
            entry = ctx.stub(f"{frame.name}_catch_{original:x}", f"""
                pushfd
                pushad
                call {cleanup:#x}
                popad
                popfd
                jmp {original:#x}
            """)
            pointer = handler_array + index*16 + 12
            ctx.replace(pointer, pack("<I", ctx.base+original), pack("<I", ctx.base+entry))
            ctx.reloc(pointer)
    return cleanup


def apply(ctx):
    dispose = ctx.labels["dispose_polled"]
    release_parts = ctx.labels["release_received_parts"]
    raw = ctx.stub("dispose_connection_reply", f"""
        push eax
        call {release_parts:#x}
        call 0x9fe0
        add esp, 4
        ret
    """)
    ack = ctx.stub("consume_connection_reply", f"""
        cmp word ptr [ecx], ax
        jne other
        lea eax, [ebx+0x34]
        call 0x8970
        call {raw:#x}
        jmp 0x6196
        other:
        mov eax, ecx
        call {raw:#x}
        jmp 0x61df
    """)
    ctx.branch(0x6189, "66390175518d4334e8da270000", ack)

    release = {frame.name:arm_frame(ctx, frame, dispose) for frame in FRAMES}
    for name, site, local in (("batch", 0x693C9, 0x30), ("tick", 0x6BF2A, 0x44)):
        notify=ctx.stub(name+"_notify_login", f"""
            call {release[name]:#x}
            push edi
            lea edx, [ebp-{local:#x}]
            push edx
            jmp {site+5:#x}
        """)
        ctx.branch(site, b"\x57\x8d\x55"+bytes([(-local)&255])+b"\x52", notify)
    reconnect=release["reconnect"]
    ok=ctx.stub("reconnect_success", f"call {reconnect:#x}; mov eax, 1; ret")
    ctx.branch(0x6AE1E, "b801000000", ok, call=True)
    error=ctx.stub("reconnect_result_code", f"""
        call 0x5f3f0
        push eax
        call {reconnect:#x}
        pop eax
        ret
    """)
    ctx.branch(0x6AE2B, "e8c045ffff", error, call=True)
    ctx.branch(0x6C000, "8b176a018bcf8b02ffd0", release["tick"], call=True)
