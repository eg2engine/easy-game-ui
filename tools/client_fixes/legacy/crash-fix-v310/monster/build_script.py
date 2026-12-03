from pathlib import Path
import json, struct, sys
w=Path(__file__).resolve().parent; root=w.parents[2]
sys.path[:0]=[str(root/'.bug-work/flight-fix-v38/cleanup'),str(root/'.bug-work/repair-20261201/game/tools/PlayerLatency')]
import package as util
from bytecode import ScriptEdit,compact,instance,local,guarded,context,measure,sha,parsed,unwrap,wrap,emit_tables,code,export

def build(source, dest):
    raw=source.read_bytes();orig=parsed(unwrap(raw)[1]);p=parsed(orig.d)
    engine=parsed(unwrap(next((root/'更新文件').glob('V3.6-*/Bin/Engine.spg')).read_bytes())[1])
    api=ScriptEdit(p,'Sephiroth',{'Sephiroth':p,'Engine':engine})
    pawn=instance(api.ref('Engine.Controller.Pawn')); controller=instance(api.ref('Engine.Pawn.Controller'))
    SELF=b'\x17';NONE=b'\x2a';RET=b'\x04\x0b'
    def eq(a,b):return b'\x72'+a+b+b'\x16'
    def let(a,b):return b'\x0f'+a+b
    def bits(n):return struct.pack('<H',n)
    def text_edit(cls,before,after):
        e=export(p,cls+'.ScriptText')
        origdata=next((d for obj,d in api.changes if obj['index']==e['index']),None)
        if origdata:
            api.changes[:]=[(obj,d) for obj,d in api.changes if obj['index']!=e['index']]
            pp=parsed(p.d);pp.d=origdata;tmp=dict(e,offset=0,size=len(origdata));src=util.read_text(pp,tmp)
        else:src=util.read_text(p,e)
        old=before.encode();new=after.replace('\n','\r\n').encode()
        assert src.count(old)==1,(cls,before,src.count(old))
        src=src.replace(old,new)
        api.changes.append((e,bytes(9)+compact(len(src)+1)+src+b'\0'))

    name='ServerController.Tick'
    _,_,b,r=code(p,name);v=next(n for n in r.nodes if n['op']==0x1b and p.names[n['ref']][0]=='MonsterMove')
    api.change(name,[(v['start'],v['start'],guarded(eq(pawn,NONE),RET,v['mem']))])
    text_edit('ServerController','\tMonsterMove(DeltaTime);','\tif (Pawn == None) return;\n\tMonsterMove(DeltaTime);')

    name='Character.NetState_JustDead.BeginState'
    _,_,b,r=code(p,name);v=next(n for n in r.nodes if n['op']==0x1b and p.names[n['ref']][0]=='UnPossessed')
    # Limit this correction to ServerController. Other controller types keep
    # their existing death-state and possession lifecycle.
    sc=api.ref('ServerController');as_server=b'\x2e'+compact(sc)+controller
    ref=context(controller,pawn,4)
    condition=b'\x77'+as_server+NONE+b'\x16'
    from bytecode import nested
    block=nested([condition,eq(ref,SELF)],let(ref,NONE),v['mem'])
    api.change(name,[(v['start'],v['start'],block)])
    text_edit('Character','\t\t\tUnPossessed();','\t\t\tif (ServerController(Controller) != None && Controller.Pawn == Self)\n\t\t\t\tController.Pawn = None;\n\t\t\tUnPossessed();')

    name='Character.Destroyed'
    local_name='BoundServerController';api.name(local_name)
    prev=export(p,name+'.P');sd=util.serial(p,prev)
    assert sd[:12]==bytes.fromhex('000000010000000000000000')
    new=dict(prev,index=len(p.exports)+1,name=local_name)
    p.exports.append(new)
    api.changes.extend([(prev,sd[:2]+compact(new['index'])+sd[3:]),
                         (new,sd[:12]+compact(api.ref('Engine.Controller')))])
    bound=local(new['index']);backref=context(bound,pawn,4)
    creature=b'\x61\x2f\x21'+compact(api.name('Creature'))+b'\x16'
    iter_expr=b'\xc5\x20'+compact(sc)+bound+b'\x16'
    # Only an unbound live creature or an owner outside this level needs the
    # all-object fallback. A completed death transition already unbound both.
    data=bytearray();labels={};patches=[]
    def emit(x):data.extend(x)
    def mark(label):labels[label]=measure(bytes(data))
    def jumpif(condition,label):
        patches.append((len(data)+1,label));emit(b'\x07\0\0'+condition)
    def jump(label):
        patches.append((len(data)+1,label));emit(b'\x06\0\0')
    def neq(a,b):return b'\x77'+a+b+b'\x16'
    jumpif(creature,'done')
    jumpif(eq(controller,NONE),'chain')
    jumpif(b'\x2d'+instance(api.ref('Character.bIsDead')),'chain')
    jump('done')
    mark('chain')
    level=instance(api.ref('Engine.Actor.Level'))
    jumpif(neq(level,NONE),'fallback')
    emit(let(bound,context(level,instance(api.ref('Engine.LevelInfo.ControllerList')),4)))
    mark('test');jumpif(neq(bound,NONE),'fallback')
    jumpif(neq(b'\x2e'+compact(sc)+bound,NONE),'advance')
    jumpif(eq(backref,SELF),'check_forward');emit(let(backref,NONE))
    mark('check_forward');jumpif(eq(controller,bound),'advance');emit(let(controller,NONE));jump('done')
    mark('advance');emit(let(bound,context(bound,instance(api.ref('Engine.Controller.nextController')),4)));jump('test')
    mark('fallback');it_start=measure(bytes(data))
    body_start=it_start+1+measure(iter_expr)+2
    b1=guarded(eq(backref,SELF),let(backref,NONE),body_start)
    b2=guarded(eq(controller,bound),let(controller,NONE),body_start+measure(b1))
    close=body_start+measure(b1)+measure(b2)+1
    loop=b'\x2f'+iter_expr+bits(close)+b1+b2+b'\x31\x30'
    emit(loop);mark('done')
    for pos,label in patches:struct.pack_into('<H',data,pos,labels[label])
    prefix=bytes(data)
    assert measure(prefix)==close+1
    api.change(name,[(0,0,prefix)])
    text_edit('Character','\tlocal EffectProjectile P;\r\n\r\n\tSuper.Destroyed();',
      (w/'destroy-prefix.uc').read_text('utf8').rstrip())

    out=emit_tables(p,raw,api.changes);plain=bytearray(unwrap(out)[1])
    assert struct.unpack_from('<I',plain,52)[0]==1
    struct.pack_into('<II',plain,56,len(p.exports),len(p.names));out=wrap(bytes(plain));checked=parsed(bytes(plain))
    changed=[orig.resolve(e['index']) for e in orig.exports if util.serial(orig,e)!=util.serial(checked,checked.exports[e['index']-1])]
    assert set(changed)=={'Character.Destroyed.P','Character.Destroyed','Character.NetState_JustDead.BeginState','ServerController.Tick','ServerController.ScriptText','Character.ScriptText'},changed
    assert checked.d[36:52]==orig.d[36:52] and unwrap(out)[1]==plain
    for report in api.report:code(checked,report['function'])
    dest.mkdir(exist_ok=True,parents=True)
    (dest/'Sephiroth.spg').write_bytes(out);(dest/'Sephiroth.u').write_bytes(util.sdk(bytes(plain)))
    (dest/'monster-script.json').write_text(json.dumps(dict(base=sha(raw),output=sha(out),changed=changed,functions=api.report),indent=2),'utf8')
    print(sha(out),changed)

if __name__=='__main__':
    src=Path(sys.argv[1]) if len(sys.argv)>1 else next((root/'更新文件').glob('V3.8-*/Bin/Sephiroth.spg'))
    build(src,Path(sys.argv[2]) if len(sys.argv)>2 else w/'candidate')
