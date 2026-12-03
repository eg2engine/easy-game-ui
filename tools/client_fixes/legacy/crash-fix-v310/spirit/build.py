"""Rebuild the two V3.10 spirit changes over the caller's effective game package."""
import argparse, hashlib, json, re, struct, sys
from pathlib import Path

W=Path(__file__).resolve().parent
ROOT=W.parents[2]
sys.path.insert(0,str(ROOT/'.bug-work/repair-20261201/game/tools/UE2'))
sys.path.insert(0,str(ROOT/'.bug-work/flight-fix-v38/cleanup'))
from package import sdk, read_text, serial
from package_tools import parsed, unwrap, wrap, header, export, compact, sha
from package_emit import emit_tables
from script_tools import Reader, code

DONOR=parsed((W/'sdk/Bin/SpiritRepairDonor.u').read_bytes())
CLASSES=W/'sdk/SpiritRepairDonor/Classes'
HOOK='ReleaseSpiritReference'
classes={'SpiritMoveOut':'SephirothPlayer','SpiritReleasePlayer':'NephilimPlayer',
         'SpiritReleaseEffect':'SpiritType','SpiritReleaseReceiver':'ClientController'}
def uc(name):
    return (CLASSES/(name+'.uc')).read_text('utf-8-sig')

class Patch:
    def __init__(self, src, package):
        self.src,self.pkg=src,package
        self.raw=src.read_bytes()
        self.p=parsed(unwrap(self.raw)[1])
        self.orig=parsed(self.p.d)
        self.patches={}
        self.ids={self.p.resolve(i).casefold():i for i in list(range(1,len(self.p.exports)+1))+list(range(-1,-len(self.p.imports)-1,-1))}
        self.names={v[0].casefold():i for i,v in enumerate(self.p.names)}
    def name(self,n):
        if n.casefold() not in self.names:
            self.names[n.casefold()]=len(self.p.names);self.p.names.append((n,0x70010))
        return self.names[n.casefold()]
    def set(self,e,b):
        self.patches[e['index']]=(e,bytes(b))
    def add(self,dn):
        de=export(DONOR,dn);n=self.translate(dn);prefix,base=n.rsplit('.',1)
        self.name(base)
        idx=len(self.p.exports)+1
        e=dict(de,name=base,outer=self.ids[prefix.casefold()],index=idx,class_index=self.obj(de['class_index']),super_index=0,offset=0,size=0)
        assert n.casefold() not in self.ids
        self.p.exports.append(e);self.ids[n.casefold()]=idx
        return e
    def translate(self,n):
        first,*rest=n.split('.')
        if first in classes:n='.'.join([classes[first]]+rest)
        if n.startswith(self.pkg+'.'): n=n[len(self.pkg)+1:]
        return n
    def obj(self, idx):
        if idx==0:return 0
        n=self.translate(DONOR.resolve(idx))
        return self.ids[n.casefold()]
    def g(self,n):return self.p.exports[self.ids[n.casefold()]-1]
    def map_code(self, data, r):
        out=bytearray(data)
        for n in reversed(r.nodes):
            if 'ref' not in n:continue
            i=n['ref'];o=n['op']
            assert 'name_ref' not in n
            remap=self.name(DONOR.names[i][0]) if o in (0x21,0x1b,0x38) else self.obj(i)
            pos=n['start']+1
            assert data[pos:pos+len(compact(i))]==compact(i)
            out[pos:pos+len(compact(i))]=compact(remap)
        assert Reader(out).all().mem==r.mem
        return bytes(out)
    def prop(self,dn):
        de=export(DONOR,dn); e=self.g(self.translate(dn))
        DONOR.o=de['offset']
        flags=[DONOR.compact() for _ in range(3)]
        assert flags[0:2]==[0,0]
        at=DONOR.o
        DONOR.o+=9
        kind=DONOR.resolve(de['class_index'])
        extra=compact(self.obj(DONOR.compact())) if kind=='Core.ObjectProperty' else b''
        assert DONOR.o==de['offset']+de['size'],(dn,kind)
        self.set(e,b'\0\0'+compact(self.obj(flags[2]))+DONOR.d[at:at+9]+extra)
    def link(self,e,field,idx,is_cls=False):
        self.p.o=e['offset']
        for _ in range(field):self.p.compact()
        a=self.p.o-e['offset'];prior=self.p.compact();z=self.p.o-e['offset']
        data=serial(self.p,e)
        self.set(e,data[:a]+compact(idx)+data[z:])
        return prior
    def class_hook(self,cl,base):
        dn=cl+'.'+HOOK
        ne=self.add(dn)
        for c in ('ReleasedSpirit','ReturnValue'):self.add(dn+'.'+c)
        for c in ('ReleasedSpirit','ReturnValue'):self.prop(dn+'.'+c)
        real=classes[cl]
        prev=self.link(self.g(real),3,ne['index'],True)
        if base:
            parentname='Sephiroth.ClientController'
            imp={'outer':self.ids[parentname.casefold()],'class_name':'Function','class_package':'Core','name':HOOK}
            self.p.imports.append(imp);superidx=-len(self.p.imports)
            self.ids[(parentname+'.'+HOOK).casefold()]=superidx
        else:superidx=0
        ne['super_index']=superidx
        de,h,b,r=code(DONOR,dn);mapped=self.map_code(b,r)
        head=b'\0'+compact(superidx)+compact(prev)+b'\0'+compact(self.obj(h['fields'][4]))+compact(self.name(HOOK))
        self.set(ne,head+struct.pack('<4i',h['opaque'],h['line'],h['text_position'],r.mem)+mapped+serial(DONOR,de)[-7:])
        return uc(cl).split('\n',1)[1].rstrip()
    def text(self,cl,edit):
        e=self.g(cl+'.ScriptText')
        b=serial(self.p,e);old=read_text(self.p,e)
        new=edit(old)
        assert new!=old
        self.set(e,b[:9]+compact(len(new)+1)+new+b'\0')
    def addtext(self,cl,func):
        def f(src):
            i=src.lower().find(b'defaultproperties');i=len(src) if i<0 else i
            return src[:i]+b'\r\n'+func.encode('ascii').replace(b'\n',b'\r\n')+b'\r\n\r\n'+src[i:]
        self.text(cl,f)
    def action(self,dn):
        n=self.translate(dn)
        _,_,db,dr=code(DONOR,dn); mapped=self.map_code(db,dr)
        oe,oh,ob,ro=code(self.p,n);assert Reader(mapped).all().mem==dr.mem
        if self.pkg=='Sephiroth':
            start,end=0,0
            # Stop before the donor's Super.Destroyed(). Original cleanup handles the superclass.
            edge=next(x for x in dr.nodes if x['op']==0x1c)
        else:
            start,end=511,626
            edge=next(x for x in dr.nodes if x['op']==4)
        mr=Reader(mapped).all()
        sz=edge['mem']; prefix=bytearray(mapped[:next(x for x in mr.nodes if x['mem']==sz)['start']])
        assert all(t<=sz for pos,t in mr.jumps if pos<len(prefix))
        for pos,t in mr.jumps:
            if pos<len(prefix):struct.pack_into('<H',prefix,pos,t+start)
        bymem={x['mem']:x['start'] for x in ro.nodes}
        a,z=bymem[start],bymem[end]
        original=bytearray(ob)
        delta=sz-(end-start)
        for pos,t in ro.jumps:
            if a<=pos<z:continue
            assert not start<t<end
            if t>=end:struct.pack_into('<H',original,pos,t+delta)
        b=original[:a]+prefix+original[z:]
        assert Reader(b).all().mem==ro.mem+delta
        head=bytearray(serial(self.p,oe)[:oh['code_offset']]);struct.pack_into('<I',head,oh['size_offset'],ro.mem+delta)
        if n=='SpiritType.Destroyed':
            off=0
            for v in oh['fields'][:4]:off+=len(compact(v))
            assert oh['fields'][4]==0
            head[off:off+1]=compact(self.ids[(n+'.Holder').casefold()])
        self.set(oe,head+b+serial(self.p,oe)[-7:])
    def emit(self,output):
        d=[(e,b) for e,b in self.patches.values()]
        result=emit_tables(self.p,self.raw,d);plain=bytearray(unwrap(result)[1])
        assert struct.unpack_from('<I',plain,52)==(1,)
        struct.pack_into('<II',plain,56,len(self.p.exports),len(self.p.names))
        p2=parsed(bytes(plain));result=wrap(bytes(plain));assert unwrap(result)[1]==plain
        assert p2.d[36:52]==self.orig.d[36:52]
        assert self.orig.names==p2.names[:len(self.orig.names)] and self.orig.imports==p2.imports[:len(self.orig.imports)]
        touched=[]
        for old,new in zip(self.orig.exports,p2.exports):
            for k in ('name','index','outer','class_index','super_index','flags'):assert old[k]==new[k]
            if serial(self.orig,old)!=serial(p2,new):touched.append(self.orig.resolve(old['index']))
        assert all(e['index'] in self.patches for e in p2.exports if e['index']>len(self.orig.exports))
        for e in p2.exports:
            if e['index'] in self.patches and p2.resolve(e['class_index'])=='Core.Function':code(p2,p2.resolve(e['index']))
        output.mkdir(parents=True,exist_ok=True)
        (output/(self.pkg+'.spg')).write_bytes(result);(output/(self.pkg+'.u')).write_bytes(sdk(bytes(plain)))
        return dict(input=sha(self.raw),output=sha(result),changed=touched,added=[p2.resolve(e['index']) for e in p2.exports[len(self.orig.exports):]],imports_added=len(p2.imports)-len(self.orig.imports))
