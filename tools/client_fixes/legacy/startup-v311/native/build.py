"""Repair the remote-occupant tail of the native death notification."""
from pathlib import Path
import hashlib
import json
import struct
import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

work=Path(__file__).resolve().parent
root=work.parents[2]
old=next((root/"更新文件").glob("V3.10-*/Bin/Sephiroth.dll"))
source=old.read_bytes()
digest=lambda data:hashlib.sha256(data).hexdigest()
assert digest(source)=="4c2798dd19e10e74be827760385c414ec9963ae64b9931e2aa6e2f863031cdd6"
p=pefile.PE(data=source)
new=bytearray(source)
ks=Ks(KS_ARCH_X86,KS_MODE_32)
reloc={r.rva for group in p.DIRECTORY_ENTRY_BASERELOC for r in group.entries if r.type}
changes=[]
def asm(address,code):
    return bytes(ks.asm(code,address)[0])
def change_file(off,expected,data,reason):
    assert len(expected)==len(data) and new[off:off+len(data)]==expected
    new[off:off+len(data)]=data
    changes.append(dict(file_offset=off,size=len(data),purpose=reason))
def replace(rva,expected,code,reason):
    expect=bytes.fromhex(expected)
    replacement=asm(rva,code)
    assert len(replacement)<=len(expect)
    assert not any(rva-3<=r<rva+len(expect) for r in reloc)
    change_file(p.get_offset_from_rva(rva),expect,replacement.ljust(len(expect),b'\x90'),reason)

# The original function last reads the packet ID scratch (-14h) before the
# remote controller is found. The exception path initializes -18h itself.
# These two slots now belong to this invocation, including during nested calls.
section=next(s for s in p.sections if s.Name.rstrip(b'\0')==b'.pawnchk')
start=section.VirtualAddress+(section.Misc_VirtualSize+15)//16*16
first=asm(start,"""
    mov ecx,[esi+0x3cc]
    mov [ebp-0x14],ecx
    mov eax,[ecx+0x28]
    mov [ebp-0x18],eax
    mov edx,[edi]
    call edx
    xor edi,edi
    mov eax,[ebp-0x14]
    cmp eax,[esi+0x3cc]
    jne 0x9f355
    mov eax,[ebp-0x18]
    jmp 0x9f313
""")
second_start=start+len(first)
second=asm(second_start,"""
    mov eax,[ebx+0x60]
    mov ecx,[ebp-0x14]
    cmp [eax+0xb2c],ecx
    jne 0x9f374
    mov [eax+0xb2c],edi
    jmp 0x9f374
""")
end=second_start+len(second)-section.VirtualAddress
assert end<=section.SizeOfRawData and section.Characteristics==0x60000020
assert not reloc.intersection(range(start-3,start+len(first)+len(second)))
change_file(section.PointerToRawData+start-section.VirtualAddress,bytes(len(first)+len(second)),first+second,"death event snapshot and per-target completion")
assert new[section.PointerToRawData+section.Misc_VirtualSize:section.PointerToRawData+start-section.VirtualAddress]==bytes(start-section.VirtualAddress-section.Misc_VirtualSize)
change_file(section.get_field_absolute_offset('Misc_VirtualSize'),struct.pack('<I',section.Misc_VirtualSize),struct.pack('<I',end),"expose the extra functions in the existing executable section")
replace(0x9f2fe,"8b8ecc0300008b17ffd2",f"jmp {start}","dispatch the original state change with its pawn identity")
replace(0x9f35e,"3b96cc030000","cmp edx,[ebp-0x14]","LockedTarget belongs to the notified pawn")
replace(0x9f36b,"8b436089b82c0b0000",f"jmp {second_start}","respect target replacement inside TargetDead")
replace(0x9f37d,"3b8ecc030000","cmp ecx,[ebp-0x14]","SecondSkillTarget belongs to the notified pawn")
replace(0x9f394,"3b96cc030000","cmp edx,[ebp-0x14]","Hit.Actor belongs to the notified pawn")
checksum=p.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum')
change_file(checksum,source[checksum:checksum+4],struct.pack('<I',pefile.PE(data=new).generate_checksum()),"update PE image checksum")
q=pefile.PE(data=new);assert q.verify_checksum() and q.OPTIONAL_HEADER.SizeOfImage==p.OPTIONAL_HEADER.SizeOfImage and len(new)==len(source)
assert all(q.get_data(r,4)==p.get_data(r,4) for r in reloc)
for p0,q0 in zip(p.DIRECTORY_ENTRY_EXPORT.symbols,q.DIRECTORY_ENTRY_EXPORT.symbols):assert (p0.address,p0.name,p0.ordinal)==(q0.address,q0.name,q0.ordinal)
assert [(m.dll,[i.name for i in m.imports]) for m in p.DIRECTORY_ENTRY_IMPORT]==[(m.dll,[i.name for i in m.imports]) for m in q.DIRECTORY_ENTRY_IMPORT]
out=work/"candidate";out.mkdir(exist_ok=True)
(out/"Sephiroth.dll").write_bytes(new)
(work/"build.json").write_text(json.dumps(dict(previous=digest(source),candidate=digest(new),changes=changes,relocations=len(reloc),image_size=q.OPTIONAL_HEADER.SizeOfImage),indent=2),"utf8")
print(digest(new))
