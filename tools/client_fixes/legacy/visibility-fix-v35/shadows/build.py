from pathlib import Path
import sys, struct, hashlib, json
WORK=Path(__file__).resolve().parent
ROOT=WORK.parents[2]
SRC=next(ROOT.glob("*/V3.4*/Bin/Engine.spg"))
sys.path.insert(0,str(ROOT/".bug-work/repair-20261201/game"))
from localpkg import unwrap,wrap,parsed,sha,compact,export,header,ScriptEdit,instance,context,cast,emit_tables
import script_tools,bytecode_edit
class ShadowReader(script_tools.Reader):
    def expr(self):
        if self.o < len(self.d) and self.d[self.o]==9:
            n=dict(start=self.o,mem=self.mem,op=9);self.nodes.append(n)
            self.take(3);self.expr();n.update(end=self.o,end_mem=self.mem);return 9
        return super().expr()
script_tools.Reader=bytecode_edit.Reader=ShadowReader
code=script_tools.code
raw=SRC.read_bytes();assert sha(raw)=="f66127053d518f486dd78a92e97ec09c0fa5828308b0cb06758d341cf0718667"
p=parsed(unwrap(raw)[1])
from bytecode import guarded, nested, measure
from package_emit import emit
def patch():
    base = parsed(unwrap(raw)[1])
    target = ScriptEdit(p,"Engine",{"Engine":p})
    _,_,init,_ = code(p,"ShadowProjector.InitShadow")
    _,_,update,_ = code(p,"ShadowProjector.UpdateShadow")
    _,_,destroy,_ = code(p,"ShadowProjector.Destroyed")
    _,_,pool_fn,_ = code(p,"ObjectPool.AllocateObject")
    alloc = init[65:92]
    pool = init[73:82]
    tex = init[66:69]
    inv = destroy[25:36]
    fallback = update[237:248]
    assert alloc == bytes.fromhex("0f0176012e6e02191901050500040177160b00041b4315206e0216")
    assert fallback == bytes.fromhex("0f017601112a0b0b206e02")
    null = bytes([0x2a]);ret=b"\x04\x0b"
    exists=lambda value:b"\x77"+value+null+b"\x16"
    absent=lambda value:b"\x72"+value+null+b"\x16"
    eq=lambda a,b:b"\x72"+a+b+b"\x16"
    def either(a,b):return b"\x84"+a+b"\x18"+struct.pack("<H",measure(b)+1)+b+b"\x16"
    # An actor can migrate to a different ULevel while its shadow is active.
    # Keep these materials in Transient as in V3.4's UpdateShadow; generic pool
    # allocations of every other type retain their original owning object.
    previous_new=pool_fn[77:89]
    assert previous_new==bytes.fromhex("0f00621b11018d0b0b005c30")
    requested_class=pool_fn[86:89];shadow_class=init[88:91]
    return_transient=b"\x04\x11\x2a\x0b\x0b"+requested_class
    special=guarded(eq(requested_class,shadow_class),return_transient,106)
    target.change("ObjectPool.AllocateObject",[(77,89,special+previous_new)])
    # Pool checkout removes its entry before handing a material to one projector.
    # Recheck Invalid: the device may have reset while this material was idle.
    start=307
    acquire=guarded(exists(pool),alloc,start)
    acquire+=nested([exists(tex),inv],b"\x0f"+tex+null,start+measure(acquire))
    acquire+=guarded(absent(tex),fallback,start+measure(acquire))
    acquire+=guarded(absent(tex),ret,start+measure(acquire))
    target.change("ShadowProjector.UpdateShadow",[(237,248,acquire)])
    # If a level starts/tears down without its pool, the ordinary unreferenced
    # fallback material will be collected, just like an invalid device material.
    release=destroy[37:57]
    material_outer=context(tex,instance(target.ref('Core.Object.Outer')),size=4)
    pool_outer=context(pool,instance(target.ref('Core.Object.Outer')),size=4)
    is_level=context(material_outer,b"\x61\x2f\x21"+compact(target.name("Level"))+b"\x16",size=4)
    can_return=either(b"\x81"+is_level+b"\x16",eq(material_outer,pool_outer))
    target.change("ShadowProjector.Destroyed",[(37,57,nested([exists(pool),can_return],release,47))])
    text=export(p,"ShadowProjector.ScriptText");off=text["offset"];p.o=off+9
    n=p.compact();original=p.take(n);assert p.o==off+text["size"] and original[-1:]==b"\0"
    old=b"\t\tif( ShadowTexture == None )\r\n\t\t\tShadowTexture = new(None) class'ShadowBitmapMaterial';"
    new="""\t\tif( ShadowTexture == None )
\t\t{
\t\t\tif (Level.ObjectPool != None)
\t\t\t\tShadowTexture = ShadowBitmapMaterial(Level.ObjectPool.AllocateObject(class'ShadowBitmapMaterial'));
\t\t\tif (ShadowTexture != None && ShadowTexture.Invalid)
\t\t\t\tShadowTexture = None;
\t\t\tif (ShadowTexture == None)
\t\t\t\tShadowTexture = new(None) class'ShadowBitmapMaterial';
\t\t\tif (ShadowTexture == None)
\t\t\t\treturn;
\t\t}""".replace("\n","\r\n").encode("ascii")
    assert original.count(old)==1 and original.count(b"if(!ShadowTexture.Invalid)")==1
    source=original.replace(old,new).replace(b"if(!ShadowTexture.Invalid)",b"if(!ShadowTexture.Invalid && Level.ObjectPool != None && (!ShadowTexture.Outer.IsA('Level') || ShadowTexture.Outer == Level.ObjectPool.Outer))")
    target.changes.append((text,p.d[off:off+9]+compact(len(source))+source))
    text=export(p,'ObjectPool.ScriptText');off=text['offset'];p.o=off+9
    n=p.compact();original=p.take(n);assert p.o==off+text['size'] and original[-1:]==b'\0'
    old=b"\tif(Result == None)\r\n\t\tResult = new(Outer) ObjectClass;"
    assert original.count(old)==1
    source=original.replace(old,b"\tif(Result == None)\r\n\t{\r\n\t\tif (ObjectClass == class'ShadowBitmapMaterial')\r\n\t\t\treturn new(None) ObjectClass;\r\n\t\tResult = new(Outer) ObjectClass;\r\n\t}")
    target.changes.append((text,p.d[off:off+9]+compact(len(source))+source))
    assert p.names==base.names and p.imports==base.imports
    packed=emit(p,raw,target.changes)
    plain=unwrap(packed)[1];assert wrap(plain)==packed and plain[36:56]==base.d[36:56]
    q=parsed(plain)
    def serial(pkg,item):return pkg.d[item["offset"]:item["offset"]+item["size"]]
    changed=[q.resolve(b["index"]) for a,b in zip(base.exports,q.exports) if serial(base,a)!=serial(q,b)]
    assert set(changed)=={"ShadowProjector.ScriptText","ShadowProjector.UpdateShadow","ShadowProjector.Destroyed","ObjectPool.ScriptText","ObjectPool.AllocateObject"}
    assert len(base.exports)==len(q.exports)
    for fn in changed:
        if not fn.endswith(".ScriptText"):code(q,fn)
    out=WORK/"output/Bin/Engine.spg";out.parent.mkdir(exist_ok=True,parents=True);out.write_bytes(packed)
    report={"before":sha(raw),"after":sha(packed),"changed_exports":changed,"export_count":len(q.exports),"functions":target.report}
    (WORK/"build.json").write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=="__main__":patch()
