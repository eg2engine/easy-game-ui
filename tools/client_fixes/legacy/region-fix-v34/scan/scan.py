"""Remove the inert worker and make ordinary cleanup depend on actual map-set changes.

The raw cell array is owned by Engine, and the separate per-cell object registry
is owned by Core. A static transition still reconciles both at the very end,
after object teardown and its callbacks, including registry-only entries.
"""
import struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import X86_OP_IMM, X86_OP_MEM

B = 0x10300000
CODE = 0x5a0000
GEN = B + 0x5a4000
LAST = GEN + 16
GRID = B + 0x404c10
REGISTRY_IAT = B + 0x26ca48
PURGE_IAT = B + 0x26c8b4
KEY = 0x1e0       # generation, engine, base level, PC, 4 sorted active, 4 ordered candidates
CAND = 0x1c0      # byte offset into DynamicLevels plus one, zero terminates
OVERFLOW = 0x1a8
PENDING = 0x1a4

def jump(src, dst, kind=0xe9):
    return bytes([kind]) + struct.pack('<i',dst-src-5)

def apply(p):
    ks=Ks(KS_ARCH_X86, KS_MODE_32)
    md=Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail=True

    def emit(rva, source):
        blob=bytes(ks.asm(source,B+rva)[0])
        p.emit(rva,blob)
        for i in md.disasm(blob,B+rva):
            for op in i.operands:
                if op.type == X86_OP_MEM and B <= op.mem.disp < B + 0x5a6000:
                    assert i.disp_size == 4
                    p.reloc(i.address-B+i.disp_offset)
                elif op.type == X86_OP_IMM and B <= op.imm < B + 0x5a6000 and i.mnemonic not in ('call','jmp') and not i.mnemonic.startswith('j'):
                    assert i.imm_size == 4
                    p.reloc(i.address-B+i.imm_offset)
        return rva+len(blob)

    def branch(site, old, target, call=False):
        expected=bytes.fromhex(old)
        p.patch(site,expected,jump(site,target,0xe8 if call else 0xe9)+b'\x90'*(len(expected)-5))

    # Extend this invocation's locals. EBP-based EH records and saved ESP stay valid.
    p.patch(0xf7e9d,bytes.fromhex('81ec8c010000'),bytes.fromhex('81ecd8010000'))
    # ESI is zero. The removed CreateThread/CloseHandle block has no useful work.
    branch(0xf7eb4,'8d85e4feffff',CODE)
    src='\n'.join(f'mov dword ptr [ebp-{off:#x}],esi' for off in (CAND,CAND-4,CAND-8,CAND-12,OVERFLOW,PENDING))
    assert emit(CODE,src+f'\njmp {B+0xf7eef:#x}') <= CODE+0x50

    branch(0xf8611,'b8e8030000',CODE+0x50)
    # This runs only after the original radius and valid-cell tests. An invocation can
    # cover at most two 65024-unit cells per axis (search radius is only 30000).
    cand_code='lea eax,[esi+1]\n'
    for j in range(4):
        cand_code+=f'cmp dword ptr [ebp-{CAND-4*j:#x}],0\nje store{j}\n'
    cand_code+=f'mov dword ptr [ebp-{OVERFLOW:#x}],1\njmp finished\n'
    for j in range(4):
        cand_code+=f'store{j}: mov dword ptr [ebp-{CAND-4*j:#x}],eax\njmp finished\n'
    assert emit(CODE+0x50,cand_code+f'finished: mov eax,1000\njmp {B+0xf8616:#x}') <= CODE+0x100

    # Mark publication, failure sentinels and completion in both loaders. A failed cold visit can return to an unchanged active and candidate set without publishing a ULevel.
    for i,(site,register,value) in enumerate([(0xf876d,'ecx',1),(0xe9110,'ecx',1),(0xf93ad,'esi',1000),(0xe9c34,'esi',1000),(0xf8704,'eax',1001),(0xe90ab,'eax',1001)]):
        dest=CODE+(0x100+0x30*i if i<4 else 0x500+0x30*(i-4))
        expected = (b'\xc7'+{'ecx':b'\x81','esi':b'\x86','eax':b'\x80'}[register]+
                    struct.pack('<II',GRID+4,value))
        p.unreloc(site+2)
        branch(site,expected.hex(),dest)
        assert emit(dest,f'mov dword ptr [{register}+{GRID+4:#x}],{value}\npushfd\nlock inc dword ptr [{GEN:#x}]\npopfd\njmp {B+site+10:#x}') <= dest+0x30

    # Preserve the original caller return address so partial-map cleanup can consult
    # this invocation's stable candidate list via its saved caller EBP.
    branch(0xfa0eb,'e8c00dffff',CODE+0x200,True)
    gate=f"""
        push ebx
        push esi
        push edi
        mov ebx,ecx
        mov edx,[ebx+0x138]
        test edx,edx
        jz uncached
        mov eax,[esp+20]
        test eax,eax
        jz uncached
        test dword ptr [eax+0x70],0x1000
        jnz uncached
        cmp dword ptr [eax+0x3cc],0
        je uncached
        cmp dword ptr [ebp-{OVERFLOW:#x}],0
        jne uncached
        lea edi,[ebp-{KEY:#x}]
        mov [edi+12],eax
        mov eax,[{GEN:#x}]
        mov [edi],eax
        mov [edi+4],ebx
        mov [edi+8],edx
        add edi,16
        lea esi,[edx+0x1174]
        mov ecx,4
        rep movsd dword ptr es:[edi],dword ptr [esi]
        sub edi,16
    """
    # Canonicalize the four slots; swapping the active centre with its neighbour
    # is not an eviction. The candidate grid offsets are already in scan order.
    for n,(i,j) in enumerate(((0,1),(2,3),(0,2),(1,3),(1,2))):
        gate+=f'mov eax,[edi+{4*i}]\nmov edx,[edi+{4*j}]\ncmp eax,edx\njbe ordered{n}\nmov [edi+{4*i}],edx\nmov [edi+{4*j}],eax\nordered{n}:\n'
    gate+=f"""
        cmp dword ptr [ebx+0x13c],0
        jne required
        lea esi,[ebp-{KEY:#x}]
        mov edi,{LAST:#x}
        mov ecx,12
        repe cmpsd dword ptr [esi],dword ptr es:[edi]
        jne required
        pop edi
        pop esi
        pop ebx
        ret 8
        required: mov dword ptr [ebp-{PENDING:#x}],1
        uncached: mov ecx,ebx
        pop edi
        pop esi
        pop ebx
        jmp {B+0xeaeb0:#x}
    """
    assert emit(CODE+0x200,gate) <= CODE+0x350

    branch(0xfa10d,'8b8338010000',CODE+0x350)
    assert emit(CODE+0x350,f"""
        cmp dword ptr [ebp-{PENDING:#x}],0
        je done
        push esi
        push edi
        lea esi,[ebp-{KEY:#x}]
        mov edi,{LAST:#x}
        mov ecx,12
        rep movsd dword ptr es:[edi],dword ptr [esi]
        pop edi
        pop esi
        done: mov eax,[ebx+0x138]
        jmp {B+0xfa113:#x}
    """) <= CODE+0x390

    # Retain the post-callback reconciliation for failed cell sentinels and
    # residual Core registrations without issuing 6400 empty allocator requests.
    branch(0xf9b1c,'33f689b550ffffff',CODE+0x400)
    assert emit(CODE+0x400,f"""
        push ebx
        mov esi,{GRID:#x}
        mov edi,dword ptr [{REGISTRY_IAT:#x}]
        xor ebx,ebx
        each:
        mov eax,[esi]
        or eax,[esi+4]
        or eax,[esi+8]
        jz registry
        xor eax,eax
        mov [esi],eax
        mov [esi+4],eax
        mov [esi+8],eax
        registry:
        mov eax,[edi]
        or eax,[edi+4]
        or eax,[edi+8]
        or eax,[edi+0x40]
        jz next
        mov eax,ebx
        xor edx,edx
        mov ecx,80
        div ecx
        push edx
        push eax
        call dword ptr [{PURGE_IAT:#x}]
        add esp,8
        next:
        add esi,12
        add edi,80
        inc ebx
        cmp ebx,6400
        jb each
        pop ebx
        jmp {B+0xfa0fd:#x}
    """) <= CODE+0x500
