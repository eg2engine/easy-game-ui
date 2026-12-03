from pathlib import Path
import sys,struct,hashlib,json
W=Path(__file__).resolve().parent;root=W.parents[2]
sys.path.insert(0,str(root/'.bug-work/repair-20261201/game'))
from localpkg import ALL,parsed,unwrap,wrap,sha,compact,code,emit_tables
from bytecode import ScriptEdit,local,instance,context,cast,guarded,nested,measure,call
r34=root/'更新文件/V3.4-地图区域加载与释放修复测试版/Bin';raw=(r34/'Sephiroth.spg').read_bytes()
assert sha(raw)=='dc893eaef7d2f0f3ee4cabe5252bc2815c642e3ad369ec5689e38f2ddd031e98'
p=parsed(unwrap(raw)[1]);ALL['Sephiroth']=p
api=ScriptEdit(p,'Sephiroth',ALL)
fn='ClientController.AddEnchant';rem='ClientController.RemoveEnchant'
def export_of(name):return p.exports[api.ref(name)-1]
def serial(e):return p.d[e['offset']:e['offset']+e['size']]
template=export_of(rem+'.i')
new=dict(template,name='i',outer=api.ref(fn),index=len(p.exports)+1)
tail=export_of(fn+'.EnchantType')
prop=serial(tail);assert prop.startswith(b'\x00\x00\x00\x01\x00\x00\x00')
proto=serial(template);prefix=b'\x00\x00'+compact(api.ref(rem+'.EnchantType'))
assert proto.startswith(prefix)
count=dict(template,name='Count',outer=api.ref(fn),index=len(p.exports)+2)
p.exports.extend([new,count])
api.changes.extend([(new,b'\0\0'+compact(count['index'])+proto[len(prefix):]),
                    (count,b'\0\0\0'+proto[len(prefix):]),(tail,prop[:2]+compact(new['index'])+prop[3:])])
score=local(count['index'])
# All public input parameters and their order stay intact; i is a trailing IntProperty local.
i=local(new['index']); a=local(api.ref(fn+'.EnchantType')); key=local(api.ref(fn+'.Name'));cls=local(api.ref(fn+'.EnchantClass'))
pawn=instance(api.ref('Engine.Controller.Pawn')); char=cast(api.ref('Character'),pawn)
array=context(char,instance(api.ref('Character.EnchantTypes')))
def prop_of(o,name,size=0):return context(o,instance(api.ref(name)),size)
def op(code,*args):return bytes([code])+b''.join(args)+b'\x16'
none=b'\x2a';ret=b'\x04\x0b';inc=op(0xa5,i)
def go(dest):return b'\x06'+struct.pack('<H',dest)
def iff(cond,dest):return b'\x07'+struct.pack('<H',dest)+cond
# Put the new test immediately after class resolution. Only its current owner
# and exact resolved class can satisfy an existing visual of the same state key.
block=guarded(op(0x72,char,none),ret,52)+b'\x0f'+i+b'\x25'
top=52+measure(block);guard=iff(op(0x96,i,b'\x37'+array),0)
body=b'\x0f'+a+b'\x10'+i+array
conditions=[op(0x77,a,none),op(0x72,prop_of(a,'Engine.Actor.Owner',4),pawn),
            op(0x7c,prop_of(a,'EnchantType.EnchantDesc'),key)]
# A single current-class live entry scores one. Each obsolete/deleting entry
# scores two, so a legacy group or an old class triggers atomic replacement.
add_score=op(0xa5,score)
at=top+measure(guard)+measure(body)+sum(3+measure(cond) for cond in conditions)+measure(add_score)
pending=context(a,b'\x2d'+instance(api.ref('Engine.Actor.bDeleteMe')),4)
# Codes from this version's Object.uc: 119 is object inequality, 154 is Int ==.
add_score+=guarded(pending,op(0xa5,score),at)
at+=measure(add_score)-measure(op(0xa5,score))
add_score+=guarded(op(0x77,prop_of(a,'Core.Object.Class',4),cls),op(0xa5,score),at)
body+=nested(conditions,add_score,top+measure(guard)+measure(body));body+=inc+go(top)
block+=iff(op(0x96,i,b'\x37'+array),top+measure(guard)+measure(body))+body
block+=guarded(op(0x9a,score,b'\x26'),ret,52+measure(block))
# The original spawn may legitimately fail; only replace an old class variant after success.
api.change(fn,[(38,38,block),(75,75,call(api.name('RemoveEnchant'),key))])
# Removing a state consumes all copies from older builds. Clear the registration
# first, then let the existing ULevel destruction and child callbacks run.
_,_,old,rd=code(p,rem)
assert old[123:133].hex()=='19004c0c030004611716' and old[133]==0x41
rel=next(n for n in rd.nodes if n['op']==0x7a)
assert rel['mem']==83
candidate=local(api.ref(rem+'.EnchantType'))
release=guarded(op(0x72,prop_of(candidate,'Engine.Actor.Owner',4),pawn),old[123:133],179+measure(old[133:149]))
api.change(rem,[(rel['start'],rel['end'],b'\x7c'+old[rel['start']+1:rel['end']]),
                (123,149,old[133:149]+release+go(0))])
from scripttext import update_text
update_text(p,api)

packed=emit_tables(p,raw,api.changes);newdata=bytearray(unwrap(packed)[1])
assert struct.unpack_from('<III',newdata,52)==(1,7282,4735)
struct.pack_into('<I',newdata,56,len(p.exports))
packed=wrap(bytes(newdata));target=W/'Bin/Sephiroth.spg';target.parent.mkdir(exist_ok=True,parents=True);target.write_bytes(packed)
check=parsed(unwrap(packed)[1]);assert len(check.exports)==7284 and code(check,fn) and code(check,rem)
assert check.resolve(new['index'])==fn+'.i'
(W/'spg.json').write_text(json.dumps(dict(before=sha(raw),after=sha(packed),edits=api.report,new_local=check.resolve(new['index'])),indent=2))
