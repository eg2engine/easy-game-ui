"""Embed the V3.14 socket fragment in the prepared client module."""
import hashlib,json,struct
import pefile,capstone
from keystone import Ks,KS_ARCH_X86,KS_MODE_32


align=lambda n,a:(n+a-1)//a*a
sha=lambda b:hashlib.sha256(b).hexdigest()
ASM=Ks(KS_ARCH_X86,KS_MODE_32)

def build_module(source,fragment,output,report,prepared_sha):
    raw=source.read_bytes();assert sha(raw)==prepared_sha,'Prepared V3.14 image mismatch'
    assert not output.exists() and not report.exists()
    pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase
    helper=pefile.PE(str(fragment));first=min(s.VirtualAddress for s in helper.sections)
    bias=align(pe.OPTIONAL_HEADER.SizeOfImage,0x1000)-first
    helper.relocate_image(base+bias)
    assert not helper.OPTIONAL_HEADER.DATA_DIRECTORY[9].VirtualAddress,'No helper TLS'
    cfg=getattr(helper,'DIRECTORY_ENTRY_LOAD_CONFIG',None)
    assert not cfg or not getattr(cfg.struct,'SEHandlerCount',0),'No new exception handlers'
    names={b'.text':b'.hstext',b'.rdata':b'.hsread',b'.data':b'.hsdata'}
    sections=[]
    for s in helper.sections:
        key=s.Name.rstrip(b'\0')
        if key==b'.reloc':continue
        assert key in names,key
        data=bytearray(helper.get_data(s.VirtualAddress,s.SizeOfRawData))
        data.extend(bytes(max(0,s.Misc_VirtualSize-len(data))))
        sections.append(dict(name=names[key],rva=bias+s.VirtualAddress,size=max(s.Misc_VirtualSize,len(data)),data=data,flags=0x60000020 if s.Characteristics&0x20000000 else 0xc0000040 if s.Characteristics&0x80000000 else 0x40000040))
    assert len(sections)==3
    functions={x.name.decode():bias+x.address for x in helper.DIRECTORY_ENTRY_EXPORT.symbols if x.name}
    def write(rva,data):
        s=next(s for s in sections if s['rva']<=rva and rva+len(data)<=s['rva']+len(s['data']))
        pos=rva-s['rva'];s['data'][pos:pos+len(data)]=data
    rw=next(s for s in sections if s['flags']&0x80000000)
    rw['data'].extend(bytes(-len(rw['data'])%4));iat_start=rw['rva']+len(rw['data'])
    imports=[];remap={}
    for lib in helper.DIRECTORY_ENTRY_IMPORT:
        assert lib.dll.lower() in (b'kernel32.dll',b'user32.dll',b'ws2_32.dll')
        oft=lib.struct.OriginalFirstThunk or lib.struct.FirstThunk
        new_iat=rw['rva']+len(rw['data'])
        for i in range(len(lib.imports)):
            value=struct.unpack('<I',helper.get_data(oft+4*i,4))[0]
            if not value&0x80000000:value+=bias
            write(bias+oft+4*i,struct.pack('<I',value))
            rw['data'].extend(struct.pack('<I',value))
            remap[base+bias+lib.struct.FirstThunk+4*i]=base+new_iat+4*i
        rw['data'].extend(bytes(4))
        imports.append(struct.pack('<IIIII',bias+oft,0,0,bias+lib.struct.Name,new_iat))
    rw['size']=len(rw['data'])
    for block in helper.DIRECTORY_ENTRY_BASERELOC:
        for e in block.entries:
            if e.type!=3:continue
            value=struct.unpack('<I',helper.get_data(e.rva,4))[0]
            if value in remap:write(bias+e.rva,struct.pack('<I',remap[value]))
    md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);md.detail=True
    new_reloc=[]
    for name,marker,value in [('KXHandshakeRecv',0x4b584831,base+0x11aa64),('KXHandshakeLastError',0x4b584832,base+0x11aa30),('KXHandshakeNativeClose',0x4b584833,base+0x9297)]:
        found=[]
        for ins in md.disasm(helper.get_data(functions[name]-bias,32),base+functions[name]):
            if ins.mnemonic=='mov' and any(o.type==capstone.CS_OP_IMM and o.imm==marker for o in ins.operands):found.append(ins.address-base+ins.imm_offset)
        assert len(found)==1,(name,found)
        write(found[0],struct.pack('<I',value));new_reloc.extend(found)
    metadata_rva=align(max(s['rva']+s['size'] for s in sections),0x1000)
    metadata=bytearray(pe.get_data(pe.OPTIONAL_HEADER.DATA_DIRECTORY[1].VirtualAddress,20*len(pe.DIRECTORY_ENTRY_IMPORT)))
    metadata.extend(b''.join(imports)+bytes(20));imports_size=len(metadata)
    gate_rva=align(metadata_rva+len(metadata)+pe.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size+0x2000,0x1000)
    gates=bytearray();hooks=[]
    def assemble(body):
        while len(gates)%16:gates.append(0xcc)
        at=gate_rva+len(gates);code=bytes(ASM.asm(body,base+at)[0]);gates.extend(code)
        instructions=list(md.disasm(code,base+at));assert sum(i.size for i in instructions)==len(code)
        for ins in instructions:
            if ins.group(capstone.CS_GRP_CALL) or ins.group(capstone.CS_GRP_JUMP):continue
            for op in ins.operands:
                if op.type==capstone.CS_OP_MEM and not op.mem.base and not op.mem.index and base<=op.mem.disp<base+gate_rva+0x4000:
                    new_reloc.append(ins.address-base+ins.disp_offset)
                if op.type==capstone.CS_OP_IMM and base<=op.imm<base+gate_rva+0x4000:
                    new_reloc.append(ins.address-base+ins.imm_offset)
        return at
    def hook(name,rva,before,body):
        old=bytes.fromhex(before);assert pe.get_data(rva,len(old))==old,(name,pe.get_data(rva,len(old)).hex())
        assert sum(i.size for i in md.disasm(old,base+rva))==len(old)
        hooks.append(dict(name=name,rva=rva,size=len(old),before=before,gate=assemble(body)))
    hook('ResumableHandshake',0x8e18,'8b1d64aa1110',f'''
        lea eax,[esp+0x27c]
        push eax
        push esi
        call {base+functions['KXHandshakePoll']}
        test eax,eax
        jz pending
        js failed
        xor ebp,ebp
        mov dword ptr [esi+0x14],ebp
        mov edi,0x100
        mov ebx,dword ptr [{base+0x11aa64}]
        jmp {base+0x8e5b}
    pending:
        mov eax,1
        jmp {base+0x8dc5}
    failed:
        mov eax,3
        jmp {base+0x8dc5}
    ''')
    save='pushfd\npushad\nmov ebp,esp\nsub esp,0x210\nand esp,-16\nfxsave [esp]\n'
    restore='fxrstor [esp]\nmov esp,ebp\npopad\npopfd\n'
    for name,rva,before,arg,replay in [
        ('ConstructorCleanup',0x8a50,'535733db6a04',4,'push ebx\npush edi\nxor ebx,ebx\npush 4'),
        ('DestructorCleanup',0x8ad0,'83ec105356',24,'sub esp,0x10\npush ebx\npush esi'),
        ('SocketCloseCleanup',0x9290,'8bc6e809040000',4,f'mov eax,esi\ncall {base+0x96a0}')]:
        hook(name,rva,before,save+f'push dword ptr [ebp+{arg}]\ncall {base+functions["KXHandshakeForget"]}\n'+restore+replay+f'\njmp {base+rva+len(bytes.fromhex(before))}')
    hook('TimeoutCleanup',0x69195,'6aff68183e1210',save+f'call {base+functions["KXHandshakeAbortThread"]}\n'+restore+f'push -1\npush {base+0x123e18}\njmp {base+0x6919c}')
    hook('LoginMessages',0x69406,'ff15e8a81110',f'call {base+functions["KXLoginWait"]}\ntest eax,eax\njz {base+0x69195}\njmp {base+0x6940c}')
    md.skipdata=True
    for section in pe.sections:
        if not section.Characteristics&0x20000000:continue
        for ins in md.disasm(section.get_data(),base+section.VirtualAddress):
            if not ins.id or not(ins.group(capstone.CS_GRP_CALL) or ins.group(capstone.CS_GRP_JUMP)):continue
            for op in ins.operands:
                if op.type==capstone.CS_OP_IMM:
                    assert not any(h['rva']<op.imm-base<h['rva']+h['size'] for h in hooks),('Interior branch',hex(ins.address),hex(op.imm))
    metadata.extend(bytes(-len(metadata)%4));reloc_at=len(metadata)
    directory=pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    relocations=bytearray(pe.get_data(directory.VirtualAddress,directory.Size))
    removed_reloc=[]
    # Detours replace absolute operands with relative branch bytes. Leaving a
    # HIGHLOW record on those bytes corrupts the branch when the DLL relocates.
    for block in pe.DIRECTORY_ENTRY_BASERELOC:
        for e in block.entries:
            if e.type and any(h['rva']<=e.rva<h['rva']+h['size'] for h in hooks):
                assert e.type==3
                pos=e.struct.get_file_offset()-pe.get_offset_from_rva(directory.VirtualAddress)
                struct.pack_into('<H',relocations,pos,e.rva&0xfff)
                removed_reloc.append(e.rva)
    for block in helper.DIRECTORY_ENTRY_BASERELOC:
        data=bytearray(helper.__data__[block.struct.get_file_offset():block.struct.get_file_offset()+block.struct.SizeOfBlock])
        struct.pack_into('<I',data,0,bias+block.struct.VirtualAddress);relocations.extend(data)
    for page in sorted(set(r&~0xfff for r in new_reloc)):
        words=sorted(set(0x3000|(r&0xfff) for r in new_reloc if r&~0xfff==page))
        if len(words)%2:words.append(0)
        relocations.extend(struct.pack('<II',page,8+2*len(words))+struct.pack('<'+'H'*len(words),*words))
    metadata.extend(relocations);assert metadata_rva+len(metadata)<=gate_rva
    # Windows requires adjacent section RVAs; reserve the metadata alignment
    # space inside this section instead of leaving an unmapped RVA gap.
    metadata.extend(bytes(gate_rva-metadata_rva-len(metadata)))
    sections.append(dict(name=b'.hsmeta',rva=metadata_rva,size=len(metadata),data=metadata,flags=0x40000040))
    sections.append(dict(name=b'.hsgate',rva=gate_rva,size=len(gates),data=gates,flags=0x60000020))
    result=bytearray(raw);header=pe.sections[-1].get_file_offset()+40
    assert header+40*len(sections)<=pe.OPTIONAL_HEADER.SizeOfHeaders
    assert raw[header:header+40*len(sections)]==bytes(40*len(sections))
    for i,s in enumerate(sections):
        pos=align(len(result),pe.OPTIONAL_HEADER.FileAlignment);size=align(len(s['data']),pe.OPTIONAL_HEADER.FileAlignment)
        result.extend(bytes(pos-len(result))+s['data']+bytes(size-len(s['data'])))
        result[header+40*i:header+40*(i+1)]=struct.pack('<8sIIIIIIHHI',s['name'],s['size'],s['rva'],size,pos,0,0,0,0,s['flags'])
    struct.pack_into('<H',result,pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),len(pe.sections)+len(sections))
    def field(name,value):struct.pack_into('<I',result,pe.OPTIONAL_HEADER.get_field_absolute_offset(name),value)
    field('SizeOfImage',align(gate_rva+len(gates),0x1000))
    field('SizeOfCode',pe.OPTIONAL_HEADER.SizeOfCode+sum(align(len(s['data']),0x200) for s in sections if s['flags']&0x20000000))
    field('SizeOfInitializedData',pe.OPTIONAL_HEADER.SizeOfInitializedData+sum(align(len(s['data']),0x200) for s in sections if not s['flags']&0x20000000))
    for index,rva,size in [(1,metadata_rva,imports_size),(5,metadata_rva+reloc_at,len(relocations))]:struct.pack_into('<II',result,pe.OPTIONAL_HEADER.DATA_DIRECTORY[index].get_file_offset(),rva,size)
    for h in hooks:
        pos=pe.get_offset_from_rva(h['rva']);result[pos:pos+h['size']]=b'\xe9'+struct.pack('<i',h['gate']-h['rva']-5)+b'\x90'*(h['size']-5)
    field('CheckSum',0);field('CheckSum',pefile.PE(data=result).generate_checksum())
    final=pefile.PE(data=result);assert final.verify_checksum()
    for a,b in zip(final.sections,final.sections[1:]):assert b.VirtualAddress==align(a.VirtualAddress+a.Misc_VirtualSize,0x1000),'Nonadjacent image sections'
    exports=lambda p:[(i.name,i.ordinal,i.address) for i in p.DIRECTORY_ENTRY_EXPORT.symbols]
    assert exports(final)==exports(pe)
    old_imports=[(d.dll,[(i.name,i.ordinal,i.address) for i in d.imports]) for d in pe.DIRECTORY_ENTRY_IMPORT]
    assert [(d.dll,[(i.name,i.ordinal,i.address) for i in d.imports]) for d in final.DIRECTORY_ENTRY_IMPORT[:len(old_imports)]]==old_imports
    allowed={pe.get_offset_from_rva(h['rva'])+j for h in hooks for j in range(h['size'])}
    for s in pe.sections:
        for pos in range(s.PointerToRawData,s.PointerToRawData+s.SizeOfRawData):assert raw[pos]==result[pos] or pos in allowed,hex(pos)
    old_reloc={(e.type,e.rva) for b in pe.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type}
    helper_reloc={(e.type,bias+e.rva) for b in helper.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type}
    actual={(e.type,e.rva) for b in final.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type}
    assert actual==(old_reloc-{(3,r) for r in removed_reloc})|helper_reloc|{(3,r) for r in new_reloc}
    assert all(not(s.Characteristics&0x20000000 and s.Characteristics&0x80000000) for s in final.sections)
    assert source.read_bytes()==raw
    output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(result)
    evidence=dict(version='V3.14-login',source_sha256=sha(raw),sha256=sha(result),hooks=hooks,functions=functions,sections=[dict(name=s['name'].decode(),rva=s['rva'],size=s['size'],flags=hex(s['flags'])) for s in sections],fragment_bias=bias,added_imports=[d.dll.decode() for d in helper.DIRECTORY_ENTRY_IMPORT],removed_overwritten_relocations=removed_reloc,original_exports_preserved=True,original_imports_preserved=True,original_sections_only_listed_hooks_changed=True,iat_rva=iat_start,added_client_dll=False)
    report.write_text(json.dumps(evidence,indent=2),encoding='utf-8');print('HANDSHAKE_CANDIDATE',sha(result),len(result))
