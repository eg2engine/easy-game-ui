"""Append HWND display-dirty notifications to the pinned V3.8 WinDrv image."""
from pathlib import Path
import hashlib, json, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
import pefile
import capstone

W=Path(__file__).resolve().parent;ROOT=W.parents[2]
SOURCE=next((ROOT/'更新文件').glob('V3.6-*/Bin/WinDrv.dll'))
PIN='682a96fb8d842b8c85d840dcc25e2d366e5146c9348fcae384590505a02b1204'
PROPERTY='KX.D3D9.DisplayDirty'
raw=SOURCE.read_bytes();sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(raw)==PIN
pe=pefile.PE(data=raw);base=pe.OPTIONAL_HEADER.ImageBase
align=lambda x,n:(x+n-1)//n*n
section_rva=align(pe.OPTIONAL_HEADER.SizeOfImage,pe.OPTIONAL_HEADER.SectionAlignment)
section_file=align(len(raw),pe.OPTIONAL_HEADER.FileAlignment)
section_data=bytearray()
def put(b,boundary=4):
    section_data.extend(bytes((-len(section_data))%boundary));rva=section_rva+len(section_data);section_data.extend(b);return rva

property_rva=put((PROPERTY+'\0').encode('utf-16-le'))
dll_rva=put(b'USER32.dll\0')
hint_name=put(b'\0\0SetPropW\0',2)
lookup=put(struct.pack('<II',hint_name,0))
iat=put(struct.pack('<II',hint_name,0))
original_import=pe.OPTIONAL_HEADER.DATA_DIRECTORY[1]
descriptor_bytes=bytearray()
for i in range(len(pe.DIRECTORY_ENTRY_IMPORT)):
    descriptor_bytes.extend(pe.get_data(original_import.VirtualAddress+i*20,20))
descriptor_bytes.extend(struct.pack('<IIIII',lookup,0,0,dll_rva,iat)+bytes(20))
import_rva=put(descriptor_bytes)

assembler=Ks(KS_ARCH_X86,KS_MODE_32)
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32);md.detail=True
old_reloc=pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
# Keep loader-written IAT data in RW pages, separately from executable stubs.
code_rva=align(section_rva+len(section_data)+old_reloc.Size+64,pe.OPTIONAL_HEADER.SectionAlignment)
code_data=bytearray();hooks=[];relocations=[]
for kind,site in [('windows',0x16638),('game',0x18515)]:
    original=bytes.fromhex('81ff00010000')
    assert pe.get_data(site,6)==original
    code_data.extend(b'\xcc'*((-len(code_data))%16))
    entry=code_rva+len(code_data)
    asm=f'''
        pushfd
        pushad
        cmp edi, 0x7e
        je mark
        cmp edi, 0x219
        jne done
    mark:
        mov ecx, [esi + 0x1b0]
        test ecx, ecx
        jz done
        mov ecx, [ecx + 4]
        test ecx, ecx
        jz done
        push 1
        push {base+property_rva:#x}
        push ecx
        call dword ptr [{base+iat:#x}]
    done:
        popad
        popfd
        cmp edi, 0x100
        jmp {base+site+6:#x}
    '''
    code,_=assembler.asm(asm,base+entry,as_bytes=True)
    code_data.extend(code)
    # Only the property address and IAT slot are absolute new image pointers.
    for ins in md.disasm(code,base+entry):
        if ins.id==capstone.x86.X86_INS_PUSH and ins.operands[0].type==capstone.x86.X86_OP_IMM and ins.operands[0].imm==base+property_rva:
            relocations.append(ins.address-base+ins.imm_offset)
        if ins.id==capstone.x86.X86_INS_CALL and ins.operands[0].type==capstone.x86.X86_OP_MEM and ins.operands[0].mem.disp==base+iat:
            relocations.append(ins.address-base+ins.disp_offset)
    hooks.append(dict(kind=kind,site=site,entry=entry,size=len(code),old=original.hex(),code=bytes(code).hex()))
assert len(relocations)==4

# Preserve every old base relocation and append the four new absolute operands.
reloc_bytes=bytearray(pe.get_data(old_reloc.VirtualAddress,old_reloc.Size))
pages={}
for addr in relocations:pages.setdefault(addr&~0xfff,[]).append(0x3000|(addr&0xfff))
for page,entries in sorted(pages.items()):
    if len(entries)%2:entries.append(0)
    reloc_bytes.extend(struct.pack('<II',page,8+2*len(entries))+struct.pack('<'+'H'*len(entries),*entries))
reloc_rva=put(reloc_bytes)
assert align(section_rva+len(section_data),pe.OPTIONAL_HEADER.SectionAlignment)==code_rva

