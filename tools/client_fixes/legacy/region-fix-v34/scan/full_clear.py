"""Complete the same partial-terrain teardown in the two native whole-map cleanup routes."""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import X86_OP_MEM
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

DETACH = 0x59f300        # cancel.py shared terrain sector ownership pass (preserves registers).
BEGIN = 0x5a0600
def apply(p):
    b=p.base
    ks=Ks(KS_ARCH_X86,KS_MODE_32)
    md=Cs(CS_ARCH_X86,CS_MODE_32);md.detail=True
    pos=BEGIN
    def emit(source):
        nonlocal pos
        start=pos
        data=bytes(ks.asm(source,b+pos)[0]);p.emit(pos,data)
        for i in md.disasm(data,b+pos):
            for op in i.operands:
                if op.type==X86_OP_MEM and b<=op.mem.disp<b+0x5a6000:
                    p.reloc(i.address-b+i.disp_offset)
        pos=(pos+len(data)+15)&~15
        assert pos<=0x5a1000
        return start
    def hook(rva,old,source):
        expected=bytes.fromhex(old)
        dest=emit(source)
        p.patch(rva,expected,(b'\xe9'+struct.pack('<i',dest-rva-5)).ljust(len(expected),b'\x90'))
    unload=b+0x26c678
    state=b+0x404c14
    for phase,negative,normal in ((0xea732,0xea7ea,0xea73f),(0xea2bf,0xea384,0xea2cc)):
        p.unreloc(phase+2)
        hook(phase,'83b8144c701000',f'''
            cmp dword ptr [eax+{state:#x}],0
            jl {b+negative:#x}
            je {b+normal:#x}
            cmp dword ptr [eax+{state:#x}],13
            ja {b+normal:#x}
            call {b+DETACH:#x}
            jmp {b+normal:#x}
        ''')
    for site,old,model,actors in ((0xea760,'8b93940000008b823c010000','edx',0xea7ea),
                                  (0xea2f0,'8b8b940000008b813c010000','ecx',0xea384)):
        hook(site,old,f'''
            mov {model},[ebx+0x94]
            test {model},{model}
            jz {b+actors:#x}
            mov eax,[{model}+0x13c]
            test eax,eax
            jz {b+actors:#x}
            jmp {b+site+12:#x}
        ''')
    # The named route loops from EA7B1 to EA77F for each registered sector.
    # Keep that instruction boundary available even for fully initialized terrain.
    hook(0xea77a,'8b348833ff',f'''
            mov esi,[eax+ecx*4]
            test esi,esi
            jz {b+0xea7d9:#x}
            xor edi,edi
            jmp {b+0xea77f:#x}
        ''')
    hook(0xea312,'33ff897db8',f'''
            test esi,esi
            jz {b+0xea373:#x}
            xor edi,edi
            mov [ebp-0x48],edi
            jmp {b+0xea317:#x}
        ''')
    for site,old,sector,skip in ((0xea793,'c78290000000ffffffff','edx',0xea7b0),
                                 (0xea331,'c78090000000ffffffff','eax',0xea34a)):
        hook(site,old,f'''
            test {sector},{sector}
            jz {b+skip:#x}
            mov dword ptr [{sector}+0x90],-1
            jmp {b+site+10:#x}
        ''')
    # The original second pass always indexes both reserved Actor slots. A
    # partially constructed level can have 0/1; keep the native second -> first order.
    header=emit(f'''
        push esi
        mov esi,1
        loop_actor:
        cmp esi,[edi+0x34]
        jge next
        mov eax,[edi+0x30]
        test eax,eax
        jz next
        mov ecx,[eax+esi*4]
        test ecx,ecx
        jz next
        push ecx
        call dword ptr [{unload:#x}]
        add esp,4
        cmp esi,[edi+0x34]
        jge next
        mov eax,[edi+0x30]
        test eax,eax
        jz next
        mov dword ptr [eax+esi*4],0
        next:
        dec esi
        jns loop_actor
        pop esi
        ret
    ''')
    for site,old,target in ((0xea931,'8b57308b4204',0xea960),(0xea58a,'8b47308b4804',0xea5b9)):
        hook(site,old,f'call {b+header:#x};jmp {b+target:#x}')
    # A failed dynamic level has no ULevel to enter the main unload branch.
    # Keep zero-state slots available to Core's pending-load finalization.
    hook(0xea584,'0f84e2000000',f'''
        jnz {b+0xea58a:#x}
        cmp dword ptr [edx*4+{state:#x}],1001
        jne {b+0xea66c:#x}
        push edx
        push esi
        push ebx
        call dword ptr [{b+0x26c8b4:#x}]
        add esp,8
        pop edx
        mov dword ptr [edx*4+{state:#x}],0
        mov dword ptr [edx*4+{state+4:#x}],0
        jmp {b+0xea66c:#x}
    ''')
