"""Reuse built region render data; retire each model's device cache before its sections disappear."""
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
import struct
asm = Ks(KS_ARCH_X86, KS_MODE_32)
ENSURE = 0x59E000
FLUSH = 0x59E100
MODEL_BUILD = 0x121D00
EMPTY_MODEL = 0x122640

def code(p, rva, text):
    return bytes(asm.asm(text, p.base + rva)[0])

def call(rva, target):
    return b'\xe8' + struct.pack('<i',target-(rva+5))

def inline(p,rva,old,new):
    expected = bytes.fromhex(old) if isinstance(old,str) else old
    result = code(p,rva,new)
    assert len(result)<=len(expected),(hex(rva),len(expected),len(result))
    p.patch(rva,expected,result.ljust(len(expected),b'\x90'))

def apply(p):
    model_build_addr=p.base+MODEL_BUILD
    ensure_addr=p.base+ENSURE
    empty_addr=p.base+EMPTY_MODEL
    flush_addr=p.base+FLUSH
    # The same independently managed ready flags that FLevelSceneNode uses.
    # Empty BSP models can legitimately have no sections after preparation.
    p.emit(ENSURE, code(p,ENSURE,f"""
        push esi
        mov esi, ecx
        mov ecx, [esi+0x94]
        test ecx, ecx
        jz done
        cmp dword ptr [ecx+0xe4], 0
        jne level
        cmp dword ptr [ecx+0x64], 0
        jle level
        call {model_build_addr}
    level:
        cmp dword ptr [esi+0x1158], 0
        jne done
        mov ecx, esi
        mov eax, [ecx]
        call dword ptr [eax+0x11c]
    done:
        pop esi
        ret
    """))
    # Region actor transfer finishes by updating the migrated dynamic actors.
    # Leave that loop, the movement of ownership, and collision registration intact.
    for site,reg,register_index in [(0xFA02F,'esi',6),(0xFA049,'edi',7),
                                    (0xF0358,'ebx',3),(0xF0372,'esi',6)]:
        original = (bytes([0x8b,0x88+register_index]) + bytes.fromhex('94 00 00 00') +
                    call(site+6,MODEL_BUILD) + bytes([0x8b,register_index,0x8b,0xc8+register_index]) +
                    bytes.fromhex('8b 90 1c 01 00 00 ff d2'))
        inline(p,site,original,f"mov ecx,{reg}; call {ensure_addr}")
    # Main and secondary completion paths already have the ULevel* in EAX.
    # Retain the relocated global reads and their resulting register values.
    for site in [0xF93BD,0xE9C44]:
        original = bytes.fromhex("8b 88 94 00 00 00")+call(site+6,MODEL_BUILD)
        inline(p,site,original,f"mov ecx,eax;call {ensure_addr}")
    for site, old in [(0xF93CE,"8b 11 8b 82 1c 01 00 00 ff d0"),
                      (0xE9C55,"8b 16 8b ce 8b 82 1c 01 00 00 ff d0")]:
        expected=bytes.fromhex(old)
        p.patch(site,expected,b'\x90'*len(expected))
    # Model=this; EDX=owning UGameEngine. Windows may reuse its primary render
    # device for a viewport or install a private viewport device. The primary
    # device can outlive all its viewports and owns its own resource cache.
    # Original EmptyModel then frees the CPU arrays exactly once.
    p.emit(FLUSH,code(p,FLUSH,f"""
        push ebp
        push ebx
        push esi
        push edi
        mov ebp,ecx
        test edx,edx
        jz end
        cmp dword ptr [ebp+0xe4],0
        jle end
        mov edi,[edx+0x34]
        push dword ptr [edx+0x3c]
        mov ebx,[esp]
        test ebx,ebx
        jz views
        call flush_sections
    views:
        test edi,edi
        jz complete
        xor esi,esi
    viewport:
        cmp esi,[edi+0x34]
        jge complete
        mov edx,[edi+0x30]
        mov eax,[edx+esi*4]
        test eax,eax
        jz next
        mov ebx,[eax+0x84]
        test ebx,ebx
        jz next
        cmp ebx,[esp]
        je next
        xor ecx,ecx
    earlier:
        cmp ecx,esi
        jge first
        mov eax,[edx+ecx*4]
        test eax,eax
        jz try_next
        cmp [eax+0x84],ebx
        je next
    try_next:
        inc ecx
        jmp earlier
    first:
        call flush_sections
    next:
        inc esi
        jmp viewport
    complete:
        add esp,4
    end:
        mov ecx,ebp
        pop edi
        pop esi
        pop ebx
        pop ebp
        jmp {empty_addr}
    flush_sections:
        push esi
        xor esi,esi
    section:
        cmp esi,[ebp+0xe4]
        jge after
        imul eax,esi,0x2c
        add eax,[ebp+0xe0]
        push dword ptr [eax+0x14]
        push dword ptr [eax+0x10]
        mov ecx,ebx
        mov edx,[ecx]
        call dword ptr [edx+0x94]
        inc esi
        jmp section
    after:
        pop esi
        ret
    """))
    # Use the ULevel from the immediately preceding same-linker comparison.
    # The compiler overlays the UGameEngine stack slot with an object iterator in
    # several of these methods. ULevel::Engine is stable throughout model removal.
    for idx,(site,level_reg) in enumerate([(0xEA4D5,'edi'),(0xEA60A,'edi'),(0xEA9A9,'edi'),
                                           (0xEADF5,'edi'),(0xEB27B,'esi')]):
        version=0x59E200+idx*0x10
        p.emit(version,code(p,version,f"mov edx,[{level_reg}+0x44];jmp {flush_addr}"))
        p.patch(site,call(site,EMPTY_MODEL),call(site,version))
