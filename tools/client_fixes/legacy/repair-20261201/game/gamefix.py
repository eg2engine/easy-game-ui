from localpkg import *
from bytecode import context, call, cast, final, literal, f32, guarded, nested, measure
from package_defaults import tags
from script_tools import Reader
import struct
OUT=W/'output/Bin'; report={}
OUT.mkdir(parents=True,exist_ok=True)
(W/'plain').mkdir(exist_ok=True)
def add(pack):
    return ScriptEdit(ALL[pack],pack,ALL)
def write(pack, edit):
    raw=(BASE/(pack+'.spg')).read_bytes()
    original=parsed(unwrap(raw)[1]); packed=emit_tables(edit.p,raw,edit.changes)
    (OUT/(pack+'.spg')).write_bytes(packed)
    plain=unwrap(packed)[1]; (W/'plain'/(pack+'.u')).write_bytes(plain)
    candidate=parsed(plain)
    for change in edit.report: code(candidate,change['function'])
    assert wrap(plain)==packed
    assert plain[:12]==original.d[:12] and plain[36:56]==original.d[36:56]
    report[pack]={'original':sha(raw),'candidate':sha(packed),'edits':edit.report,'exports':len(candidate.exports)}
NONE=b'\x2a';RET=b'\x04\x0b';DESTROY=bytes.fromhex('611716')
def exists(ref):
    return b'\x77'+ref+NONE+b'\x16'
def absent(ref):
    return b'\x72'+ref+NONE+b'\x16'
def assign(lhs,rhs):
    return b'\x0f'+lhs+rhs
def name_const(api,name):
    return b'\x21'+compact(api.name(name))

engine=add('Engine')
chat=instance(engine.ref('PlayerController.ChatManager'))
release=context(chat,DESTROY,size=4)+assign(chat,NONE)
engine.change('PlayerController.Destroyed',[(0,0,guarded(exists(chat),release,0))])
write('Engine',engine)

ring=add('EnchantFx')
owner=instance(ring.ref('Engine.Actor.Owner'))
life=instance(ring.ref('Engine.Actor.LifeSpan'))
# The two skills supply a one-second owner. Give only their attachment the
# same deadline, including frames in which the script Tick is not dispatched.
begin=b''
for fx in ('CancelationFx','BurnScald_Fire'):
    is_fx=context(owner,b'\x61\x2f'+name_const(ring,fx)+b'\x16',size=4)
    begin+=nested([exists(owner),is_fx],assign(life,context(owner,life,size=4)),measure(begin))
ring.change('RingAttach.PostBeginPlay',[(0,0,begin)])
ring.change('RingAttach.Tick',[(0,0,guarded(absent(owner),DESTROY+RET,0))])
write('EnchantFx',ring)

game=add('Sephiroth')
p=game.p
# Pet_Destroy's first three statements already release Pet, its effects and
# the adult pet/controller. Its last statement disposes the incoming PetSI
# and must only run on a final removal. Reuse the exact first three branches.
_,_,body,reader=code(p,'ClientController.Pet_Destroy')
split=next(n for n in reader.nodes if n['mem']==483 and n['op']==7)
pet_cleanup=body[:split['start']]
assert all(target<=split['mem'] for pos,target in reader.jumps if pos<split['start'])
assert all(n['op']!=0 and p.resolve(n['ref'])!='ClientController.PetSI' for n in reader.nodes if n['start']<split['start'] and n['op'] in (0,1))
game.change('ClientController.Pet_Create',[(0,0,pet_cleanup)])
stun='ClientController.SpawnStun'
_,_,body,reader=code(p,stun)
pawn=instance(game.ref('Engine.Controller.Pawn'))
character=cast(game.ref('Character'),pawn)
invoke=call(game.name('AddEnchant'),literal('Stun'))
assert body.endswith(RET+b'\x47') and not reader.jumps
game.change(stun,[(0,len(body)-3,guarded(exists(character),invoke,0))])
addfx='ClientController.AddEnchant'
_,_,body,reader=code(p,addfx)
after=next(n for n in reader.nodes if n['mem']==71 and n['op']==0x0f)
enchant=local(game.ref(addfx+'.EnchantType'))
game.change(addfx,[(after['start'],after['start'],guarded(absent(enchant),RET,after['mem']))])
shoot='ClientCommandProcessor.ShootProjectile'
_,_,body,reader=code(p,shoot)
meta,=[n for n in reader.nodes if n['op']==0x13 and p.resolve(n['ref'])=='Engine.Actor']
old=b'\x13'+compact(meta['ref']); piece=body[meta['start']:meta['end']];assert piece.startswith(old)
changes=[(meta['start'],meta['end'],b'\x13'+compact(game.ref('EffectProjectile'))+piece[len(old):])]
# An eligible class may still fail to spawn, e.g. at map teardown.
first_use=next(n for n in reader.nodes if n['mem']==128 and n['op']==7)
changes.append((first_use['start'],first_use['start'],guarded(absent(local(game.ref(shoot+'.EffectActor'))),RET,first_use['mem'])))
game.change(shoot,changes)
write('Sephiroth',game)

stone=add('GuardStoneFx')
for cls in ('FireGateStone','FogGateStone','OrdinaryGateStone','TidalWaveGateStone','MonarchSymbol','CastleLordBox'):
    assert stone.p.resolve(export(stone.p,cls)['super_index'])=='Sephiroth.GuardStone'
    stone.change(cls+'.Destroyed',[(0,0,final(stone.ref('Sephiroth.Character.Destroyed')))])
write('GuardStoneFx',stone)

level=add('SpecialFx')
item=export(level.p,'BASIC_Levelup')
serial=level.p.d[item['offset']:item['offset']+item['size']]
nil=compact(level.name('None')); assert serial.endswith(nil)
first_tag=compact(level.name('Emitters'))
offset=0; originals=[]
while (at:=serial.find(first_tag,offset))>=0:
    offset=at+1
    try:
        props,end=tags(level.p,item['offset']+at,item['offset']+item['size'])
        if end==item['offset']+item['size'] and len(props)>=4 and len(set(t['name'] for t in props))>1:
            originals.append(props)
    except (AssertionError,IndexError,ValueError,struct.error,UnicodeError):pass
print('tags', [[(t['name'],hex(t['info'])) for t in group] for group in originals[:1]],serial[-75:].hex())
assert originals and all(row['name'] not in ('AutoDestroy','LifeSpan') for row in max(originals,key=len))
updated=serial[:-len(nil)]+compact(level.name('AutoDestroy'))+b'\x83'+compact(level.name('LifeSpan'))+b'\x24'+struct.pack('<f',30.0)+nil
level.changes.append((item,updated))
write('SpecialFx',level)
(W/'scripts.json').write_text(json.dumps(report,indent=2))
