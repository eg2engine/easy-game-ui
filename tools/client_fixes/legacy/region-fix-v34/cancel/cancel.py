"""Reclaim abandoned, partially initialized ordinary-region levels through the engine's two-pass teardown."""
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
import struct

FIRST = 0x59F000
SECOND = 0x59F100
ELIGIBILITY = 0x59F200
DETACH = 0x59F300
GUARD_ZONE = 0x59F500
GUARD_TERRAIN = 0x59F550
GUARD_SECTOR = 0x59F580
GUARD_LEVELINFO = 0x59F600
STATE = 0x404C14
GRID = 0x404C10
TERRAIN = 0x547A90
UNLOAD = 0x26C678
PURGE = 0x26C8B4

def apply(p):
    assembler = Ks(KS_ARCH_X86, KS_MODE_32)
    def emit(rva, text, pointers=()):
        code = bytes(assembler.asm(text, p.base+rva, as_bytes=True)[0]); p.emit(rva, code)
        for addr in pointers:
            value = struct.pack('<I',p.base+addr)
            assert value in code
            at = code.find(value)
            while at >= 0:
                p.reloc(rva+at); at=code.find(value,at+4)
    def hook(site, expected, dest):
        original=bytes.fromhex(expected)
        p.patch(site,original,b'\xe9'+struct.pack('<i',dest-site-5)+b'\x90'*(len(original)-5))
    def va(rva):return f'0x{p.base+rva:x}'

    # Input ECX = byte offset into DynamicLevels. Return EAX=1 for a stale candidate.
    # Frame check keeps separately invoked ordinary MapClear's behavior unchanged.
    # scan's loader frame stores four exact candidates as byte_offset + 1.
    emit(ELIGIBILITY, f"""
        xor eax,eax
        cmp dword ptr [ebp+4], {va(0xFA0F0)}
        je frame
        cmp dword ptr [ebp+4], {va(0x5A18F5)}
        jne done
    frame:
        push edx
        mov edx,[ebp]
        cmp dword ptr [edx-0x1a8],0
        jne overflow
        inc ecx
        cmp ecx,[edx-0x1c0]
        je finish
        cmp ecx,[edx-0x1bc]
        je finish
        cmp ecx,[edx-0x1b8]
        je finish
        cmp ecx,[edx-0x1b4]
        je finish
        inc eax
    finish:
        dec ecx
    overflow:
        pop edx
    done:
        ret
    """, (0xFA0F0,0x5A18F5))
    # Stage 0 never owns a published level. Stages 1..13 do, including a partially iterated
    # stage with a nonzero actor cursor. Stages outside this state machine retain native semantics.
    emit(FIRST, f"""
        lea ecx,[edx*4]
        mov eax,[ecx+{va(STATE)}]
        cmp eax,1000
        jne partial
        cmp dword ptr [ebp+4], {va(0x5A18F5)}
        je skip
        jmp native
    partial:
        dec eax
        cmp eax,12
        ja skip
        call {va(ELIGIBILITY)}
        test eax,eax
        jz skip
        call {va(DETACH)}
    native:
        jmp {va(0xeafd1)}
    skip:
        jmp {va(0xeb0c8)}
    """,(STATE,0x5A18F5))
    emit(SECOND,f"""
        mov ecx,eax
        mov eax,[ecx+{va(STATE)}]
        cmp eax,1000
        jne partial
        cmp dword ptr [ebp+4], {va(0x5A18F5)}
        je skip
        jmp native
    partial:
        cmp eax,1001
        je failure
        dec eax
        cmp eax,12
        ja skip
        call {va(ELIGIBILITY)}
        test eax,eax
        jz skip
    native:
        mov eax,ecx
        jmp {va(0xeb1af)}
    failure:
        cmp dword ptr [ecx+{va(GRID)}],0
        jne skip
        call {va(ELIGIBILITY)}
        test eax,eax
        jz skip
        push edi
        push ebx
        call dword ptr [{va(PURGE)}]
        add esp,8
        imul ecx,ebx,80
        add ecx,edi
        imul ecx,ecx,12
        mov dword ptr [ecx+{va(STATE)}],0
        mov dword ptr [ecx+{va(GRID+8)}],0
    skip:
        jmp {va(0xeb2de)}
    """, (STATE,GRID,PURGE,GRID+8,0x5A18F5))

    # Before the arrangement phase a serialized TerrainInfo may already own sectors
    # without appearing in a runtime zone list. Release sectors from the owning actor.
    # The ordinary terrain pass still removes registered terrain from the level.
    emit(DETACH, f"""
        pushad
        mov esi,ebx
        xor edi,edi
    next_actor:
        cmp edi,[esi+0x34]
        jge done
        mov eax,[esi+0x30]
        mov ebx,[eax+edi*4]
        inc edi
        test ebx,ebx
        jz next_actor
        mov eax,[ebx+0x28]
    superclass:
        test eax,eax
        jz next_actor
        cmp eax,{va(TERRAIN)}
        je release
        mov eax,[eax+0x2c]
        jmp superclass
    release:
        push esi
        xor esi,esi
    next_sector:
        cmp esi,[ebx+0x1360]
        jge empty
        mov eax,[ebx+0x135c]
        mov eax,[eax+esi*4]
        inc esi
        test eax,eax
        jz next_sector
        mov dword ptr [eax+0x90],-1
        push eax
        call dword ptr [{va(UNLOAD)}]
        add esp,4
        jmp next_sector
    empty:
        lea ecx,[ebx+0x135c]
        push 0
        call {va(0xd5be0)}
        pop esi
        jmp next_actor
    done:
        popad
        ret
    """, (TERRAIN,UNLOAD))
    # The native pass unconditionally dereferences the zone, each terrain and each sector.
    # Missing optional values during a partial initialization require skipping that item.
    emit(GUARD_ZONE, f"""
        mov eax,[ebx+0x94]
        test eax,eax
        jz no_terrain
        mov eax,[eax+0x13c]
        test eax,eax
        jz no_terrain
        jmp {va(0xeafec)}
    no_terrain:
        jmp {va(0xeb069)}
    """)
    emit(GUARD_TERRAIN, f"""
        mov eax,ecx
        mov esi,[edx+eax*4]
        test esi,esi
        jz skip
        jmp {va(0xeb002)}
    skip:
        jmp {va(0xeb05e)}
    """)
    emit(GUARD_SECTOR, f"""
        test edx,edx
        jz skip
        mov dword ptr [edx+0x90],-1
        jmp {va(0xeb022)}
    skip:
        jmp {va(0xeb035)}
    """)
    emit(GUARD_LEVELINFO, f"""
        mov ecx,[esi+0x30]
        test ecx,ecx
        jz neither
        cmp dword ptr [esi+0x34],2
        jl small
        mov edx,[ecx+4]
        push edx
        jmp {va(0xeb1fd)}
    small:
        cmp dword ptr [esi+0x34],1
        jne neither
        mov edx,[ecx]
        push edx
        call dword ptr [{va(UNLOAD)}]
        add esp,4
        mov ecx,[esi+0x30]
        mov dword ptr [ecx],0
    neither:
        jmp {va(0xeb225)}
    """,(UNLOAD,))
    p.unreloc(0xeafc3);p.unreloc(0xeb1a1)
    hook(0xeafc0, '813c95144c7010e80300000f85f7000000', FIRST)
    hook(0xeb19f, '81b8144c7010e80300000f852f010000', SECOND)
    hook(0xeafe0, '8b83940000008b803c010000', GUARD_ZONE)
    hook(0xeaffd,'8bc18b3482',GUARD_TERRAIN)
    hook(0xeb018,'c78290000000ffffffff',GUARD_SECTOR)
    hook(0xeb1f6,'8b4e308b510452',GUARD_LEVELINFO)
