import struct
from script_tools import helper
ci=helper.compact

def emit(p,original,patches):
 old_exports=[dict(e) for e in p.exports];data=bytearray(p.d)
 for e,serial in patches:
  p.exports[e['index']-1]=dict(e,offset=len(data),size=len(serial));data.extend(serial)
 offset=len(data);names={n:i for i,(n,f) in enumerate(p.names)}
 for e in p.exports:
  data.extend(ci(e['class_index'])+ci(e['super_index'])+struct.pack('<i',e['outer'])+ci(names[e['name']])+struct.pack('<I',e['flags'])+ci(e['size']))
  if e['size']:data.extend(ci(e['offset']))
 struct.pack_into('<I',data,24,offset)
 check=helper.parsed(bytes(data));changed={e['index'] for e,s in patches}
 for a,b in zip(old_exports,check.exports):
  if a['index'] not in changed:assert a==b and p.d[a['offset']:a['offset']+a['size']]==check.d[b['offset']:b['offset']+b['size']]
 wrapped=helper.wrap(bytes(data));assert helper.unwrap(wrapped)[1]==bytes(data)
 return wrapped

def emit_tables(p,original,patches):
 """Append reviewed names/imports as well as code, keeping all old indices."""
 old=helper.parsed(helper.unwrap(original)[1]);data=bytearray(p.d)
 assert p.names[:len(old.names)]==old.names and p.imports[:len(old.imports)]==old.imports
 changed={e['index'] for e,s in patches}
 for e,serial in patches:
  p.exports[e['index']-1]=dict(e,offset=len(data),size=len(serial));data.extend(serial)
 names={n:i for i,(n,f) in enumerate(p.names)};name_offset=len(data)
 # Existing FNames can mix byte strings and UTF-16, including names that have
 # no GBK representation. Keep their original encoding, indices and flags.
 data.extend(old.d[old.no:old.name_end])
 for text,flags in p.names[len(old.names):]:
  try:
   encoded=text.encode('gbk')+b'\0'
   length=len(encoded)
  except UnicodeEncodeError:
   encoded=(text+'\0').encode('utf-16-le')
   length=-(len(encoded)//2)
  data.extend(ci(length)+encoded+struct.pack('<I',flags))
 import_offset=len(data)
 for e in p.imports:data.extend(ci(names[e['class_package']])+ci(names[e['class_name']])+struct.pack('<i',e['outer'])+ci(names[e['name']]))
 export_offset=len(data)
 for e in p.exports:
  data.extend(ci(e['class_index'])+ci(e['super_index'])+struct.pack('<i',e['outer'])+ci(names[e['name']])+struct.pack('<I',e['flags'])+ci(e['size']))
  if e['size']:data.extend(ci(e['offset']))
 for at,v in ((12,len(p.names)),(16,name_offset),(20,len(p.exports)),(24,export_offset),(28,len(p.imports)),(32,import_offset)):struct.pack_into('<I',data,at,v)
 check=helper.parsed(bytes(data))
 assert check.names==p.names
 for a,b in zip(old.exports,check.exports):
  if a['index'] not in changed:assert a==b and old.d[a['offset']:a['offset']+a['size']]==check.d[b['offset']:b['offset']+b['size']]
 return helper.wrap(bytes(data))
