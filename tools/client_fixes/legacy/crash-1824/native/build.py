"""Keep attack-result metadata and local completion independent of the creature's lifetime."""
from pathlib import Path
import hashlib
import json
import struct
import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

here=Path(__file__).resolve().parent
previous=next((here.parents[2]/"更新文件").glob("V3.12.1-*/Bin/Sephiroth.dll"))
raw=previous.read_bytes()
def sha(data): return hashlib.sha256(data).hexdigest()
assert sha(raw)=="a4f280d8d358196cc474eb53e83a8d13c06745317c1591e58708d4ad679789ec"
p=pefile.PE(data=raw)
asm=Ks(KS_ARCH_X86,KS_MODE_32)
relocs={s.rva for g in p.DIRECTORY_ENTRY_BASERELOC for s in g.entries if s.type}
buf=bytearray(raw)
last=p.sections[-1]
assert last.Name.rstrip(b'\0')==b'.viewout' and last.Characteristics==0x60000020
assert last.PointerToRawData+last.SizeOfRawData==len(raw)
align=lambda x,n:(x+n-1)//n*n
start=last.VirtualAddress+align(last.Misc_VirtualSize,16)
blocks={}
extra=bytearray()
edits=[]
def assemble(rva,code):return bytes(asm.asm(code,rva)[0])
def block(name,code):
    loc=start+len(extra)
    blocks[name]=loc
    extra.extend(assemble(loc,code))
    return loc
def edit(off,data):
    edits.append((off,len(data)))
    buf[off:off+len(data)]=data
def branch(rva,old,code):
    old=bytes.fromhex(old)
    assert p.get_data(rva,len(old))==old and not any(rva-3<=x<rva+len(old) for x in relocs)
    compiled=assemble(rva,code); assert len(compiled)<=len(old)
    edit(p.get_offset_from_rva(rva),compiled.ljust(len(old),b'\x90'))

# Both helpers preserve nonvolatile registers. ECX holds the input and EAX the
# verified result. The class-check routines below are the game's existing casts.
owner=block("monster_record_controller", """
    push esi
    mov esi,ecx
    test esi,esi
    jz reject
    test dword ptr [esi+0x70],0x1000
    jnz reject
    push dword ptr [esi+0x44]
    call 0x41c50
    add esp,4
    test eax,eax
    jz end
    test dword ptr [eax+0x70],0x1000
    jnz reject
    cmp [eax+0x588],esi
    je end
    reject: xor eax,eax
    end: pop esi
    ret
""")
live=block("controller_live_creature","""
    push esi
    mov esi,ecx
    test esi,esi
    jz reject
    test dword ptr [esi+0x70],0x1000
    jnz reject
    push dword ptr [esi+0x3cc]
    call 0x41b90
    add esp,4
    test eax,eax
    jz end
    cmp [eax+0x3cc],esi
    jne reject
    test dword ptr [eax+0x70],0x1000
    jnz reject
    test byte ptr [eax+0x948],1
    jz end
    reject: xor eax,eax
    end: pop esi
    ret
""")
dispatch=block("dispatch", f"""
    mov ecx,ebx
    call {owner}
    test eax,eax
    jz 0xa3a26
    lea ecx,[ebp-0x28]
    push ecx
    mov ecx,eax
    call 0x44a70
    jmp 0xa3a26
""")
# The serializer also has an exported entry. Its InPMsg cursor must advance as
# usual even if it is called directly during teardown. Keep the two scratch
# slots outside the exception handler's own locals at -18h/-1ch.
data=block("process_health_and_model", f"""
    push eax
    push dword ptr [edi+0x588]
    call 0x41b60
    add esp,4
    mov [ebp-0x28],eax
    mov ecx,eax
    call {owner}
    cmp eax,edi
    jne no_record
    mov ecx,edi
    call {live}
    mov [ebp-0x2c],eax
    pop edx
    test edx,edx
    jnz with_hp
    xor ecx,ecx
    jmp 0x44b51
    with_hp:
    test eax,eax
    jz 0x44b24
    jmp 0x44ae4
    no_record:
    pop eax
    test eax,eax
    jz 0x44b8f
    mov ecx,esi
    call 0x964c0
    mov ecx,esi
    call 0x964c0
    jmp 0x44b8f
""")
ui=block("check_damage_recipient",f"""
    cmp dword ptr [ebp-0x2c],0
    je 0x44b8f
    mov ecx,[ebp-0x28]
    call {owner}
    cmp eax,edi
    jne 0x44b8f
    mov ecx,eax
    call {live}
    cmp eax,[ebp-0x2c]
    jne 0x44b8f
    jmp 0x44b81
""")
delivery=block("send_damage_ui","""
    test ecx,ecx
    jz 0x44b8f
    mov ecx,[ecx+0x60]
    test ecx,ecx
    jz 0x44b8f
    test dword ptr [ecx+0x70],0x1000
    jnz 0x44b8f
    push ebx
    push esi
    push dword ptr [ebp-0x2c]
    call 0xd960
    jmp 0x44b8f
""")
branch(0xa3954,"8d4dd8518b4b44e81011faff",f"jmp {dispatch}")
branch(0x44a81,"83ec18","sub esp,0x20")
branch(0x44acf,"33c93bc1747c",f"jmp {data}")
branch(0x44b78,"53568b87cc03000050",f"jmp {ui}")
branch(0x44b87,"8b4960e8d18dfcff",f"jmp {delivery}")
# These original paths cannot associate a late message with an active result.
# They must leave the wait for a potentially newer local attack untouched.
for rva,expected in [(0xa3901,"0f8431010000"),(0xa390e,"0f8524010000"),(0xa3917,"0f841b010000")]:
    assert p.get_data(rva,6)==bytes.fromhex(expected)

