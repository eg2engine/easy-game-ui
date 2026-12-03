import struct
import package_tools as helper

class Reader:
 def __init__(self,data):self.d=data;self.o=0;self.mem=0;self.nodes=[];self.jumps=[]
 def take(self,n):
  b=self.d[self.o:self.o+n];assert len(b)==n;self.o+=n;self.mem+=n;return b
 def index(self):
  old=self.o;v=helper.Package.compact(self);self.mem+=4-(self.o-old);return v
 def expr(self):
  node=dict(start=self.o,mem=self.mem);self.nodes.append(node);op=self.take(1)[0];node['op']=op
  if op in (0,1,2,0x20,0x21,0x44):node['ref']=self.index()
  elif op in (4,0x0e,0x2d,0x37):self.expr()
  elif op==5:self.take(1);self.expr()
  elif op==0x0a:
   pos=self.o;target=struct.unpack('<H',self.take(2))[0]
   if target!=0xffff:self.jumps.append((pos,target));self.expr()
  elif op in (0x0f,0x14,0x10,0x1a,0x45):self.expr();self.expr()
  elif op in (0x40,0x41):self.expr();self.expr();self.expr() # DynArrayInsert/Remove
  elif op==0x11:
   for _ in range(4):self.expr() # UE2 New: outer, name, flags, class
  elif op in (6,7):
   pos=self.o;target=struct.unpack('<H',self.take(2))[0];self.jumps.append((pos,target))
   if op==7:self.expr()
  elif op==0x18:self.take(2);self.expr()
  elif op in (0x19,0x12):
   self.expr();skip,size=struct.unpack('<HB',self.take(3));start=self.mem;self.expr();assert self.mem-start==skip,(node,skip,self.mem-start)
  elif op==0x1f:
   while self.take(1)!=b'\0':pass
  elif op==0x34:
   while self.take(2)!=b'\0\0':pass # EX_UnicodeStringConst, UTF-16 code units
  elif op==0x39:self.take(1);self.expr()
  elif op in (0x13,0x2e,0x36):node['ref']=self.index();self.expr() # MetaCast / DynamicCast / StructMember
  elif op in (0x24,0x2c):self.take(1)
  elif op in (0x1d,0x1e):self.take(4)
  elif op in (0x22,0x23):self.take(12) # RotationConst / VectorConst
  elif op==0x43: # EX_DelegateFunction: delegate property, function FName, args
   node['ref']=self.index();node['name_ref']=self.index()
   while self.expr()!=0x16:pass
  elif op in (0x1b,0x1c,0x38): # VirtualFunction / FinalFunction / GlobalFunction
   node['ref']=self.index()
   while self.expr()!=0x16:pass
  elif op>=0x60:
   if op<0x70:self.take(1)
   while self.expr()!=0x16:pass
  elif op not in (0x0b,0x16,0x17,0x25,0x26,0x27,0x28,0x2a,0x47):raise AssertionError((hex(op),self.o-1))
  node.update(end=self.o,end_mem=self.mem);return op
 def all(self):
  while self.o<len(self.d):self.expr()
  assert all(t in {n['mem'] for n in self.nodes} for p,t in self.jumps)
  return self


def code(p,name):
 e=helper.export(p,name);h=helper.header(p,e)
 b=p.d[e['offset']+h['code_offset']:e['offset']+e['size']-7]
 r=Reader(b).all();assert r.mem==h['script_size'];return e,h,b,r
