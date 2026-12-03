from pathlib import Path
import struct, sys, json, hashlib
import os
import numpy as np

work = Path(__file__).resolve().parent
flight = work.parent
root = flight.parents[1]
sys.path.insert(0, str(root/".bug-work/repair-20261201/game/tools/UE2"))
from package_tools import parsed, export, header, compact, unwrap, wrap
import script_tools

normal_expr=script_tools.Reader.expr
def read_expr(self):
    op=self.d[self.o]
    if op not in (0x2f,0x30,0x31):return normal_expr(self)
    node={"start": self.o,"mem": self.mem,"op":op}
    self.nodes.append(node)
    self.take(1)
    if op==0x2f:
        self.expr()
        pos=self.o
        target=struct.unpack("<H",self.take(2))[0]
        self.jumps.append((pos,target))
    node.update(end=self.o,end_mem=self.mem)
    return op
script_tools.Reader.expr=read_expr
def serial(p,e):return p.d[e["offset"]:e["offset"]+e["size"]]
def sha(data):return hashlib.sha256(data).hexdigest()
def sdk(plain):
    key=bytes(json.loads((Path(os.environ["KX_SDK_KEYS_JSON"])).read_bytes())["base_key"][:100])
    arr=np.frombuffer(plain,dtype=np.uint8)
    return ((arr^np.resize(np.frombuffer(key,dtype=np.uint8),len(arr)))+np.resize(np.arange(79,dtype=np.uint8),len(arr))).tobytes()
def read_text(p,e):
    p.o=e["offset"]+9
    length=p.compact()
    assert length>0 and p.d[p.o+length-1]==0 and p.o+length==e["offset"]+e["size"]
    return p.d[p.o:p.o+length-1]
def describe(p,name):
    e,h,b,r=script_tools.code(p,name)
    def ref(n):
        idx=n["ref"]
        return p.names[idx][0] if n["op"] in (0x1b,0x21,0x38) else p.resolve(idx)
    end=0
    for n in r.nodes:
        if n["start"]>=end:
            print(n["mem"],hex(n["op"]),[(hex(f["op"]),ref(f)) for f in r.nodes if "ref" in f and n["start"]<=f["start"]<n["end"]])
            end=n["end"]
