from pathlib import Path
import hashlib,struct,sys,json
import pefile
W=Path(__file__).resolve().parent; ROOT=W.parents[2]
BIN=W/'Bin';BIN.mkdir(exist_ok=True)
base=ROOT/'更新文件/V3.4-地图区域加载与释放修复测试版/Bin'
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'common'))
from ClientIssueNative.render import PatchImage
raw=(base/'Sephiroth.dll').read_bytes(); im=PatchImage('Sephiroth.dll',raw,'98b10f599ec2279b61056623745071768bdaaee5208e718e7ae314b8b075025a')
obj=(W/'reconcile.obj').read_bytes()
sections=[struct.unpack_from('<8sIIIIIIHHI',obj,20+40*i) for i in range(struct.unpack_from('<H',obj,2)[0])]
table,count=struct.unpack_from('<II',obj,8);strings=table+count*18
for j in range(count):
 n,v,sect,t,sc,aux=struct.unpack_from('<8sIhHBB',obj,table+j*18)
 if n[:4]==bytes(4):
  at=strings+struct.unpack_from('<I',n,4)[0]; n=obj[at:obj.index(0,at)]
 if n==b'_Reconcile':break
else: raise ValueError('missing helper')
sec=sections[sect-1];assert sec[0].startswith(b'.text') and sec[7]==0
helper=im.rva+v;im.code+=obj[sec[4]:sec[4]+sec[3]]
# Return this module base under the loader's actual relocation.
def image(pc):return f'call anchor;anchor:pop eax;sub eax,{pc+5}'
find=im.emit('match_resolved_enchant',lambda pc:f'''
 {image(pc)};test ebp,ebp;jz finish
 mov ecx,[esp+0x14];push eax;push 0;push ebp;push ebx;push ecx
 call {helper};add esp,20;test eax,eax;jnz finish
 jmp 0x502cd
 finish:jmp 0x5037a
''')
im.hook(0x502c5,'85ed0f84ad000000',find)
done=im.emit('commit_replacement',lambda pc:f'''
 {image(pc)};mov ecx,[edi];mov [ecx+ebp*4],esi
 mov ecx,[esp+0x14];push eax;push 1;push esi;push ebx;push ecx
 call {helper};add esp,20;jmp 0x5037a
''')
im.hook(0x50375,'8b078934a8',done)
remove=im.emit('remove_every_matching_instance',lambda pc:f'''
 {image(pc)};push eax;push 2;push 0;push ebx;push esi;call {helper};add esp,20
 jmp 0x50446
''')
im.hook(0x50639,'33ff3bbe7c090000',remove)
# Both old callers are read-only and use exactly the class defaults of UEnchantInfo.
# Use its engine-initialized defaults buffer. Do not keep a borrowed UObject globally.
defaults=im.emit('read_class_defaults',lambda pc:f'''
 {image(pc)};mov ecx,[esp+4];call dword ptr [eax+0x11a324];ret
''')
for site,before in [(0x59eb7,'e854d4fdff'),(0x5a140,'e8cbd1fdff')]: im.hook(site,before,defaults,call=True)
code,report=im.finish();f=bytearray(code);pe=pefile.PE(data=f);section=pe.sections[-1]
f[section.get_file_offset():section.get_file_offset()+8]=b'.fxstate'
off=pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum')
struct.pack_into('<I',f,off,pefile.PE(data=f).generate_checksum())
(BIN/'Sephiroth.dll').write_bytes(f);assert pefile.PE(data=f).verify_checksum()
report['after']=hashlib.sha256(f).hexdigest();(W/'dll.json').write_text(json.dumps(report,indent=2))