occupied=start-last.VirtualAddress+len(extra)
capacity=align(max(last.SizeOfRawData,occupied),p.OPTIONAL_HEADER.FileAlignment)
assert last.VirtualAddress+align(occupied,p.OPTIONAL_HEADER.SectionAlignment)<=p.OPTIONAL_HEADER.SizeOfImage
if capacity>last.SizeOfRawData:
    buf.extend(bytes(capacity-last.SizeOfRawData))
    edit(last.get_field_absolute_offset('SizeOfRawData'),struct.pack('<I',capacity))
    edit(p.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfCode'),struct.pack('<I',p.OPTIONAL_HEADER.SizeOfCode+capacity-last.SizeOfRawData))
assert not any(buf[last.PointerToRawData+start-last.VirtualAddress:last.PointerToRawData+occupied])
edit(last.PointerToRawData+start-last.VirtualAddress,extra)
edit(last.get_field_absolute_offset('Misc_VirtualSize'),struct.pack('<I',occupied))
edit(p.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'),struct.pack('<I',pefile.PE(data=buf).generate_checksum()))
q=pefile.PE(data=buf)
assert q.verify_checksum() and q.OPTIONAL_HEADER.SizeOfImage==p.OPTIONAL_HEADER.SizeOfImage
assert all(q.get_data(r,4)==p.get_data(r,4) for r in relocs)
assert [(x.name,x.ordinal,x.address) for x in p.DIRECTORY_ENTRY_EXPORT.symbols]==[(x.name,x.ordinal,x.address) for x in q.DIRECTORY_ENTRY_EXPORT.symbols]
assert [(m.dll,[i.name for i in m.imports]) for m in p.DIRECTORY_ENTRY_IMPORT]==[(m.dll,[i.name for i in m.imports]) for m in q.DIRECTORY_ENTRY_IMPORT]
restored=bytearray(buf[:len(raw)])
for offset,n in edits:restored[offset:offset+n]=raw[offset:offset+n]
assert restored==raw
out=here/"candidate";out.mkdir(exist_ok=True)
(out/"Sephiroth.dll").write_bytes(buf)
report=dict(previous=sha(raw),candidate=sha(buf),functions={k:hex(v) for k,v in blocks.items()},changes=edits,virtual_size=occupied)
(here/"build.json").write_text(json.dumps(report,indent=2),"utf8")
print(report)
