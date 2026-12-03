"""Build the three V3.14 script packages from the shipped V3.13 exports."""
from donor import here,root,NEW,GUARD
import sys,struct,json,re,hashlib
sys.path.insert(0,str(root/'.bug-work/flight-fix-v38/cleanup'))
from package import parsed,export,header,unwrap,wrap,sdk,serial,script_tools,compact,sha
from donor import get
out=here/'final';out.mkdir(exist_ok=True)
donor=parsed((here/'sdk/Bin/V314Script.u').read_bytes())
pkgs={'Sephiroth':['ServerController','ClientController'],'SephirothUI':['SephirothPlayer','messenger','ReceiveNote','CPetMain'],'ActiveFx':['Active_BlastFist_Explosion']}
def roots(rd):
 end=0
 for n in rd.nodes:
  if n['start']>=end:
   yield n;end=n['end']
def mapdon(p,pkg,c,f,objects,names):
 _,_,b,rd=script_tools.code(donor,'Fix'+c+'.'+f);raw=bytearray(b)
 for node in reversed(rd.nodes):
  if 'ref' not in node:continue
  op=node['op'];idx=node['ref'];pos=node['start']+1
  if op in (0x1b,0x21,0x38):new=names[donor.names[idx][0].lower()]
  else:
   n=donor.resolve(idx)
   if n.lower().startswith('fix'+c.lower()+'.'):n=n[3:]
   n=n.removeprefix(pkg+'.')
   assert n.lower() in objects,(c,f,n,op)
   new=objects[n.lower()]
  old=compact(idx);assert raw[pos:pos+len(old)]==old
  raw[pos:pos+len(old)]=compact(new)
 assert script_tools.Reader(raw).all().mem==rd.mem
 return bytes(raw)
def patchsource(src,f,body):
 regex=rb'(?im)^([ \t]*(?:exec\s+|simulated\s+)?(?:event|function)\s+'+f.encode()+rb'\([^\r\n]*?\)[^\r\n]*\r?\n\{)\r?\n(.*?)^\}'
 m=re.search(regex,src,re.S);assert m,f
 # Keep the declaration as shipped, including any local author comment.
 end=src[m.end(1):m.start(2)];return src[:m.start(2)]+body.encode('ascii').replace(b'\n',end)+end+src[m.end(2):]
result={}
for pkg,classes in pkgs.items():
 data=get(pkg+'.spg').read_bytes();plain=unwrap(data)[1];p=parsed(plain);updates={};note={}
 names={n.lower():i for i,(n,_) in enumerate(p.names)}
 objects={p.resolve(i).lower():i for i in [*(e['index'] for e in p.exports),*(-i-1 for i in range(len(p.imports)))]}
 for c in classes:
  tx=export(p,c+'.ScriptText');p.o=tx['offset'];assert p.compact()==0;p.i32();p.i32();prefix=p.d[tx['offset']:p.o];length=p.compact();assert length>0
  source=p.take(length);assert source[-1:]==b'\0';source=source[:-1];eol=b'\r\n' if b'\r\n' in source else b'\n'
  funcs=list(NEW.get(c,{}))
  funcs+=dict(ServerController=['Damaged'],ClientController=['SetEnchantRotation'],CPetMain=['OnPostRender'],Active_BlastFist_Explosion=['PostBeginPlay']).get(c,[])
  for f in funcs:
   key=c+'.'+f;e,h,body,rd=script_tools.code(p,key);tmp=bytearray(body)
   if f in NEW.get(c,{}):
    tmp=mapdon(p,pkg,c,f,objects,names)
    source=patchsource(source,f,NEW[c][f])
   elif f=='Damaged':
    code=mapdon(p,pkg,c,'NetRecv_StartStun',objects,names);don=script_tools.Reader(code).all()
    guard_root,ret,first_anim,*_=roots(don);assert guard_root['op']==7 and ret['op']==4
    delta=first_anim['mem'];assert don.jumps[0][1]==delta
    for pos,j in rd.jumps:struct.pack_into('<H',tmp,pos,j+delta)
    tmp=code[:first_anim['start']]+tmp
    match=re.search(rb'(?m)^\s*local Sound HitSound;[^\r\n]*',source[source.index(b'event Damaged('):]);assert match
    pos=source.index(b'event Damaged(')+match.end();source=source[:pos]+eol+GUARD.encode().replace(b'\n',eol)+source[pos:]
   else:
    def opcode(mem,old,new,imm=False):
     node=next(n for n in rd.nodes if n['mem']==mem);i=node['start']+imm
     assert tmp[i]==old,(f,mem,tmp[i],old);tmp[i]=new
    if f=='SetEnchantRotation':
     opcode(131,123,124);old=b'EnchantType.EnchantDesc != Name';new=b'EnchantType.EnchantDesc ~= Name'
    elif f=='PostBeginPlay':
     for mem in (206,207,208):opcode(mem,132,130)
     old=b'i !=5 || i != 7 || i !=8 || i != 3';new=b'i != 5 && i != 7 && i != 8 && i != 3'
    else:
     for mem,old,new,imm in [(225,150,152,False),(271,150,152,False),(240,50,10,True),(286,10,50,True),(257,2,3,True),(303,3,2,True)]:opcode(mem,old,new,imm)
     pat=rb'if\(PetSI.FoodGuage < 50\).*?else\s*\r?\n\s*BindTextureResource\(Components\[2\],TextureResources\[1\]\);'
     m=re.search(pat,source,re.S);assert m
     old=m[0];new=old.replace(b'< 50',b'<= A').replace(b'< 10',b'<= 50').replace(b'<= A',b'<= 10').replace(b'TextureResources[2]',b'TextureResources[A]').replace(b'TextureResources[3]',b'TextureResources[2]').replace(b'TextureResources[A]',b'TextureResources[3]')
    assert source.count(old)==1;source=source.replace(old,new)
   tmp=bytes(tmp);newrd=script_tools.Reader(tmp).all();fun=bytearray(serial(p,e)[:h['code_offset']])+tmp+serial(p,e)[-7:];struct.pack_into('<i',fun,h['size_offset'],newrd.mem)
   updates[e['index']]=bytes(fun);note[key]=[sha(body),sha(tmp)]
  updates[tx['index']]=prefix+compact(len(source)+1)+source+b'\0'
 ar=bytearray(plain);rows=[dict(e) for e in p.exports]
 for i,blob in updates.items():rows[i-1].update(offset=len(ar),size=len(blob));ar.extend(blob)
 table=len(ar)
 for e in rows:
  ar+=compact(e['class_index'])+compact(e['super_index'])+struct.pack('<i',e['outer'])+compact(names[e['name'].lower()])+struct.pack('<I',e['flags'])+compact(e['size'])
  if e['size']:ar+=compact(e['offset'])
 struct.pack_into('<I',ar,24,table)
 after=parsed(bytes(ar));assert after.export_end==len(ar) and after.names==p.names and after.imports==p.imports and all(serial(after,b)==updates.get(a['index'],serial(p,a)) for a,b in zip(p.exports,after.exports))
 for k,h in note.items():assert sha(script_tools.code(after,k)[2])==h[1]
 binary=wrap(bytes(ar));assert unwrap(binary)[1]==ar
 (out/(pkg+'.spg')).write_bytes(binary);(out/(pkg+'.u')).write_bytes(sdk(bytes(ar)))
 result[pkg]={'before':sha(data),'after':sha(binary),'functions':note};print(pkg,*(note.keys()),flush=True)
(here/'build.json').write_text(json.dumps(result,indent=2),'utf8')
