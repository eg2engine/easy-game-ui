"""Small version-pinned UE2 package/bytecode adapter for lifecycle-only edits."""
import struct

def compact(value):
    neg=value<0;value=abs(value);out=bytearray([(value&63)|(128 if neg else 0)]);value>>=6
    if value:out[0]|=64
    while value:
        n=value&127;value>>=7;out.append(n|(128 if value else 0))
    return bytes(out)

class Package:
    def __init__(self,data):
        self.d=data;self.o=0;self.names=[];self.imports=[];self.exports=[]
        tag,self.version,self.license,self.flags,nc,no,ec,eo,ic,io=struct.unpack_from('<IHH7I',data)
        assert tag==0x9e2a83c1
        self.o=no
        for _ in range(nc):
            n=self.compact();b=self.take(abs(n)*(2 if n<0 else 1))
            self.names.append((b[:-2].decode('utf-16le') if n<0 else b[:-1].decode('latin1'),self.i32(False)))
        self.name_offset=no;self.name_end=self.o
        self.o=io
        for _ in range(ic):self.imports.append(dict(class_package=self.name(),class_name=self.name(),outer=self.i32(),name=self.name()))
        self.o=eo
        for i in range(ec):
            e=dict(index=i+1,class_index=self.compact(),super_index=self.compact(),outer=self.i32(),name_index=self.compact(),flags=self.i32(False),size=self.compact())
            e['name']=self.names[e['name_index']][0];e['offset']=self.compact() if e['size'] else 0
            assert 0<=e['offset']<=len(data) and 0<=e['size']<=len(data)-e['offset']
            self.exports.append(e)
    def take(self,n):
        assert n>=0;b=self.d[self.o:self.o+n];assert len(b)==n;self.o+=n;return b
    def i32(self,signed=True):return int.from_bytes(self.take(4),'little',signed=signed)
    def compact(self):
        b=self.take(1)[0];neg=b&128;n=b&63;more=b&64;shift=6
        for _ in range(4):
            if not more:return -n if neg else n
            b=self.take(1)[0];n|=(b&127)<<shift;more=b&128;shift+=7
        assert not more;return -n if neg else n
    def name(self):return self.names[self.compact()][0]
    def resolve(self,i):
        if not i:return ''
        e=self.exports[i-1] if i>0 else self.imports[-i-1]
        prefix=self.resolve(e['outer']);return (prefix+'.' if prefix else '')+e['name']
    def export(self,name):return next(e for e in self.exports if self.resolve(e['index'])==name)
    def serial(self,e):return self.d[e['offset']:e['offset']+e['size']]

def emit(p,patches,extra_names=()):
    out=bytearray(p.d);exports=[dict(e) for e in p.exports]
    for index,serial in patches.items():
        e=exports[index-1];e['offset']=len(out);e['size']=len(serial);out.extend(serial)
    if extra_names:
        name_at=len(out);out+=p.d[p.name_offset:p.name_end]
        for name,flags in extra_names:
            raw=name.encode('ascii')+b'\0';out+=compact(len(raw))+raw+struct.pack('<I',flags)
        struct.pack_into('<II',out,12,len(p.names)+len(extra_names),name_at)
    offset=len(out)
    for e in exports:
        out+=compact(e['class_index'])+compact(e['super_index'])+struct.pack('<i',e['outer'])+compact(e['name_index'])+struct.pack('<I',e['flags'])+compact(e['size'])
        if e['size']:out+=compact(e['offset'])
    struct.pack_into('<I',out,24,offset);return bytes(out)

class Bytecode:
    def __init__(self,data):self.d=data;self.o=0;self.mem=0;self.nodes=[];self.jumps=[]
    def take(self,n):
        b=self.d[self.o:self.o+n];assert len(b)==n;self.o+=n;self.mem+=n;return b
    def index(self):
        old=self.o;v=Package.compact(self);self.mem+=4-(self.o-old);return v
    def expr(self):
        node=dict(start=self.o,mem=self.mem);self.nodes.append(node);op=self.take(1)[0];node['op']=op
        if op in (0,1,2,0x20,0x21,0x44):node['ref']=self.index()
        elif op in (4,0x0e,0x2d,0x37):self.expr()
        elif op==5:self.take(1);self.expr()
        elif op==0x0a:
            pos=self.o;target=struct.unpack('<H',self.take(2))[0]
            if target!=0xffff:self.jumps.append((pos,target));self.expr()
        elif op in (0x0f,0x14,0x10,0x1a,0x45):self.expr();self.expr()
        elif op in (0x40,0x41):self.expr();self.expr();self.expr()
        elif op==0x11:
            for _ in range(4):self.expr()
        elif op in (6,7):
            pos=self.o;target=struct.unpack('<H',self.take(2))[0];self.jumps.append((pos,target))
            if op==7:self.expr()
        elif op==0x18:self.take(2);self.expr()
        elif op in (0x19,0x12):
            self.expr();skip,size=struct.unpack('<HB',self.take(3));start=self.mem;self.expr();assert self.mem-start==skip
        elif op==0x1f:
            while self.take(1)!=b'\0':pass
        elif op==0x34:
            while self.take(2)!=b'\0\0':pass
        elif op==0x39:self.take(1);self.expr()
        elif op in (0x13,0x2e,0x36):node['ref']=self.index();self.expr()
        elif op in (0x24,0x2c):self.take(1)
        elif op in (0x1d,0x1e):self.take(4)
        elif op in (0x22,0x23):self.take(12)
        elif op in (0x1b,0x1c,0x38):
            node['ref']=self.index()
            while self.expr()!=0x16:pass
        elif op in (0x2f,0x30,0x31):
            if op==0x2f:
                self.expr();pos=self.o;target=struct.unpack('<H',self.take(2))[0];self.jumps.append((pos,target))
        elif op>=0x60:
            if op<0x70:self.take(1)
            while self.expr()!=0x16:pass
        elif op not in (0x0b,0x16,0x17,0x25,0x26,0x27,0x28,0x2a,0x47):raise AssertionError(('unknown opcode',hex(op),self.o-1))
        node.update(end=self.o,end_mem=self.mem);return op
    def all(self):
        while self.o<len(self.d):self.expr()
        assert all(t in {n['mem'] for n in self.nodes} for p,t in self.jumps);return self

def function(p,path):
    e=p.export(path);p.o=e['offset'];fields=[p.compact() for _ in range(6)]
    assert p.names[fields[0]][0]=='None'
    size_at=p.o+12-e['offset'];mem=struct.unpack('<4i',p.take(16))[3]
    code_at=p.o-e['offset'];body=p.serial(e)[code_at:-7];r=Bytecode(body).all();assert r.mem==mem
    return e,size_at,code_at,body,r