out=bytearray(raw);out.extend(bytes(section_file-len(out)))
out.extend(section_data);out.extend(bytes(align(len(out),pe.OPTIONAL_HEADER.FileAlignment)-len(out)))
code_file=len(out);out.extend(code_data);out.extend(bytes(align(len(out),pe.OPTIONAL_HEADER.FileAlignment)-len(out)))
new_header=pe.sections[-1].get_file_offset()+40
assert new_header+80<=pe.OPTIONAL_HEADER.SizeOfHeaders
assert raw[new_header:new_header+80]==bytes(80)
struct.pack_into('<8sIIIIIIHHI',out,new_header,b'.dispdt\0',len(section_data),section_rva,
    align(len(section_data),pe.OPTIONAL_HEADER.FileAlignment),section_file,0,0,0,0,0xc0000040)
struct.pack_into('<8sIIIIIIHHI',out,new_header+40,b'.dispev\0',len(code_data),code_rva,
    align(len(code_data),pe.OPTIONAL_HEADER.FileAlignment),code_file,0,0,0,0,0x60000020)
struct.pack_into('<H',out,pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),len(pe.sections)+2)
struct.pack_into('<I',out,pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfImage'),align(code_rva+len(code_data),pe.OPTIONAL_HEADER.SectionAlignment))
struct.pack_into('<I',out,pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfCode'),pe.OPTIONAL_HEADER.SizeOfCode+align(len(code_data),pe.OPTIONAL_HEADER.FileAlignment))
struct.pack_into('<I',out,pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfInitializedData'),pe.OPTIONAL_HEADER.SizeOfInitializedData+align(len(section_data),pe.OPTIONAL_HEADER.FileAlignment))
struct.pack_into('<II',out,original_import.get_file_offset(),import_rva,len(descriptor_bytes))
struct.pack_into('<II',out,old_reloc.get_file_offset(),reloc_rva,len(reloc_bytes))
for h in hooks:
    off=pe.get_offset_from_rva(h['site']);out[off:off+6]=b'\xe9'+struct.pack('<i',h['entry']-h['site']-5)+b'\x90'

# Every old byte outside explicitly reviewed header fields and 12 hook bytes stays.
allowed=set(range(new_header,new_header+80))
for at,n in [(pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),2),
    (pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfImage'),4),
    (pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfCode'),4),
    (pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfInitializedData'),4),
    (original_import.get_file_offset(),8),(old_reloc.get_file_offset(),8),
    (pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'),4)]:allowed.update(range(at,at+n))
for h in hooks:allowed.update(range(pe.get_offset_from_rva(h['site']),pe.get_offset_from_rva(h['site'])+6))
for i,(a,b) in enumerate(zip(raw,out)):
    if a!=b:assert i in allowed,hex(i)
check=pefile.PE(data=bytes(out))
struct.pack_into('<I',out,check.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'),check.generate_checksum())
check=pefile.PE(data=bytes(out));assert check.verify_checksum()
assert len(check.DIRECTORY_ENTRY_IMPORT)==len(pe.DIRECTORY_ENTRY_IMPORT)+1
new_import=check.DIRECTORY_ENTRY_IMPORT[-1]
assert new_import.dll==b'USER32.dll' and [i.name for i in new_import.imports]==[b'SetPropW']
old_symbols=[(x.dll,[(i.name,i.ordinal,i.address) for i in x.imports]) for x in pe.DIRECTORY_ENTRY_IMPORT]
new_symbols=[(x.dll,[(i.name,i.ordinal,i.address) for i in x.imports]) for x in check.DIRECTORY_ENTRY_IMPORT[:-1]]
assert old_symbols==new_symbols
old_relocs={(e.rva,e.type) for block in pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type}
new_relocs={(e.rva,e.type) for block in check.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type}
assert new_relocs==old_relocs|{(x,3) for x in relocations}
assert [(e.ordinal,e.name,e.address) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols]==[(e.ordinal,e.name,e.address) for e in check.DIRECTORY_ENTRY_EXPORT.symbols]

candidate=W/'candidate';candidate.mkdir(exist_ok=True,parents=True)
(candidate/'WinDrv.dll').write_bytes(out)
report=dict(source=str(SOURCE),before_sha256=PIN,after_sha256=sha(out),property=PROPERTY,
    policy='WM_DISPLAYCHANGE and WM_DEVICECHANGE set HWND property 1; all D3D work deferred',
    hooks=hooks,property_rva=property_rva,iat_rva=iat,new_data_section_rva=section_rva,new_code_section_rva=code_rva,
    relocations=relocations,imports_preserved=True,exports_preserved=True,old_code_elsewhere_unchanged=True)
(W/'build-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='hooks'},indent=2,ensure_ascii=False))
