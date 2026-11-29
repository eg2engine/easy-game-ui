"""Embed shared allocator locking into the pinned V3 SEP; no deployment."""
from pathlib import Path
import argparse,struct,hashlib,json
import pefile,capstone
from keystone import Ks,KS_ARCH_X86,KS_MODE_32
ASM=Ks(KS_ARCH_X86,KS_MODE_32)
align=lambda n,a:(n+a-1)//a*a
sha=lambda b:hashlib.sha256(b).hexdigest()

def build(source,fragment,output,report):
    raw=source.read_bytes();assert sha(raw)=='c5f0a2fc5f621a0d2345e7a4b9fff72a3ac419b79c4b8593578d7982208aed34'
    assert not output.exists() and not report.exists()
    pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase;h=pefile.PE(str(fragment));size=pe.OPTIONAL_HEADER.SizeOfImage
    first=min(s.VirtualAddress for s in h.sections);bias=size-first;h.relocate_image(base+bias)
    sections=[]
    for s in h.sections:
        if s.Name.rstrip(b'\0')==b'.reloc':continue
        sections.append(dict(name=b'.mptext' if s.Characteristics&0x20000000 else b'.mpdata',rva=bias+s.VirtualAddress,size=s.Misc_VirtualSize,data=bytearray(h.get_data(s.VirtualAddress,s.SizeOfRawData)),flags=0x60000020 if s.Characteristics&0x20000000 else (0xc0000040 if s.Characteristics&0x80000000 else 0x40000040)))
    def write(rva,data):
        s=next(s for s in sections if s['rva']<=rva and rva+len(data)<=s['rva']+len(s['data']))
        at=rva-s['rva'];s['data'][at:at+len(data)]=data
    functions={s.name.decode():bias+s.address for s in h.DIRECTORY_ENTRY_EXPORT.symbols if s.name}
    imports=[];iat=bytearray();remap={}
    iat_rva=align(max(s['rva']+s['size'] for s in sections),0x1000)
    for lib in h.DIRECTORY_ENTRY_IMPORT:
        assert lib.dll.lower() in [b'kernel32.dll',b'msvcr90.dll',b'user32.dll']
        oft=lib.struct.OriginalFirstThunk or lib.struct.FirstThunk
        first_thunk=iat_rva+len(iat)
        for i in range(len(lib.imports)):
            value=struct.unpack('<I',h.get_data(oft+4*i,4))[0]
            if not value&0x80000000:value+=bias
            write(bias+oft+4*i,struct.pack('<I',value));iat.extend(struct.pack('<I',value))
            remap[base+bias+lib.struct.FirstThunk+4*i]=base+first_thunk+4*i
        iat.extend(bytes(4))
        imports.append(struct.pack('<IIIII',bias+oft,0,0,bias+lib.struct.Name,first_thunk))
    # Keep the compiler's exception scope tables read-only. The Windows loader
    # must nevertheless be able to write the appended IAT, which is outside
    # SEP's original IAT directory. Give only those slots a separate RW page.
    for block in h.DIRECTORY_ENTRY_BASERELOC:
        for entry in block.entries:
            if entry.type!=pefile.RELOCATION_TYPE['IMAGE_REL_BASED_HIGHLOW']:continue
            value=struct.unpack('<I',h.get_data(entry.rva,4))[0]
            if value in remap:write(bias+entry.rva,struct.pack('<I',remap[value]))
    sections.append(dict(name=b'.mpiat',rva=iat_rva,size=len(iat),data=iat,flags=0xc0000040))
    at=align(iat_rva+len(iat),0x1000)
    metadata=bytearray(pe.get_data(pe.OPTIONAL_HEADER.DATA_DIRECTORY[1].VirtualAddress,20*len(pe.DIRECTORY_ENTRY_IMPORT)))
    metadata.extend(b''.join(imports)+bytes(20));import_size=len(metadata)
    metadata.extend(bytes(-len(metadata)%4));safe_at=len(metadata)
    config=pe.DIRECTORY_ENTRY_LOAD_CONFIG.struct;helper_config=h.DIRECTORY_ENTRY_LOAD_CONFIG.struct
    original_handlers=list(struct.unpack('<'+'I'*config.SEHandlerCount,pe.get_data(config.SEHandlerTable-base,4*config.SEHandlerCount)))
    helper_handlers=list(struct.unpack('<'+'I'*helper_config.SEHandlerCount,h.get_data(helper_config.SEHandlerTable-base-bias,4*helper_config.SEHandlerCount)))
    safe=sorted(set(original_handlers+[bias+x for x in helper_handlers]));metadata.extend(struct.pack('<'+'I'*len(safe),*safe))
    relocation_at=len(metadata);blocks=[]
    for block in getattr(pe,'DIRECTORY_ENTRY_BASERELOC',[]):
        off=block.struct.get_file_offset();blocks.append(raw[off:off+block.struct.SizeOfBlock])
    for block in h.DIRECTORY_ENTRY_BASERELOC if hasattr(pe,'DIRECTORY_ENTRY_BASERELOC') else []:
        off=block.struct.get_file_offset();data=bytearray(h.__data__[off:off+block.struct.SizeOfBlock]);struct.pack_into('<I',data,0,bias+block.struct.VirtualAddress);blocks.append(data)
    relocations=b''.join(blocks);metadata.extend(relocations)
    sections.append(dict(name=b'.mpmeta',rva=at,size=len(metadata),data=metadata,flags=0x40000040))
    gate_rva=align(at+len(metadata),0x1000);gates=bytearray();hooks=[]
    for name,entry,body in [('Free',0x5f70,'KXPoolFreeBody'),('Realloc',0x5de0,'KXPoolReallocBody')]:
        original=pe.get_data(entry,5);assert original==bytes.fromhex('558bec6aff')
        while len(gates)%16:gates.append(0xcc)
        gate=gate_rva+len(gates)
        gates.extend(bytes(ASM.asm(f'pop eax\npush ecx\npush eax\njmp {base+functions["KXPool"+name]}',base+gate)[0]))
        while len(gates)%16:gates.append(0xcc)
        trampoline=gate_rva+len(gates)
        gates.extend(bytes(ASM.asm(f'pop edx\npop ecx\npush edx\npush ebp\nmov ebp,esp\npush -1\njmp {base+entry+5}',base+trampoline)[0]))
        assert h.get_data(functions[body]-bias,6)==bytes.fromhex('b84c50584bcc')
        write(functions[body],b'\xe9'+struct.pack('<i',trampoline-functions[body]-5))
        hooks.append(dict(name=name,rva=entry,size=5,before=original.hex(),gate=gate,trampoline=trampoline))
    while len(gates)%16:gates.append(0xcc)
    gate=gate_rva+len(gates)
    save='pushfd\npushad\nmov ebp,esp\nsub esp,0x210\nand esp,-16\nfxsave [esp]\n'
    restore='fxrstor [esp]\nmov esp,ebp\npopad\npopfd\n'
    text=save+f'xor eax,eax\nmov edx,dword ptr [ebp+0x24]\nmov ecx,dword ptr [ebp+8]\ncmp edx,{base+0x5bfd}\nje small\ncmp edx,{base+0x5d06}\njne log\nmov eax,dword ptr [ecx+8]\njmp log\nsmall:\nmov eax,dword ptr [ecx-0x18]\nlog:\npush eax\npush dword ptr [ebp+0x18]\ncall {base+functions["KXPoolOOM"]}\n'+restore+f'push 0\npush {base+0x21014}\njmp {base+0x3e07}'
    gates.extend(bytes(ASM.asm(text,base+gate)[0]));original=pe.get_data(0x3e00,7);assert original==bytes.fromhex('6a006814109210')
    hooks.append(dict(name='AllocationFailureDiagnostics',rva=0x3e00,size=7,before=original.hex(),gate=gate))
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);decoder.detail=True;decoder.skipdata=True
    for s in pe.sections:
        if not s.Characteristics&0x20000000:continue
        for ins in decoder.disasm(s.get_data(),base+s.VirtualAddress):
            if not ins.id or not(ins.group(capstone.CS_GRP_JUMP) or ins.group(capstone.CS_GRP_CALL)):continue
            for op in ins.operands:
                if op.type==capstone.x86.X86_OP_IMM:
                    assert not any(x['rva']<op.imm-base<x['rva']+x['size'] for x in hooks),('branch enters detour',ins.address,op.imm)
    sections.append(dict(name=b'.mpgate',rva=gate_rva,size=len(gates),data=gates,flags=0x60000020))
    result=bytearray(raw);header=pe.sections[-1].get_file_offset()+40
    assert header+40*len(sections)<=pe.OPTIONAL_HEADER.SizeOfHeaders and raw[header:header+40*len(sections)]==bytes(40*len(sections))
    for i,s in enumerate(sections):
        pos=align(len(result),pe.OPTIONAL_HEADER.FileAlignment);n=align(len(s['data']),pe.OPTIONAL_HEADER.FileAlignment)
        result.extend(bytes(pos-len(result))+s['data']+bytes(n-len(s['data'])))
        result[header+i*40:header+(i+1)*40]=struct.pack('<8sIIIIIIHHI',s['name'],s['size'],s['rva'],n,pos,0,0,0,0,s['flags'])
    def field(structure,key,value):struct.pack_into('<I',result,structure.get_field_absolute_offset(key),value)
    struct.pack_into('<H',result,pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),len(pe.sections)+len(sections))
    field(pe.OPTIONAL_HEADER,'SizeOfImage',align(gate_rva+len(gates),0x1000))
    field(pe.OPTIONAL_HEADER,'SizeOfCode',pe.OPTIONAL_HEADER.SizeOfCode+sum(align(len(s['data']),0x200) for s in sections if s['flags']&0x20000000))
    field(pe.OPTIONAL_HEADER,'SizeOfInitializedData',pe.OPTIONAL_HEADER.SizeOfInitializedData+sum(align(len(s['data']),0x200) for s in sections if not s['flags']&0x20000000))
    field(config,'SEHandlerTable',base+at+safe_at);field(config,'SEHandlerCount',len(safe))
    for index,rva,n in [(1,at,import_size)]+([(5,at+relocation_at,len(relocations))] if relocations else []):struct.pack_into('<II',result,pe.OPTIONAL_HEADER.DATA_DIRECTORY[index].get_file_offset(),rva,n)
    for hook in hooks:
        pos=pe.get_offset_from_rva(hook['rva']);result[pos:pos+hook['size']]=b'\xe9'+struct.pack('<i',hook['gate']-hook['rva']-5)+b'\x90'*(hook['size']-5)
    field(pe.OPTIONAL_HEADER,'CheckSum',0);field(pe.OPTIONAL_HEADER,'CheckSum',pefile.PE(data=result).generate_checksum())
    final=pefile.PE(data=result);assert final.verify_checksum()
    assert final.DIRECTORY_ENTRY_LOAD_CONFIG.struct.SEHandlerCount==config.SEHandlerCount+helper_config.SEHandlerCount
    allowed=[(pe.get_offset_from_rva(x['rva']),x['size']) for x in hooks]+[(config.get_field_absolute_offset('SEHandlerTable'),8)]
    for section in pe.sections:
        lo=section.PointerToRawData;hi=lo+section.SizeOfRawData
        assert all(a==b or any(start<=lo+i<start+n for start,n in allowed) for i,(a,b) in enumerate(zip(raw[lo:hi],result[lo:hi])))
    assert source.read_bytes()==raw
    output.parent.mkdir(exist_ok=True,parents=True);output.write_bytes(result)
    report.write_text(json.dumps(dict(version='V3.1-memory-pool',source_sha256=sha(raw),sha256=sha(result),hooks=hooks,functions=functions,original_safeseh_count=config.SEHandlerCount,final_safeseh_count=len(safe),imports=[d.dll.decode() for d in h.DIRECTORY_ENTRY_IMPORT],no_added_client_dll=True),indent=2),encoding='utf-8')
    print('MEMORY_POOL_CANDIDATE',sha(result))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['source','fragment','output','report']:p.add_argument('--'+n,required=True,type=Path)
    a=p.parse_args();build(a.source,a.fragment,a.output,a.report)
