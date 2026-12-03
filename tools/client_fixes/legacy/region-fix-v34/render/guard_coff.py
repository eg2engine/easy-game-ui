"""Convert the guard's three MSVC COFF sections to data with explicit, rebased fixups."""
from pathlib import Path
from struct import unpack_from
w=Path(__file__).resolve().parent;d=(w/'guard.obj').read_bytes()
machine,nsec,stamp,ptrsyms,nsyms,optsize,flags=unpack_from('<HHIIIHH',d); assert machine==0x14c
strings=d[ptrsyms+18*nsyms:]
def sym(idx):
 off=ptrsyms+18*idx
 name=d[off:off+8]
 if name[:4]==bytes(4):name=strings[unpack_from('<I',name,4)[0]:].split(b'\0')[0]
 else:name=name.rstrip(b'\0')
 value,sect=unpack_from('<Ih',d,off+8);return name.decode(),value,sect
sections={}
for i in range(nsec):
 off=20+optsize+i*40;name=d[off:off+8].rstrip(b'\0')
 if name not in [b'.text$mn',b'.text$x',b'.xdata$x']:continue
 n,pos,rel,_,nr=unpack_from('<IIIIH',d,off+16);sections[i+1]=(name,d[pos:pos+n],rel,nr)
starts={3:0x5a1a00,4:0x5a1e80,5:0x5a1af0,6:0x5a1b10,8:0x5a1e00}
assert set(sections)==set(starts)
out=[];ranges=[]
for idx,(name,data,rel,nr) in sections.items():
 start=starts[idx];ranges.append(range(start,start+len(data)));fix=[]
 for j in range(nr):
  location,sy,t=unpack_from('<IIH',d,rel+j*10);n,v,s=sym(sy)
  if n=='??_R0PA_W@8':target=0x385054 # original stage-0 catch type descriptor
  elif s:target=starts[s]+v
  else:target={'___CxxFrameHandler3':0x5a1b60,'_region_core_busy':0x5a2004,'__CxxThrowException@8':0x5a1b70}[n]
  assert t in (6,20) and data[location:location+4]==bytes(4)
  fix.append((location,target,t==20))
 out.append((start,data.hex(),fix))
assert sections[8][1][:4]==bytes([1,0,0,0]),"original const catch qualifiers"
assert all(set(v).isdisjoint(w) for i,v in enumerate(ranges) for w in ranges[i+1:])
(w/'pending_guard.py').write_text('# Generated from region_read_guarded.cpp using ' + '/Od /Oy- /EHs /GS- /GR- /d2FH4-.\nGUARD_SECTIONS = '+repr(out)+'\n')
print(out)
