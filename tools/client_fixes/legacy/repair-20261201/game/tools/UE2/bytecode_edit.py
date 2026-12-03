import struct
from script_tools import helper,Reader,code
ci=helper.compact
def measure(b):
 r=Reader(b)
 while r.o<len(b):r.expr()
 return r.mem


def local(i):return b'\x00'+ci(i)


def instance(i):return b'\x01'+ci(i)


def cast(i,e):return b'\x2e'+ci(i)+e


def context(obj,e,size=0):return b'\x19'+obj+struct.pack('<HB',measure(e),size)+e


def call(i,*args):return b'\x1b'+ci(i)+b''.join(args)+b'\x16'


def final(i,*args):return b'\x1c'+ci(i)+b''.join(args)+b'\x16'


def guarded(condition,body,at):
 block=b'\x07'+b'\x00\x00'+condition+body
 return b'\x07'+struct.pack('<H',at+measure(block))+condition+body


def edited(p,name,edits):
 e,h,b,r=code(p,name);nodes={n['start']:n for n in r.nodes}
 changes=[]
 for start,end,new in edits:
  sm=nodes[start]['mem'];em=nodes[end]['mem'] if end<len(b) else r.mem
  assert not any(start<pos<end for pos,target in r.jumps)
  changes.append((start,end,new,sm,em,measure(new)-(em-sm)))
 updated=bytearray(b)
 # Edits nested inside short-circuit RHS expressions also change their
 # relative skip lengths; absolute jump relocation alone is insufficient.
 for n in r.nodes:
  if n['op']==0x18:
   delta=sum(c[-1] for c in changes if n['start']+3<=c[0] and c[1]<=n['end'])
   if delta:struct.pack_into('<H',updated,n['start']+1,struct.unpack_from('<H',b,n['start']+1)[0]+delta)
  elif n['op'] in (0x19,0x12):
   # Context has its own relative bytecode-memory skip, independent of
   # absolute jumps. Resizing a nested call/argument must update it too.
   obj=Reader(b[n['start']+1:]);obj.expr()
   skip_at=n['start']+1+obj.o;rhs=skip_at+3
   delta=sum(c[-1] for c in changes if rhs<=c[0]<n['end'] and c[1]<=n['end'])
   if delta:struct.pack_into('<H',updated,skip_at,struct.unpack_from('<H',b,skip_at)[0]+delta)
 for pos,target in r.jumps:
  if any(start<=pos<end for start,end,*_ in changes):continue
  assert all(not sm<target<em for _,_,_,sm,em,_ in changes)
  relocated=target+sum(delta for _,_,_,sm,em,delta in changes if em<=target)
  struct.pack_into('<H',updated,pos,relocated)
 for start,end,new,*_ in sorted(changes,reverse=True):updated[start:end]=new
 checked=Reader(bytes(updated)).all();assert checked.mem==r.mem+sum(c[-1] for c in changes)
 serial=bytearray(p.d[e['offset']:e['offset']+h['code_offset']]+updated+p.d[e['offset']+e['size']-7:e['offset']+e['size']])
 struct.pack_into('<i',serial,h['size_offset'],checked.mem)
 return e,bytes(serial),dict(function=name,old_memory=r.mem,new_memory=checked.mem,jumps_valid=True)
