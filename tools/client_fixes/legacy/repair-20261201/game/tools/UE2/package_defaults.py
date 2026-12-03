"""Read version-locked UE2 tagged class defaults, preserving exact raw tags."""
import struct
from script_tools import helper

def tags(p,start,limit):
 p.o=start;result=[]
 while p.o<limit:
  begin=p.o;name=p.name()
  if name=='None':return result,p.o
  info=p.take(1)[0];kind=info&15;sizeid=(info>>4)&7
  struct_name=p.name() if kind==10 else None
  size=[1,2,4,12,16][sizeid] if sizeid<5 else int.from_bytes(p.take(1 if sizeid==5 else 2 if sizeid==6 else 4),'little')
  index=p.compact() if info&128 and kind!=3 else None
  raw=p.take(0 if kind==3 else size)
  assert p.o<=limit
  result.append(dict(name=name,kind=kind,info=info,struct_name=struct_name,index=index,raw=raw,start=begin,end=p.o))
 raise AssertionError('Missing default property terminator')

def defaults(p,cls):
 e=helper.export(p,cls);start=e['offset'];limit=start+e['size'];needle=helper.compact(next(i for i,(n,f) in enumerate(p.names) if n=='Components'))
 candidates=[];at=start
 while True:
  at=p.d.find(needle,at,limit)
  if at<0:break
  try:
   found,end=tags(p,at,limit)
   if end==limit and found and found[0]['name']=='Components' and found[0]['kind']==9:candidates.append(found)
  except (AssertionError,IndexError,ValueError,struct.error,UnicodeError):pass
  at+=1
 assert len(candidates)==1,(cls,len(candidates))
 return e,candidates[0]

def struct_array(p,tag):
 # Values are tagged structs, not raw native UIComponent memory.
 begin=tag['end']-len(tag['raw']);p.o=begin;count=p.compact();at=p.o;result=[]
 for _ in range(count):
  row,at=tags(p,at,tag['end']);result.append(row)
 assert at==tag['end']
 return result

def replacement(p,tag,raw):
 assert tag['kind']==9 and tag['index'] is None
 name=next(i for i,(n,f) in enumerate(p.names) if n==tag['name'])
 return helper.compact(name)+b'\x69'+struct.pack('<H',len(raw))+raw

def scalar(tag):
 raw=tag['raw'];kind=tag['kind']
 return struct.unpack('<f',raw)[0] if kind==4 else int.from_bytes(raw,'little',signed=kind==2) if kind in(1,2) else bool(tag['info']&128) if kind==3 else raw.hex()
