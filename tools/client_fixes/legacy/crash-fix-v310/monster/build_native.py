from pathlib import Path
import hashlib, json, struct, subprocess
import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

w = Path(__file__).resolve().parent
root = w.parents[2]
source = next((root / '更新文件').glob('V3.6-*/Bin/Sephiroth.dll'))
raw = source.read_bytes()
digest = lambda b: hashlib.sha256(b).hexdigest()
assert digest(raw) == '85bb3c78b8391e741bbaf46ef3a0a20dd9d8bc8320e59b80f7e537bc01a4409a'
subprocess.run(['cmd', '/d', '/c', 'native_build.cmd'], cwd=w, check=True)
obj = (w / 'guard.obj').read_bytes()
machine, count, _, symbols, symbol_count, opts, _ = struct.unpack_from('<HHIIIHH', obj)
assert machine == 0x14c and opts == 0
rows = [struct.unpack_from('<8sIIIIIIHHI', obj,20+i*40) for i in range(count)]
symbols_named = [struct.unpack_from('<8sIhHBB',obj,symbols+18*i) for i in range(symbol_count)]
# COFF long symbol names are table indices; require the exact entry for validate.
string_base = symbols + 18*symbol_count
for name, val, section, kind, cls, aux in symbols_named:
    if name[:4] == bytes(4):
        pos=string_base+int.from_bytes(name[4:],'little')
        name=obj[pos:obj.find(b'\0',pos)] if pos < len(obj) else b''
    if name.rstrip(b'\0') == b'_validate': break
else: raise AssertionError('missing validate symbol')
code_section = rows[section-1]
assert val == 0 and code_section[7] == 0 and code_section[0].startswith(b'.text')
compiled = obj[code_section[4]:code_section[4]+code_section[3]]

p=pefile.PE(data=raw); o=p.OPTIONAL_HEADER; base=o.ImageBase
align=lambda value,alignment: (value+alignment-1)//alignment*alignment
start=o.SizeOfImage
entry=align(start+len(compiled),16)
rw=start+o.SectionAlignment
imports=bytearray()
def put(data,alignment=1):
    imports.extend(bytes(-len(imports)%alignment)); at=rw+len(imports);imports.extend(data);return at
symbols=['?PrivateStaticClass@ULevel@@0VUClass@@A','?PrivateStaticClass@ALevelInfo@@0VUClass@@A']
engine_exports={e.name.decode() for e in pefile.PE(str(next((root/'更新文件').glob('V3.6-*/Bin/Engine.dll')))).DIRECTORY_ENTRY_EXPORT.symbols if e.name}
assert set(symbols)<=engine_exports
named=[put(bytes(2)+n.encode()+bytes(1),2) for n in symbols]
owner=put(b'Engine.dll\0');lookup=put(struct.pack('<III',*named,0),4);extra_iat=put(struct.pack('<III',*named,0),4)
descriptor=o.DATA_DIRECTORY[1]; prev=p.get_data(descriptor.VirtualAddress,descriptor.Size)
original_desc=[prev[i:i+20] for i in range(0,len(prev),20)]
original_desc=original_desc[:next(i for i,x in enumerate(original_desc) if not any(x))]
new_desc=b''.join(original_desc)+struct.pack('<IIIII',lookup,0,0,owner,extra_iat)+bytes(20)
imports_rva=put(new_desc,4);hints=align(rw+len(imports),64);cache_offset=hints-rw
iat={x.name:x.address-base for lib in p.DIRECTORY_ENTRY_IMPORT for x in lib.imports}
objs=iat[b'?GObjObjects@UObject@@0V?$TArray@PAVUObject@@@@A']
pawn=iat[b'?PrivateStaticClass@APawn@@0VUClass@@A']
tick=iat[b'?Tick@AController@@UAEHMW4ELevelTick@@@Z']
game=iat[b'?PrivateStaticClass@AGameInfo@@0VUClass@@A']
vtable=next(x.address for x in p.DIRECTORY_ENTRY_EXPORT.symbols if x.name==b'??_7AServerController@@6B@')
slot=vtable+0x98; orig=p.get_dword_at_rva(slot)
assert p.get_data(orig-base,6)==b'\xff\x25'+struct.pack('<I',base+tick)
assert any(e.rva==slot and e.type==3 for b in p.DIRECTORY_ENTRY_BASERELOC for e in b.entries)
# Tail-call the exact original controller tick for normal and unpossessed
# instances. A temporarily unregistered pawn is allowed to resume next frame.
wrapper=f'''
 push ebx;push esi;mov esi,ecx
 call pic;pic:pop ebx;sub ebx,{entry+9}
 push dword ptr [ebx+{game}];push dword ptr [ebx+{extra_iat+4}];push dword ptr [ebx+{extra_iat}]
 lea eax,[ebx+{hints}];push eax
 push dword ptr [ebx+{pawn}];push dword ptr [ebx+{objs}];push esi
 call {start};add esp,28;mov ecx,esi;pop esi
 test eax,eax;jz defer;mov eax,[ebx+{tick}];pop ebx;jmp eax
 defer:pop ebx;mov eax,1;ret 8'''
