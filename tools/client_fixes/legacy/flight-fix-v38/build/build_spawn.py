"""Build only the validated SpawnFireEffect target guard; never touch the client."""
from pathlib import Path
import sys, struct, json, hashlib
import numpy as np

W=Path(__file__).resolve().parent
ROOT=W.parents[2]
sys.path[:0]=[str(ROOT/'.bug-work/repair-20261201/game/tools/UE2')]
from package_tools import parsed, unwrap, wrap, export, header, compact, sha
from package_emit import emit_tables
import os
SDK_KEY = bytes(json.loads(Path(os.environ["KX_SDK_KEYS_JSON"]).read_bytes())["base_key"][:100])
import script_tools

reader_source=Path(script_tools.__file__).read_text('utf-8').replace(
    'elif op==0x0a:',
    "elif op==0x2f:self.expr();pos=self.o;target=struct.unpack('<H',self.take(2))[0];self.jumps.append((pos,target))\n\n  elif op in (0x30,0x31):pass\n\n  elif op==0x0a:")
scope={};exec(compile(reader_source,str(script_tools.__file__),'exec'),scope)
Reader=scope['Reader']

source=next((ROOT/'更新文件').glob('V3.6-*/Bin/Sephiroth.spg'))
raw=source.read_bytes();p=parsed(unwrap(raw)[1])
assert sha(raw)=='8bad3d0509054a8305d88066240b70bd6ca0d7f087a5a2dae1e6d98ab2d37180'
old=parsed(p.d)
donor=parsed((W/'sdk/Bin/FlightGuardDonor.u').read_bytes())
FN='ClientController.SpawnFireEffect'
DFN='FlightGuardDonor.SpawnFireEffect'

def data(q,e):return q.d[e['offset']:e['offset']+e['size']]
def script(q,n):
    e=export(q,n);h=header(q,e);b=data(q,e)[h['code_offset']:-7]
    rd=Reader(b).all();assert rd.mem==h['script_size']
    return e,h,b,rd

refs={p.resolve(e['index']).casefold():e['index'] for e in p.exports}
refs.update({p.resolve(-i-1).casefold():-i-1 for i in range(len(p.imports))})
name='CandidateLevel'
if name not in [n for n,f in p.names]:p.names.append((name,0x70010))
new_index=len(p.exports)+1
template=export(p,FN+'.Shot')
new=dict(template,name=name,outer=refs[FN.casefold()],index=new_index)
p.exports.append(new)
refs[(FN+'.'+name).casefold()]=new_index

def mapped(v):
    if v==0:return 0
    n=donor.resolve(v).replace(DFN,FN)
    if n.startswith('Sephiroth.'):n=n[len('Sephiroth.'):]
    assert n.casefold() in refs,n
    return refs[n.casefold()]

# Preserve all original UProperty sizes and append a single pointer local.
prop=data(donor,export(donor,DFN+'.CandidateLevel'))
donor.o=export(donor,DFN+'.CandidateLevel')['offset']
first=[donor.compact() for _ in range(3)]
assert first==[0,0,0]
rem=data(donor,export(donor,DFN+'.CandidateLevel'))[3:]
assert rem[:9]==bytes.fromhex('010000000000000000')
last=rem[9:];donor.o=export(donor,DFN+'.CandidateLevel')['offset']+12
type_ref=donor.compact();assert donor.resolve(type_ref)=='Engine.LevelInfo'
newprop=b'\0\0\0'+rem[:9]+compact(mapped(type_ref))
tail=export(p,FN+'.Rot');taildata=data(p,tail)
assert taildata==bytes.fromhex('000000010000000000000000')
patches=[(new,newprop),(tail,taildata[:2]+compact(new_index)+taildata[3:])]

de,dh,db,dr=script(donor,DFN)
return_node=next(n for n in dr.nodes if n['op']==4)
prefix_end=return_node['start'];prefix_mem=return_node['mem']
assert (prefix_end,prefix_mem)==(310,460)
prefix=db[:prefix_end]
edits=[]
for n in dr.nodes:
    if n['start']>=prefix_end or 'ref' not in n:continue
    assert n['op'] not in (0x21,0x1b,0x38,0x43),n
    at=n['start']+1
    edits.append((at,at+len(compact(n['ref'])),compact(mapped(n['ref']))))
for a,b,x in sorted(edits,reverse=True):prefix=prefix[:a]+x+prefix[b:]

e,h,b,r=script(p,FN)
assert b[65]==7 and next(n for n in r.nodes if n['start']==65)['mem']==86
delta=prefix_mem-86
tailcode=bytearray(b[65:])
for pos,target in r.jumps:
    if pos<65:continue
    assert target>=86
    struct.pack_into('<H',tailcode,pos-65,target+delta)
