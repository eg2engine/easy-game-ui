"""Build the x86 creature departure handler against the published V3.11 image."""
from pathlib import Path
import hashlib
import json
import struct
import subprocess
import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

here=Path(__file__).resolve().parent
root=here.parents[2]
old=next((root/"更新文件").glob("V3.11-*/Bin/Sephiroth.dll")).read_bytes()
digest=lambda data: hashlib.sha256(data).hexdigest()
assert digest(old)=="8f398ceea4aeab93cd6068f0857fd2350741e1acc6c24dbec0537b82e580c10f"
subprocess.run(["cmd","/d","/c","native_build.cmd"],cwd=here,check=True)
obj=(here/"moveout.obj").read_bytes()
machine,n,_,syms,count,options,_=struct.unpack_from("<HHIIIHH",obj)
assert machine==0x14c and options==0
rows=[struct.unpack_from("<8sIIIIIIHHI",obj,20+i*40) for i in range(n)]
records=[struct.unpack_from("<8sIhHBB",obj,syms+18*i) for i in range(count)]
off,section=next((v,s) for key,v,s,t,cl,a in records if key.rstrip(b"\0")==b"_retire")
code=rows[section-1]
assert off==0 and code[0].startswith(b".text") and code[7]==0, (code,records)
body=obj[code[4]:code[4]+code[3]]

p=pefile.PE(data=old)
o=p.OPTIONAL_HEADER
align=lambda v,a:(v+a-1)//a*a
rva=o.SizeOfImage
entry=align(rva+len(body),16)
ks=Ks(KS_ARCH_X86,KS_MODE_32)
def assembly(address,code):
    return bytes(ks.asm(code,address)[0])
wrapper=assembly(entry,f"""
    call pic
    pic: pop eax
    sub eax,{entry+5}
    push dword ptr [ebp+8]
    push ebx
    push edi
    push eax
    call {rva}
    add esp,16
    jmp 0x7736b
""")
payload=body+b"\xcc"*(entry-rva-len(body))+wrapper
buf=bytearray(old)
replacements=[]
def edit(at,data):
    replacements.append((at,len(data)))
    buf[at:at+len(data)]=data
header=p.sections[-1].get_file_offset()+40
assert header+40<=o.SizeOfHeaders and not any(old[header:header+40])
assert not p.get_overlay_data_start_offset() and not o.DATA_DIRECTORY[4].Size
ptr=align(len(buf),o.FileAlignment)
size=align(len(payload),o.FileAlignment)
edit(header,struct.pack('<8sIIIIIIHHI',b'.viewout',len(payload),rva,size,ptr,0,0,0,0,0x60000020))
edit(p.FILE_HEADER.get_field_absolute_offset("NumberOfSections"),struct.pack("<H",p.FILE_HEADER.NumberOfSections+1))
edit(o.get_field_absolute_offset("SizeOfImage"),struct.pack("<I",align(rva+len(payload),o.SectionAlignment)))
edit(o.get_field_absolute_offset("SizeOfCode"),struct.pack("<I",o.SizeOfCode+size))
target=p.get_offset_from_rva(0x7720e)
assert old[target:target+5]==bytes.fromhex("8b734485f6")
assert not any(0x7720b<=e.rva<0x77213 and e.type for b in p.DIRECTORY_ENTRY_BASERELOC for e in b.entries)
edit(target,assembly(0x7720e,f"jmp {entry}"))
buf+=bytes(ptr-len(buf))+payload+bytes(size-len(payload))
edit(o.get_field_absolute_offset("CheckSum"),struct.pack("<I",pefile.PE(data=buf).generate_checksum()))
q=pefile.PE(data=buf)
assert q.verify_checksum()
restored=bytearray(buf[:len(old)])
for at,sz in replacements:restored[at:at+sz]=old[at:at+sz]
assert restored==old
assert all(q.get_data(e.rva,4)==p.get_data(e.rva,4) for b in p.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type)
assert [(s.name,s.address,s.ordinal) for s in p.DIRECTORY_ENTRY_EXPORT.symbols]==[(s.name,s.address,s.ordinal) for s in q.DIRECTORY_ENTRY_EXPORT.symbols]
assert [(g.dll,[i.name for i in g.imports]) for g in p.DIRECTORY_ENTRY_IMPORT]==[(g.dll,[i.name for i in g.imports]) for g in q.DIRECTORY_ENTRY_IMPORT]
out=here/"candidate";out.mkdir(exist_ok=True)
(out/"Sephiroth.dll").write_bytes(buf)
report=dict(base=digest(old),candidate=digest(buf),entry=hex(entry),function=hex(rva),
            changes=replacements,body=len(body),size=len(buf))
(here/"build.json").write_text(json.dumps(report,indent=2),"utf8")
print(report)
