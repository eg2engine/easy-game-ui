"""Bind cancellation to Engine's actual submission, lookup and dispatch events."""
import hashlib
import re
import struct

import pefile
import capstone
from capstone.x86 import X86_OP_IMM
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

PIN='78e73396dd37c84332688aa56b941642ec76a16a16c58c9c1cbbcc0b39b8dfa8'
def sha(data): return hashlib.sha256(data).hexdigest()
def align(n,step): return (n+step-1)//step*step

REGIONS={
 (0x94960,0x94ad6):'179cc1e6b4c5bbae052dd0c6aefc3a727df6f44a8cfb50cd12630f35c81aee13',
 (0x96ea0,0x96f00):'697716e38dade9a411e399470153116999f7ab4ff03261e344da243dae49e0f8',
 (0x985e0,0x988c1):'9b6eb8af2329ad5a85dcc12b3146e0c447d4d37ba87b630f6eb50028c24a8cf1',
 (0x98f80,0x999cf):'9cb93e6b41d9ba034a07a799beb3cdb23ba5ae8e40d722f9d8f2d736eb4acb7d',
 (0x3c4b0,0x3c523):'9bc370ccc78ef7b327a468e7786b5506d11e9312056c1e1b7774b3e7f833f174',
}

FUNCTIONS=((0x94960,0x94a11),(0x94a50,0x94ad6),(0x96ea0,0x96f10),
           (0x985e0,0x986b8),(0x98f80,0x999cf),(0x24cc00,0x24cc08))