def build(game,ui,out):
    g=Patch(game,'Sephiroth')
    hook=g.class_hook('SpiritReleaseReceiver',False)
    g.addtext('ClientController',hook)
    loc='SpiritReleaseEffect.Destroyed.Holder';g.add(loc);g.prop(loc)
    g.action('SpiritReleaseEffect.Destroyed')
    body=uc('SpiritReleaseEffect').split('event Destroyed()\n{\n',1)[1].split('    Super.Destroyed();',1)[0].replace('SpiritReleaseReceiver','ClientController')
    def gtext(b):
        return re.sub(rb'(event Destroyed\(\)\s*\{\s*)',lambda m:m.group(1)+body.encode('ascii').replace(b'\n',b'\r\n')+b'\r\n\t',b,count=1)
    g.text('SpiritType',gtext)
    u=Patch(ui,'SephirothUI')
    hook=u.class_hook('SpiritReleasePlayer',True)
    u.addtext('NephilimPlayer',hook)
    dn='SpiritMoveOut.NetRecv_ActorOut'
    for v in ('LiveSpirit','SpiritLevel','bFoundSpirit'):u.add(dn+'.'+v)
    for v in ('LiveSpirit','SpiritLevel','bFoundSpirit'):u.prop(dn+'.'+v)
    fn='SephirothPlayer.NetRecv_ActorOut'
    assert u.link(u.g(fn+'.PawnActor'),2,u.ids[(fn+'.LiveSpirit').casefold()])==0
    u.action(dn)
    body=uc('SpiritMoveOut').split('    if (CC.SpiritType != None)',1)[1].rsplit('\n}',1)[0]
    def utext(b):
        a=b.index(b'event NetRecv_ActorOut(');before=b[:a];b=b[a:]
        m=re.search(rb'local Pawn PawnActor;',b);assert m
        b=b[:m.end()]+b'\r\n\tlocal SpiritType LiveSpirit;\r\n\tlocal LevelInfo SpiritLevel;\r\n\tlocal bool bFoundSpirit;'+b[m.end():]
        a=b.index(b'if ( CC.SpiritType != None');z=b.index(b'}',b.index(b'CC.SpiritType.AnimHost = None;',a))+1
        return before+b[:a]+b'if (CC.SpiritType != None)'+body.encode('ascii').replace(b'\n',b'\r\n')+b[z:]
    u.text('SephirothPlayer',utext)
    report={x.pkg:x.emit(out) for x in (g,u)}
    (out/'verification.json').write_text(json.dumps(report,indent=2),'utf-8')
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--game',type=Path,default=next((ROOT/'更新文件').glob('V3.8-*/Bin/Sephiroth.spg')))
    a.add_argument('--ui',type=Path,default=next((ROOT/'更新文件').glob('V3.6-*/Bin/SephirothUI.spg')))
    a.add_argument('--out',type=Path,default=W/'candidate');args=a.parse_args()
    build(args.game,args.ui,args.out)