asm=Ks(KS_ARCH_X86,KS_MODE_32)
stub=asm.asm(wrapper,entry,as_bytes=True)[0]
assert stub[:10]==bytes.fromhex('53568bf1e8000000005b') or stub[:10]==bytes.fromhex('535689cee8000000005b')
code=compiled+b'\xcc'*(entry-start-len(compiled))+stub
assert len(code)<o.SectionAlignment
buf=bytearray(raw);headers=p.sections[-1].get_file_offset()+40
assert headers+80<=o.SizeOfHeaders and not any(buf[headers:headers+80])
assert p.get_overlay_data_start_offset() is None and not o.DATA_DIRECTORY[4].Size
offset=align(len(buf),o.FileAlignment); size=align(len(code),o.FileAlignment)
buf+=bytes(offset-len(buf))+code+bytes(size-len(code))
memory_size=(4096+64+4096)*8
def sect(at,name,vsize,rva,rsize,offset,flags):
    struct.pack_into('<8sIIIIIIHHI',buf,at,name,vsize,rva,rsize,offset,0,0,0,0,flags)
sect(headers,b'.pawnchk',len(code),start,size,offset,0x60000020)
data_size=align(len(imports),o.FileAlignment);data_off=len(buf)
buf+=imports+bytes(data_size-len(imports))
sect(headers+40,b'.pawnidx',cache_offset+memory_size,rw,data_size,data_off,0xc0000040)
changes=[(headers,80)]
def setfield(at,fmt,value):
    struct.pack_into(fmt,buf,at,value);changes.append((at,struct.calcsize(fmt)))
setfield(p.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),'<H',p.FILE_HEADER.NumberOfSections+2)
setfield(descriptor.get_field_absolute_offset('VirtualAddress'),'<I',imports_rva)
setfield(descriptor.get_field_absolute_offset('Size'),'<I',len(new_desc))
for name,value in {'SizeOfImage':align(hints+memory_size,o.SectionAlignment),'SizeOfCode':o.SizeOfCode+size,'SizeOfInitializedData':o.SizeOfInitializedData+data_size,
                   'SizeOfUninitializedData':o.SizeOfUninitializedData+memory_size,'CheckSum':0}.items():
    setfield(o.get_field_absolute_offset(name),'<I',value)
setfield(p.get_offset_from_rva(slot),'<I',base+entry)
struct.pack_into('<I',buf,o.get_field_absolute_offset('CheckSum'),pefile.PE(data=buf).generate_checksum())
out=pefile.PE(data=buf);assert out.verify_checksum()
restored=bytearray(buf[:len(raw)])
for at,n in changes: restored[at:at+n]=raw[at:at+n]
assert restored==raw
candidate=w/'candidate/Sephiroth.dll';candidate.parent.mkdir(exist_ok=True);candidate.write_bytes(buf)
report=dict(base=digest(raw),output=digest(buf),vtable_slot=hex(slot),validate_rva=hex(start),
            tick_guard_rva=hex(entry),cache_bytes=memory_size,old_file_changes_verified=True)
(w/'native-build.json').write_text(json.dumps(report,indent=2),'utf8')
print(report)