def audit_branches(pe,changes):
    """Reject surviving branches or pointers entering displaced instructions."""
    windows=[(x['site'],x['site']+len(x['original'])//2) for x in changes]
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32); decoder.detail=True
    legal=set(); branches=0; relative=0; pointers=0; nearby=0
    def check(source,target):
        for start,end in windows:
            if start<target<end and not start<=source<end:
                raise ValueError(f'External entry {source:#x} -> {target:#x} in displaced range {start:#x}..{end:#x}')
    for first,last in FUNCTIONS:
        for ins in decoder.disasm(pe.get_data(first,last-first),first):
            legal.add(ins.address); legal.add(ins.address+ins.size)
            if (ins.group(capstone.CS_GRP_JUMP) or ins.group(capstone.CS_GRP_CALL)) and ins.operands[0].type==X86_OP_IMM:
                branches+=1; check(ins.address,ins.operands[0].imm)
    assert all(start in legal and end in legal for start,end in windows)
    # An unanchored neighboring function can also jump into a displaced range.
    # Treat even undecoded bytes as potential short instructions in that case.
    for start,end in windows:
        for source in range(start-129,end+128):
            if any(first<=source<last for first,last in FUNCTIONS):
                continue
            opcode,rel=pe.get_data(source,2)
            if 0x70<=opcode<=0x7f or 0xe0<=opcode<=0xe3 or opcode==0xeb:
                target=source+2+struct.unpack('b',bytes([rel]))[0]
                if start<target<end:
                    nearby+=1; check(source,target)
    # Relative CALL/JMP/Jcc with a four-byte displacement can come from anywhere.
    for section in pe.sections:
        if not section.Characteristics&0x20000000: continue
        data=section.get_data()[:section.Misc_VirtualSize]; rva=section.VirtualAddress
        for match in re.finditer(rb'(?=([\xe8\xe9]|\x0f[\x80-\x8f]))',data):
            at=match.start(); op=len(match[1])
            if at+op+4>len(data):continue
            rel,=struct.unpack_from('<i',data,at+op); target=rva+at+op+4+rel
            if any(start<target<end for start,end in windows):
                relative+=1; check(rva+at,target)
    for block in pe.DIRECTORY_ENTRY_BASERELOC:
        for entry in block.entries:
            if entry.type!=3:continue
            address,=struct.unpack('<I',pe.get_data(entry.rva,4))
            target=address-pe.OPTIONAL_HEADER.ImageBase
            if any(start<target<end for start,end in windows):
                pointers+=1; check(entry.rva,target)
    return dict(displaced_windows=len(windows),original_function_branches=branches,
                nearby_short_branches_targeting_interiors=nearby,long_branches_targeting_interiors=relative,
                relocations_targeting_interiors=pointers)

def reapply(raw):
    """For a separately bound successor whose audited audio implementation matches."""
    pe=pefile.PE(data=raw); tail=pe.sections[-1]; option=pe.OPTIONAL_HEADER
    assert option.ImageBase==0x10300000 and tail.Name.rstrip(b'\0')==b'.audfix'
    assert tail.Characteristics==0x60000020 and tail.PointerToRawData+tail.SizeOfRawData==len(raw)
    assert not any(raw[tail.PointerToRawData+tail.Misc_VirtualSize:])
    for (lo,hi),digest in REGIONS.items(): assert sha(pe.get_data(lo,hi-lo))==digest
    for address,before in ((0x1430,'a1fccb56108b088b118b4424048b12'),(0x1450,'a1fccb56108b088b118b4424048b520850'),
                           (0x94c73,'c700781f5710'),(0x94c7f,'8b5508895068')):
        assert pe.get_data(address,len(before)//2)==bytes.fromhex(before)
    imports={v.name:(v.address-option.ImageBase) for d in pe.DIRECTORY_ENTRY_IMPORT for v in d.imports}
    assert imports[b'?GetIndex@UObject@@QBEKXZ']==0x26c10c
    exports={v.name:v.address for v in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert exports[b'??_7FSoundSource@@6B@']==0x271f78
    offset=align(tail.Misc_VirtualSize,16); start=tail.VirtualAddress+offset
    code=bytearray(); active=pe.sections[-2].VirtualAddress
    assert pe.sections[-2].Name.rstrip(b'\0')==b'.audctx'
    assembler=Ks(KS_ARCH_X86,KS_MODE_32)
    def emit(source):
        code.extend(b'\xcc'*(-len(code)%16)); address=start+len(code)
        if callable(source): source=source(address)
        enc,_=assembler.asm(source,address,as_bytes=True); code.extend(enc); return address
    base=emit('call here; here: pop eax; sub eax,here; ret')
    result=bytearray(raw); changes=[]
    relocs={entry.rva for block in pe.DIRECTORY_ENTRY_BASERELOC for entry in block.entries if entry.type}
    def hook(name,site,before,source):
        original=bytes.fromhex(before)
        assert pe.get_data(site,len(original))==original and not any(site-3<=r<site+len(original) for r in relocs)
        dest=emit(source); patch=b'\xe9'+struct.pack('<i',dest-site-5)+b'\x90'*(len(original)-5)
        at=pe.get_offset_from_rva(site); result[at:at+len(original)]=patch
        changes.append(dict(name=name,site=site,original=before,destination=dest))
    # Only these two explicit stop events inspect the pending list. If a native
    # Update currently owns its shallow snapshot, leave the list and its
    # allocation intact; an already borrowed backend source is never deleted.
    stop=emit(f'''
        push ebp; mov ebp,esp; sub esp,16; push ebx; push esi; push edi; call {base}; mov edi,eax;
        lea eax,[edi+0x271f78]; mov [ebp-12],eax; mov eax,[edi+{active}]; mov [ebp-16],eax;
        mov ebx,[ebp+8]; xor eax,eax; mov [ebp-4],eax; mov [ebp-8],eax;
        next: mov eax,[ebp-4]; cmp eax,[ebx+0x60]; jge done; mov edx,[ebx+0x5c]; mov esi,[edx+eax*4];
        test esi,esi; jz keep; mov ecx,[esi]; cmp ecx,[ebp-12]; jne keep;
        cmp dword ptr [ebp+16],0; jne music;
        test byte ptr [esi+0x34],4; jz keep; mov ecx,[esi+0x18]; test ecx,ecx; jz keep;
        call dword ptr [edi+0x26c10c]; cmp eax,[ebp+12]; jne keep; jmp matched;
        music: test byte ptr [esi+0x34],8; jz keep;
        matched: cmp dword ptr [ebp-16],0; jne mark; push esi; call 0x1450; add esp,4; jmp advance;
        mark: mov dword ptr [esi+0x6c],1;
        keep: mov eax,[ebp-8]; mov edx,[ebx+0x5c]; mov [edx+eax*4],esi; inc dword ptr [ebp-8];
        advance: inc dword ptr [ebp-4]; jmp next;
        done: mov eax,[ebp-8]; mov [ebx+0x60],eax; pop edi; pop esi; pop ebx; mov esp,ebp; pop ebp; ret
    ''')
    hook('pending allocation',0x98622,'6a6ce8078ef6ff','push 0x70; call 0x1430; jmp 0x98629')
    hook('publish request',0x98691,'8d4510508d4f5c','''mov eax,[ebp+0x10]; mov dword ptr [eax+0x6c],0;
         lea eax,[ebp+0x10]; push eax; lea ecx,[edi+0x5c]; jmp 0x98698''')
    hook('stop one',0x94985,'897dfc8b5d08',f'''mov [ebp-4],edi; mov ebx,[ebp+8]; pushad; push 0; push ebx; push esi;
         call {stop}; add esp,12; popad; jmp 0x9498b''')
    hook('stop music',0x94a73,'c745fc00000000',f'''mov dword ptr [ebp-4],0; pushad; push 1; push 0; push esi;
         call {stop}; add esp,12; popad; jmp 0x94a7a''')
    # A busy snapshot shares its lifetime with the original FArray's RAII
    # state 1. Its actual exception-unwind funclet also releases this guard.
    assert pe.get_data(0x2e0318,16).hex()=='ffffffff000000000000000000cc5410'
    hook('enter snapshot',0x996b9,'c645fc0133db',f'''push eax; call {base}; lock inc dword ptr [eax+{active}];
         pop eax; mov byte ptr [ebp-4],1; xor ebx,ebx; jmp 0x996bf''')
    hook('leave snapshot',0x999a3,'c645fc008d4dc0',f'''mov byte ptr [ebp-4],0; push eax; call {base};
         lock dec dword ptr [eax+{active}]; pop eax; lea ecx,[ebp-0x40]; jmp 0x999aa''')
    hook('unwind snapshot',0x24cc00,'8d4dc0e9d847deff',f'''push eax; call {base}; lock dec dword ptr [eax+{active}];
         pop eax; lea ecx,[ebp-0x40]; jmp 0x313e0''')
    cancelled=emit(f'''push eax; call {base}; add eax,0x271f78; cmp [ecx],eax; jne live;
         cmp dword ptr [ecx+0x6c],0; pop eax; ret; live: xor eax,eax; pop eax; ret''')
    hook('query pending sound',0x96edb,'3956187518',f'''cmp [esi+0x18],edx; jne 0x96ef8; push ecx; mov ecx,esi;
         call {cancelled}; pop ecx; jnz 0x96ef8; jmp 0x96ee0''')
    # EDI remains the original source cursor. EBX is dead after collecting live
    # voices and before the next phase assigns it; use it for the output cursor.
    # This replaces the original UpdateBase pass, preserving its shallow owner
    # snapshot, surviving order, and original number of passes.
    hook('filter during existing update pass',0x99722,'33ff897ddc3b7e607d1551d94644d91c248b565c8b0cbae852ddffff47ebe3',f'''
         xor edi,edi; xor ebx,ebx;
         next: mov [ebp-0x24],edi; cmp edi,[esi+0x60]; jge done; mov edx,[esi+0x5c]; mov ecx,[edx+edi*4];
         call {cancelled}; jnz advance; mov [edx+ebx*4],ecx; inc ebx; push eax; fld dword ptr [esi+0x44];
         fstp dword ptr [esp]; call 0x97490;
         advance: inc edi; jmp next;
         done: mov [esi+0x60],ebx; jmp 0x99741''')
    hook('reentrant dispatch',0x99907,'8b068b4e5c8b14b9528bce8b8094000000ffd0',f'''
         mov eax,[esi]; mov ecx,[esi+0x5c]; mov edx,[ecx+edi*4]; mov ecx,edx; call {cancelled}; jnz 0x9991a;
         push edx; mov ecx,esi; mov eax,[eax+0x94]; call eax; jmp 0x9991a''')
    # Backend PlaySound and source Update can synchronously call StreamFinished
    # after sorting. Any new request is appended behind this pass's known
    # prefix, and must still be available to the next pass.
    hook('frame space',0x98f9d,'83ec64535657','sub esp,0x68; push ebx; push esi; push edi; jmp 0x98fa3')
    hook('capture sorted batch size',0x997ed,'8b4660508b565c','mov eax,[esi+0x60]; mov [ebp-0x74],eax; push eax; mov edx,[esi+0x5c]; jmp 0x997f4')
    hook('dispatch batch size',0x998bd,'8b5e608b168bce','mov ebx,[ebp-0x74]; mov edx,[esi]; mov ecx,esi; jmp 0x998c4')
    hook('preserve requests queued by callbacks',0x99999,'6a008d4e5ce83dc20300','''
         mov eax,[ebp-0x74]; cmp eax,[esi+0x60]; jb suffix; push 0; lea ecx,[esi+0x5c]; call 0xd5be0; jmp 0x999a3;
         suffix: test eax,eax; jz 0x999a3; push eax; push 0; lea ecx,[esi+0x5c]; call 0x74290; jmp 0x999a3''')
    length=align(offset+len(code),option.FileAlignment); result.extend(bytes(length-tail.SizeOfRawData)); disk=tail.PointerToRawData+offset
    result[disk:disk+len(code)]=code
    fields=[(tail,'Misc_VirtualSize',offset+len(code)),(tail,'SizeOfRawData',length),
            (option,'SizeOfImage',align(start+len(code),option.SectionAlignment)),(option,'SizeOfCode',option.SizeOfCode+length-tail.SizeOfRawData),
            (option,'CheckSum',0)]
    for struct_,name,value in fields: struct.pack_into('<I',result,struct_.get_field_absolute_offset(name),value)
    struct.pack_into('<I',result,option.get_field_absolute_offset('CheckSum'),pefile.PE(data=result).generate_checksum())
    checked=pefile.PE(data=result); assert checked.verify_checksum() and checked.get_data(start,len(code))==code
    restored=bytearray(result[:len(raw)])
    for obj,name,_ in fields:
        pos=obj.get_field_absolute_offset(name); restored[pos:pos+4]=raw[pos:pos+4]
    for x in changes:
        pos=pe.get_offset_from_rva(x['site']); restored[pos:pos+len(x['original'])//2]=bytes.fromhex(x['original'])
    restored[disk:]=raw[disk:]; assert restored==raw
    coverage=audit_branches(pe,changes)
    return bytes(result),dict(before=sha(raw),after=sha(result),active_snapshot_rva=active,changes=changes,
                              branch_audit=coverage)



def prepare_sections(raw):
    pe=pefile.PE(data=raw)
    last=pe.sections[-1]
    opt=pe.OPTIONAL_HEADER
    assert last.Name.rstrip(b'\0')==b'.reloc'
    assert last.PointerToRawData+last.SizeOfRawData==len(raw)
    first=last.get_file_offset()+40
    assert first+80<=opt.SizeOfHeaders and not any(raw[first:first+80])
    fa=opt.FileAlignment
    va=align(last.VirtualAddress+max(last.Misc_VirtualSize,last.SizeOfRawData),opt.SectionAlignment)
    result=bytearray(raw)+bytearray(fa)
    for at,name,size,address,rawsize,disk,flags in ((first,b'.audctx',4,va,fa,len(raw),0xc0000040),
            (first+40,b'.audfix',0,va+opt.SectionAlignment,0,len(result),0x60000020)):
        struct.pack_into('<8sIIIIIIHHI',result,at,name,size,address,rawsize,disk,0,0,0,0,flags)
    struct.pack_into('<H',result,pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),len(pe.sections)+2)
    struct.pack_into('<I',result,opt.get_field_absolute_offset('SizeOfInitializedData'),opt.SizeOfInitializedData+fa)
    struct.pack_into('<I',result,opt.get_field_absolute_offset('SizeOfImage'),va+opt.SectionAlignment)
    return bytes(result)

def build(raw):
    if sha(raw)!=PIN: raise ValueError('Engine.dll differs from the reviewed project input')
    out,report=reapply(prepare_sections(raw))
    report['prepared_layout_sha256']=report['before']
    report['before']=sha(raw)
    return out,report
