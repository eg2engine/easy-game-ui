from pathlib import Path
import json, struct, sys, textwrap
w=Path(__file__).resolve().parent;r=w.parents[2]
sys.path[:0]=[str(r/'.bug-work/flight-fix-v38/cleanup'),str(r/'.bug-work/repair-20261201/game/tools/PlayerLatency')]
import package as u
from bytecode import parsed,unwrap,wrap,code,export,compact,ScriptEdit,emit_tables,Reader,sha
source=next((r/'更新文件').glob('V3.11-*/Bin/Sephiroth.spg'))
raw=source.read_bytes()
assert sha(raw)=='ebc9fc7759d1abcbf62e20d00997db5459f0e120ca81fa638ef98b14486e18ba'
p=parsed(unwrap(raw)[1]);q=parsed((w/'sdk/Bin/CorpseDonor.u').read_bytes())
engine=parsed(unwrap(next((r/'更新文件').glob('V3.11-*/Bin/Engine.spg')).read_bytes())[1])
api=ScriptEdit(p,'Sephiroth',{'Sephiroth':p,'Engine':engine})
donor=(w/'CorpseDonor.uc').read_text('ascii')
def snippets(name):
    body=donor.split('function '+name+'()',1)[1].split('\n}',1)[0].strip().removeprefix('{').strip('\n')
    return tuple('\n'.join(lines).strip('\n') for lines in ([s for s in body.splitlines() if s.lstrip().startswith('local ')],[s for s in body.splitlines() if not s.lstrip().startswith('local ')]))
def ind(s,n):
    return textwrap.indent(textwrap.dedent(s),'\t'*n).replace('\n','\r\n').encode()
def replace1(old,new):
    global script
    assert script.count(old)==1,old
    script=script.replace(old,new)
scriptItem=export(p,'Character.ScriptText')
script=u.read_text(p,scriptItem)
def ref(idx):
    return api.ref(q.resolve(idx).removeprefix('Sephiroth.'))
def transplant(f,d,lo,hi):
    dest,h,old,ro=code(p,f); donor,hq,cb,rq=code(q,'CorpseDonor.'+d)
    locals={}
    oldChild=h['fields'][4]; nextChild=oldChild
    for item in q.exports:
        if item['outer']!=donor['index']:continue
        name=item['name'];api.name(name);q.o=item['offset']
        assert q.compact()==0 and q.compact()==0
        q.compact()
        meta=q.d[q.o:q.o+9];q.o+=9
        assert meta==bytes.fromhex('010000000000000000'),(name,meta)
        cls=ref(item['class_index']); typename=q.resolve(item['class_index'])
        tail=compact(ref(q.compact())) if typename=='Core.ObjectProperty' else b''
        assert q.o==item['offset']+item['size']
        idx=len(p.exports)+1
        new=dict(item,outer=dest['index'],class_index=cls,index=idx)
        p.exports.append(new);locals[item['index']]=idx
        api.changes.append((new,b'\0\0'+compact(nextChild)+meta+tail))
        nextChild=idx
    def codeLoc(reader,mem):return next(n['start'] for n in reader.nodes if n['mem']==mem)
    ds=codeLoc(ro,lo);de=codeLoc(ro,hi)
    # Donor functions end in compiler-generated Return Nothing and EndOfScript.
    assert cb[-3:]==bytes.fromhex('040b47')
    body=bytearray(cb[:-3])
    imem=rq.mem-3
    for pos,target in rq.jumps: struct.pack_into('<H',body,pos,target+lo)
    for n in reversed(rq.nodes):
        if 'ref' not in n:continue
        i=n['ref'];op=n['op']
        di=locals[i] if op==0 else api.name(q.names[i][0]) if op in (0x21,0x1b,0x38) else ref(i)
        pos=n['start']+1
        assert body[pos:pos+len(compact(i))]==compact(i)
        body[pos:pos+len(compact(i))]=compact(di)
    kept=bytearray(old);delta=imem-(hi-lo)
    for pos,target in ro.jumps:
        if ds<=pos<de: continue
        assert not lo<target<hi,(f,target)
        if target>=hi:struct.pack_into('<H',kept,pos,target+delta)
    result=bytes(kept[:ds]+body+kept[de:])
    checked=Reader(result).all()
    assert checked.mem==ro.mem+delta
    orig=u.serial(p,dest);header=bytearray(orig[:h['code_offset']])
    struct.pack_into('<i',header,h['size_offset'],checked.mem)
    cstart=sum(len(compact(n)) for n in h['fields'][:4])
    assert header[cstart:cstart+len(compact(oldChild))]==compact(oldChild)
    header[cstart:cstart+len(compact(oldChild))]=compact(nextChild)
    api.changes.append((dest,bytes(header)+result+orig[-7:]))
    return (f,ro.mem,checked.mem,len(locals))
