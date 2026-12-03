import pathlib,struct,json,re,hashlib
class Package:
 def __init__(self,p):
  self.p=p;self.d=p.read_bytes();self.o=0;self.names=[];self.imports=[];self.exports=[]
  (self.magic,self.version,self.license,self.flags,self.nc,self.no,self.ec,self.eo,self.ic,self.io)=struct.unpack_from('<IHH7I',self.d)
  assert self.magic==0x9e2a83c1
  self.o=self.no
  for _ in range(self.nc):
   count=self.compact(); b=self.take(count if count>=0 else -count*2)
   name=b.rstrip(b'\0').decode('cp936',errors='replace') if count>=0 else b.decode('utf-16le').rstrip('\0')
   self.names.append((name,self.i32(False)))
  self.name_end=self.o;self.o=self.io
  for _ in range(self.ic):
   self.imports.append(dict(class_package=self.name(),class_name=self.name(),outer=self.i32(),name=self.name()))
  self.import_end=self.o;self.o=self.eo
  for i in range(self.ec):
   e=dict(index=i+1,class_index=self.compact(),super_index=self.compact(),outer=self.i32(),name=self.name(),flags=self.i32(False),size=self.compact())
   e['offset']=self.compact() if e['size'] else 0
   assert 0<=e['offset']<=len(self.d) and 0<=e['size']<=len(self.d)-e['offset'],e
   self.exports.append(e)
  self.export_end=self.o
 def take(self,n):
  a=self.d[self.o:self.o+n];assert len(a)==n;self.o+=n;return a
 def i32(self,signed=True):return int.from_bytes(self.take(4),'little',signed=signed)
 def compact(self):
  x=self.take(1)[0];neg=x&128;n=x&63;shift=6
  if x&64:
   for _ in range(4):
    x=self.take(1)[0];n|=(x&127)<<shift;shift+=7
    if not x&128:break
  return -n if neg else n
 def name(self):return self.names[self.compact()][0]
 def resolve(self,i,trail=()):
  if i==0:return ''
  if i in trail:return '<cycle>'
  e=self.exports[i-1]if i>0 else self.imports[-i-1]
  o=self.resolve(e['outer'],trail+(i,))
  return o+'.'+e['name']if o else e['name']
 def json(self):
  es=[]
  for e in self.exports:
   e=e.copy();e['path']=self.resolve(e['index']);e['class']=self.resolve(e['class_index']);e['super']=self.resolve(e['super_index']);es.append(e)
  return dict(file=self.p.name,version=self.version,license=self.license,name_count=self.nc,export_count=self.ec,import_count=self.ic,name_end=self.name_end,import_end=self.import_end,export_end=self.export_end,length=len(self.d),names=self.names,imports=self.imports,exports=es)