newcode=prefix+bytes(tailcode)
newrd=Reader(newcode).all();assert newrd.mem==h['script_size']+delta
assert all(t<=newrd.mem for pos,t in newrd.jumps)
serial=bytearray(data(p,e)[:h['code_offset']]+newcode+data(p,e)[-7:])
struct.pack_into('<I',serial,h['size_offset'],h['script_size']+delta)
patches.append((e,bytes(serial)))

# Edit only the matching source block; preserve original bytes/newline style.
text=export(p,'ClientController.ScriptText');textdata=data(p,text)
assert textdata[:9]==bytes(9)
p.o=text['offset']+9;count=p.compact();before=p.d[p.o:p.o+count-1].decode('utf-8')
start=before.index('function Actor SpawnFireEffect(')
end=before.index('\n}',start)+2
fn=before[start:end]
decl='local float rot;';assert fn.count(decl)==1
newline='\r\r\n' if '\r\r\n' in fn else '\r\n'
fn=fn.replace(decl,decl+newline+'\tlocal LevelInfo CandidateLevel;',1)
a=fn.index('\tif (TargetActor != None)')
z=fn.index('\tif ( TargetActor == None || TargetActor.bDeleteMe )')
donor_text=(W/'sdk/FlightGuardDonor/Classes/FlightGuardDonor.uc').read_text('utf-8')
donor_a=donor_text.index('    if (TargetActor != None)')
donor_z=donor_text.index('    return None;',donor_a)
new_guard=donor_text[donor_a:donor_z].rstrip().replace('\n',newline)
fn=fn[:a]+new_guard+newline+newline+fn[z:]
after=before[:start]+fn+before[end:]
encoded=after.encode('utf-8')
patches.append((text,textdata[:9]+compact(len(encoded)+1)+encoded+b'\0'))

packed=emit_tables(p,raw,patches)
plain=bytearray(unwrap(packed)[1])
assert struct.unpack_from('<I',plain,52)[0]==1
struct.pack_into('<I',plain,56,len(p.exports))
packed=wrap(bytes(plain));check=parsed(bytes(plain))
allowed={e['index'] for e,x in patches};assert len(allowed)==4
changed=[]
for aa,bb in zip(old.exports,check.exports):
    for k in ('index','class_index','super_index','outer','name','flags'):assert aa[k]==bb[k],(k,aa,bb)
    if data(old,aa)!=data(check,bb):changed.append(old.resolve(aa['index']))
    else:assert aa['index'] not in allowed
assert set(changed)=={FN,'ClientController.ScriptText',FN+'.Rot'}
assert check.imports==old.imports
assert check.names[:len(old.names)]==old.names
assert len(check.exports)==len(old.exports)+1
assert check.resolve(new_index)==FN+'.CandidateLevel'
for n in [FN]:script(check,n)
assert bytes(plain)[36:52]==old.d[36:52]

# Header, formal parameters and existing locals are identical save Rot.Next.
assert data(check,export(check,FN))[:h['size_offset']]==data(old,export(old,FN))[:h['size_offset']]
assert data(check,export(check,FN))[-7:]==data(old,export(old,FN))[-7:]
for aa in old.exports:
    n=old.resolve(aa['index'])
    if n.startswith(FN+'.') and n!=FN+'.Rot':assert data(old,aa)==data(check,check.exports[aa['index']-1])

out=W.parent/'candidate-spawn';out.mkdir(exist_ok=True)
(out/'Sephiroth.spg').write_bytes(packed)
a=np.frombuffer(bytes(plain),dtype=np.uint8)
sdk=((a^np.resize(np.frombuffer(SDK_KEY,dtype=np.uint8),len(a)))+np.resize(np.arange(79,dtype=np.uint8),len(a))).tobytes()
(out/'Sephiroth.u').write_bytes(sdk)
(W/'SpawnFireEffect.uc').write_text(fn,'utf-8')
(W/'Sephiroth.plain.u').write_bytes(bytes(plain))
report=dict(source=str(source),before_sha256=sha(raw),after_sha256=sha(packed),sdk_sha256=sha(sdk),
    changed_existing_exports=changed,appended_export=check.resolve(new_index),
    original_exports=len(old.exports),final_exports=len(check.exports),
    names_added=check.names[len(old.names):],imports_unchanged=True,
    original_script_memory=h['script_size'],new_script_memory=newrd.mem,
    old_prefix_memory=86,new_prefix_memory=prefix_mem,tail_relocation=delta,
    existing_parameters_and_locals_unchanged=True,class_instance_layout_unchanged=True)
(W/'build-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf-8')
print(json.dumps(report,indent=2,ensure_ascii=False))