reports=[]
state='Character.NetState_JustDead.'
reports.append(transplant(state+'BeginState','RegisterCorpse',63,121))
reports.append(transplant(state+'Timer','RetireCorpse',11,11))
reports.append(transplant('Character.Destroyed','RetireCorpse',0,0))
loc,body=snippets('RegisterCorpse')
replace1(b"\t\tif (IsA('Creature') && Controller != None && !Controller.bDeleteMe) ",ind(loc,2)+b"\r\n\t\tif (IsA('Creature') && Controller != None && !Controller.bDeleteMe) ")
old=b'\t\t\tif (ServerController(Controller) != None && Controller.Pawn == Self)\r\n\t\t\t\tController.Pawn = None;\r\n\t\t\tUnPossessed();'
replace1(old,ind(body,3))
loc,body=snippets('RetireCorpse')
old=b"\t\tif (IsA('Monster'))\r\n\t\t\tDestroy();"
replace1(old,ind(loc,2)+b"\r\n\t\tif (IsA('Monster'))\r\n\t\t{\r\n"+ind(body,3)+b'\r\n\t\t\tDestroy();\r\n\t\t}')
loc,body=snippets('RetireCorpse')
old=b'\tlocal Controller BoundServerController;'
replace1(old,old+b'\r\n'+ind(loc,1)+b'\r\n'+ind(body,1))
assert b'Pawn = None;' in script
api.changes.append((scriptItem,u.serial(p,scriptItem)[:9]+compact(len(script)+1)+script+b'\0'))
out=emit_tables(p,raw,api.changes)
plain=bytearray(unwrap(out)[1]);assert struct.unpack_from('<I',plain,52)[0]==1
struct.pack_into('<II',plain,56,len(p.exports),len(p.names))
out=wrap(bytes(plain));checked=parsed(bytes(plain));orig=parsed(unwrap(raw)[1])
changed=[orig.resolve(a['index']) for a,b in zip(orig.exports,checked.exports) if u.serial(orig,a)!=u.serial(checked,b)]
assert set(changed)=={'Character.ScriptText',*(v[0] for v in reports)},changed
assert checked.d[36:52]==orig.d[36:52] and unwrap(out)[1]==plain
for f,old,new,count in reports:
    _,h,b,rr=code(checked,f);assert rr.mem==new
    kids=[];k=h['fields'][4]
    while k:
        item=checked.exports[k-1];assert item['outer']==export(checked,f)['index']
        checked.o=item['offset'];assert checked.compact()==0 and checked.compact()==0
        kids.append(item['name']);k=checked.compact()
    assert len(kids)==count+(2 if f=='Character.Destroyed' else 0)
dest=w/'final';dest.mkdir(exist_ok=True)
sdk=u.sdk(bytes(plain));(dest/'Sephiroth.spg').write_bytes(out);(dest/'Sephiroth.u').write_bytes(sdk)
(w/'report.json').write_text(json.dumps(dict(base=sha(raw),package=sha(out),sdk=sha(sdk),changed=changed,functions=reports),indent=2),'utf8')
print(changed,sha(out),sha(sdk),reports)
