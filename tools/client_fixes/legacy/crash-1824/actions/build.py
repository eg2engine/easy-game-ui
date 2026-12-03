"""Retain the range/fire actor identity across movement and per-target callbacks."""
from pathlib import Path
import hashlib, json, struct
import pefile
from keystone import Ks,KS_ARCH_X86,KS_MODE_32

here=Path(__file__).resolve().parent
patch=here.parent/"native"
record=json.loads((patch/"build.json").read_bytes())
source=(patch/"candidate/Sephiroth.dll").read_bytes()
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(source)==record["candidate"] and record["previous"]=="a4f280d8d358196cc474eb53e83a8d13c06745317c1591e58708d4ad679789ec"
controller=int(record["functions"]["monster_record_controller"],16)
creature=int(record["functions"]["controller_live_creature"],16)
p=pefile.PE(data=source); b=bytearray(source); ks=Ks(KS_ARCH_X86,KS_MODE_32)
def assemble(address,code):return bytes(ks.asm(code,address)[0])
sec=p.sections[-1];assert sec.Name.rstrip(b"\0")==b".viewout"
begin=sec.VirtualAddress+(sec.Misc_VirtualSize+15)//16*16
extra=bytearray()
def block(code):
    start=begin+len(extra);extra.extend(assemble(start,code));return start
edits=[]
relocs={r.rva for g in p.DIRECTORY_ENTRY_BASERELOC for r in g.entries if r.type}
def edit(rva,old,new):
    off=p.get_offset_from_rva(rva);assert bytes(b[off:off+len(old)])==old
    assert len(old)==len(new) and not any(rva-3<=r<rva+len(old) for r in relocs)
    edits.append((off,len(old)));b[off:off+len(old)]=new
def divert(rv,old,to):
    old=bytes.fromhex(old);edit(rv,old,assemble(rv,f"jmp {to}").ljust(len(old),b"\x90"))
def dispatch(start,target,end):
    # EAX is exactly the SI that the notification retrieved from its ID map.
    thunk=block(f"""mov ecx,eax;call {controller};test eax,eax;jz {end};
        lea ecx,[ebp-0x24];push ecx;mov ecx,eax;call {target};jmp {end}""")
    old=p.get_data(start,end-start)
    assert old[:7] in [bytes.fromhex("8d55dc528b4844"),bytes.fromhex("8d4ddc518b4844")]
    assert old[7:8]==b"\xe8" and end+int.from_bytes(old[8:12],"little",signed=True)==target
    divert(start,old.hex(),thunk)
dispatch(0xa46c5,0x440a0,0xa46d1)
dispatch(0xa3095,0x44700,0xa30a1)
for start,size,exitpoint in ((0x440a0,0x48,0x44350),(0x44700,0x38,0x4495c)):
    # Two invocation-local references below the original locals, one per frame.
    info=size+16; actor=size+20
    edit(start+0x11,bytes((0x83,0xec,size)),bytes((0x83,0xec,size+8)))
    entry=start+0x2d
    keep=block(f"""mov dword ptr [ebp-4],0;test esi,esi;jz {exitpoint};
        mov ecx,[esi+0x588];mov [ebp-{info}],ecx;call {controller};cmp eax,esi;jne {exitpoint};
        mov ecx,esi;call {creature};test eax,eax;jz {exitpoint};mov [ebp-{actor}],eax;jmp {entry+7}""")
    divert(entry,"c745fc00000000",keep)
    check=f"""mov ecx,[ebp-{info}];call {controller};cmp eax,esi;jne {exitpoint};
        mov ecx,esi;call {creature};cmp eax,[ebp-{actor}];jne {exitpoint};"""
    if start==0x440a0:
        # FarMoveActor and NetRecv_ActRange can both change the source binding.
        resume=block(check+"mov ecx,[ebp-0x14];cmp ecx,[ebp-0x1c];jmp 0x441d9")
        divert(0x441d3,"8b4dec3b4de4",resume)
    else:
        resume=block("mov eax,[edi+0xbc];call eax;"+check+"jmp 0x447eb")
        divert(0x447e3,"8b87bc000000ffd0",resume)
vsize=begin+len(extra)-sec.VirtualAddress
assert vsize<=sec.SizeOfRawData
off=sec.PointerToRawData+begin-sec.VirtualAddress
assert not any(b[off:off+len(extra)]);b[off:off+len(extra)]=extra;edits.append((off,len(extra)))
for pos,v in [(sec.get_field_absolute_offset("Misc_VirtualSize"),vsize),(p.OPTIONAL_HEADER.get_field_absolute_offset("CheckSum"),0)]:
    struct.pack_into("<I",b,pos,v);edits.append((pos,4))
struct.pack_into("<I",b,edits[-1][0],pefile.PE(data=b).generate_checksum())
q=pefile.PE(data=b);assert q.verify_checksum() and all(q.get_data(r,4)==p.get_data(r,4) for r in relocs)
orig=bytearray(b)
for pos,length in edits:orig[pos:pos+length]=source[pos:pos+length]
assert orig==source
out=here/"candidate";out.mkdir(exist_ok=True);(out/"Sephiroth.dll").write_bytes(b)
(here/"build.json").write_text(json.dumps({"parent":sha(source),"candidate":sha(b),"changed":edits,"size":vsize},indent=2),"utf8")
print(sha(b))
