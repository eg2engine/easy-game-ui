"""Ownership of incoming Pan receive states and synchronously polled game messages."""
import struct


# These twelve contiguous virtual tables each have just the deleting destructor.
# Every nonzero offset below is initialized from ReceiveState::AppData by a
# constructor called only from the receive builder. Zero denotes a message that
# has no such member (several contain an integer ID at +8 instead).
FIRST_VTABLE = 0x14473C
CLASSES = (
    ("TheAvatarActivated", 0),
    ("TheAvatarDeactivated", 0),
    ("TheAvatarMoved", 0x20),
    ("NearOccupantTold", 0x0C),
    ("NearOccupantMoved", 0x18),
    ("ClientTold", 0x08),
    ("ClientToldAt", 0x10),
    ("ClientBoundTheAvatar", 0x08),
    ("ClientUnboundTheAvatar", 0),
    ("ClientNearOccupantMovedIn", 0x1C),
    ("ClientNearOccupantMovedOut", 0),
    ("ClientDisconnected", 0),
)


def apply(ctx):
    offsets = ctx.blob("received_field_offsets", bytes(offset for _, offset in CLASSES))
    # ECX is the message. EAX returns the member address or null. Match the
    # concrete vtable and do not interpret +8 in foreign or base messages.
    slot = ctx.stub("received_field_slot", f"""
        mov eax, [ecx]
        sub eax, {ctx.base + FIRST_VTABLE:#x}
        cmp eax, {(len(CLASSES)-1)*8}
        ja no_field
        test al, 7
        jnz no_field
        shr eax, 3
        movzx eax, byte ptr [eax+{ctx.base+offsets:#x}]
        test eax, eax
        jz no_field
        add eax, ecx
        ret
    no_field:
        xor eax, eax
        ret
    """)
    encoded_slot = bytes(ctx.code[slot-ctx.rva:])
    for target in (FIRST_VTABLE, offsets):
        address = struct.pack("<I", ctx.base+target)
        assert encoded_slot.count(address)==1
        ctx.reloc(slot+encoded_slot.index(address))

    # ECX is a non-null separately allocated AppData, never a writer's embedded
    # buffer. The original destructor deals with inline and external buffers.
    release_body = ctx.stub("release_received_body", """
        push ecx
        call 0x1750
        call 0x9fe0
        add esp, 4
        ret
    """)
    # EAX is a receive state. Detach the body before releasing it. The legacy
    # destructor is still responsible for fixed-field overflow storage at +214.
    release_parts = ctx.stub("release_received_parts", f"""
        mov ecx, [eax+0x220]
        test ecx, ecx
        jz fixed_fields
        push eax
        mov dword ptr [eax+0x220], 0
        call {release_body:#x}
        pop eax
    fixed_fields:
        jmp 0x80b0
    """)

    # EBX is the completed state; ESI is its new message, possibly null on
    # allocation failure. Some move messages are synthesized with a null body.
    # The owner changes only when the typed field contains the exact pointer.
    handoff = ctx.stub("finish_received_handoff", f"""
        cmp dword ptr [ebx+0x220], 0
        je finish
        test esi, esi
        jz finish
        mov ecx, esi
        call {slot:#x}
        test eax, eax
        jz finish
        mov edx, [ebx+0x220]
        cmp [eax], edx
        jne finish
        mov dword ptr [ebx+0x220], 0
    finish:
        mov eax, ebx
        jmp {release_parts:#x}
    """)
    ctx.branch(0x7129, "e8820f0000", handoff, call=True)

    # These call sites dispose incoming packets that never transferred a body:
    # decoder exception guard, internal control responses, discarded move, and
    # the auxiliary connection response. Stack-based send packets use the old
    # non-owning +80B0 path and are deliberately not changed.
    for site, original in (
        (0x65F9, "e8b21a0000"), (0x677E, "e82d190000"),
        (0x6CA6, "e805140000"), (0x70B2, "e8f90f0000"),
        (0x7605, "e8a60a0000"),
    ):
        ctx.branch(site, original, release_parts, call=True)

    # Connection::~Connection. A partial state remains here when the caller
    # disconnects between reads. The normal decoder error path already clears
    # +220 before publishing an error envelope.
    cancel = ctx.stub("release_pending_receive", f"""
        mov dword ptr [esi+8], 0
        jmp {release_parts:#x}
    """)
    ctx.branch(0x9B83, "e828e5ffff", cancel, call=True)

    # Four actual callers consume polled messages (game tick and three login
    # flows). The separate callback-worker mode has its own ownership/return-
    # value protocol. Leave that protocol and the shared base destructor intact.
    ctx.stub("dispose_polled", f"""
        test ecx, ecx
        jz null_message
        push esi
        mov esi, ecx
        call {slot:#x}
        test eax, eax
        jz delete_message
        mov ecx, [eax]
        test ecx, ecx
        jz delete_message
        mov dword ptr [eax], 0
        call {release_body:#x}
    delete_message:
        mov ecx, esi
        mov eax, [esi]
        push 1
        call dword ptr [eax]
        pop esi
        ret
    null_message:
        xor eax, eax
        ret
    """)