def build(source,dest,inspect=False):
    source_bytes=source.read_bytes()
    plain=unwrap(source_bytes)[1]
    p=parsed(plain)
    q=parsed((work/"sdk/Bin/FlightDepartureDonor.u").read_bytes())
    name="Character.Destroyed"
    donor_name="FlightDepartureDonor.Destroyed"
    e,h,original_code,original=script_tools.code(p,name)
    _,_,body,reader=script_tools.code(q,donor_name)
    text=export(p,"Character.ScriptText")
    orig_text=read_text(p,text)
    if inspect:
        describe(p,name);describe(q,donor_name)
        begin=orig_text.index(b"event Destroyed()")
        print(orig_text[begin:begin+1700].decode("latin1").encode("ascii","replace").decode())
        return
    obj={p.resolve(i).casefold():i for i in [*(e["index"] for e in p.exports),*(-i-1 for i in range(len(p.imports)))]}
    names={pair[0].casefold():i for i,pair in enumerate(p.names)}
    edits=[]
    for node in reader.nodes:
        if "ref" not in node:continue
        op=node["op"]; idx=node["ref"]
        assert op in (0,1,0x20,0x1b,0x1c),hex(op)
        if op==0x1b:
            old=q.names[idx][0]; replacement=names[old.casefold()]
        else:
            old=q.resolve(idx); local=old.replace("FlightDepartureDonor.Destroyed.","Character.Destroyed.")
            replacement=obj[local.removeprefix("Sephiroth.").casefold()]
        pos=node["start"]+1
        assert body[pos:pos+len(compact(idx))]==compact(idx)
        edits.append((pos,len(compact(idx)),compact(replacement)))
    mapped=bytearray(body)
    for pos,width,data in reversed(edits):mapped[pos:pos+width]=data
    mapped=bytes(mapped)
    changed=script_tools.Reader(mapped).all()
    assert changed.mem==reader.mem
    # Keep the shipped parent call, halo cleanup and any unrelated current code.
    def roots(r):
        end=0
        for n in r.nodes:
            if n["start"]>=end:
                yield n
                end=n["end"]
    old_top=list(roots(original)); new_top=list(roots(changed))
    assert original_code[:old_top[1]["start"]]==mapped[:new_top[1]["start"]]
    assert old_top[1]["op"]==7 and new_top[1]["op"]==0x2f
    old_end=next(n for n in old_top if n["mem"]==original.jumps[0][1])
    new_end=next(n for n in new_top if n["mem"]>new_top[1]["mem"] and n["op"]==0x30)
    delta=new_end["end_mem"]-old_end["mem"]
    keep=bytearray(original_code[old_end["start"]:])
    for pos,jump in original.jumps:
        if pos>=old_end["start"]:
            assert jump>=old_end["mem"]
            struct.pack_into("<H",keep,pos-old_end["start"],jump+delta)
    new_code=mapped[:new_end["end"]]+keep
    check=script_tools.Reader(new_code).all()
    assert check.mem==original.mem+delta
    function=bytearray(serial(p,e)[:h["code_offset"]])+new_code+serial(p,e)[-7:]
    struct.pack_into("<i",function,h["size_offset"],check.mem)
    begin=orig_text.index(b"event Destroyed()")
    start=orig_text.index(b"\tif ( IsA('Hero')",begin)
    stop=orig_text.index(b"\t// keios -haloeffect",start)
    snippet=(work/"FlightDepartureDonor.uc").read_text().split("    foreach",1)[1].split("    if (HaloEffect",1)[0]
    updated=orig_text[:start]+("    foreach"+snippet+"\n").replace("\n","\r\n").encode("ascii")+orig_text[stop:]
    txt=serial(p,text)[:9]+compact(len(updated)+1)+updated+b"\0"
    out=bytearray(plain)
    exports=[dict(row) for row in p.exports]
    for changed_export,data in [(e,function),(text,txt)]:
        exports[changed_export["index"]-1].update(offset=len(out),size=len(data))
        out+=data
    table=len(out)
    for x in exports:
        out+=compact(x["class_index"])+compact(x["super_index"])+struct.pack("<i",x["outer"])+compact(names[x["name"].casefold()])+struct.pack("<I",x["flags"])+compact(x["size"])
        if x["size"]:out+=compact(x["offset"])
    struct.pack_into("<I",out,24,table)
    # The package has a single generation. Its name and export counts must
    # describe the newly added local as well as the original script objects.
    assert struct.unpack_from("<I",out,52)[0]==1
    struct.pack_into("<II",out,56,len(exports),len(p.names))
    after=parsed(bytes(out))
    assert p.names==after.names and p.imports==after.imports and len(p.exports)==len(after.exports)
    touched=[p.resolve(x["index"]) for x,y in zip(p.exports,after.exports) if serial(p,x)!=serial(after,y)]
    assert set(touched)=={name,"Character.ScriptText"}
    assert script_tools.code(after,name)[2]==new_code and read_text(after,export(after,"Character.ScriptText"))==updated
    encoded=wrap(bytes(out));assert unwrap(encoded)[1]==out
    dest.mkdir(exist_ok=True)
    (dest/"Sephiroth.spg").write_bytes(encoded)
    (dest/"Sephiroth.u").write_bytes(sdk(bytes(out)))
    (dest/"cleanup-build.json").write_text(json.dumps(dict(source=sha(source_bytes),output=sha(encoded),sdk=sha(sdk(bytes(out))),changed=touched,original_script=original.mem,updated_script=check.mem),indent=2))
    print(touched,sha(encoded))
if __name__=="__main__":
    standalone="--standalone" in sys.argv or "--inspect" in sys.argv
    source=next((root/"更新文件").glob("V3.6-*/Bin/Sephiroth.spg")) if standalone else flight/"candidate-spawn/Sephiroth.spg"
    build(source,work/"standalone" if standalone else flight/"final","--inspect" in sys.argv)
