"""Compose the receive ownership corrections against the pinned V3.5 x86 binary."""
import hashlib
import json
from pathlib import Path
import struct
import sys

from keystone import Ks, KS_ARCH_X86, KS_MODE_32
import pefile

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
V35 = ROOT / "更新文件/V3.5-视野对象与技能效果缓存修复测试版"
SOURCE = V35 / "Bin/Sephiroth.dll"
PIN = "a27b0ef267cb112d3b659829115e30bf78e9481fd983a0e11a9a54073ad28401"
DEST = WORK / "candidate/Bin/Sephiroth.dll"
asm = Ks(KS_ARCH_X86, KS_MODE_32)

def align(value, step):
    return (value+step-1)//step*step

def bytes_arg(value):
    return bytes.fromhex(value) if isinstance(value, str) else bytes(value)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def relocations(pe):
    return {e.rva for block in pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type==3}

def signatures(pe):
    exports = [(s.name,s.ordinal,s.address,s.forwarder) for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]
    imports = [(e.dll,[(s.name,s.ordinal,s.address) for s in e.imports]) for e in pe.DIRECTORY_ENTRY_IMPORT]
    return pe.FILE_HEADER.Machine, pe.OPTIONAL_HEADER.AddressOfEntryPoint, exports, imports

class PatchContext:
    def __init__(self):
        self.raw = SOURCE.read_bytes()
        assert digest(self.raw)==PIN
        self.output = bytearray(self.raw)
        self.pe = pefile.PE(data=self.raw)
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.rva = self.pe.OPTIONAL_HEADER.SizeOfImage
        self.code = bytearray()
        self.labels, self.edits = {}, []
        self.original_fixes = relocations(self.pe)
        self.explicit_fixes, self.dropped = set(), set()
        self.allowed = []

    def read(self, rva, length):
        return self.pe.get_data(rva,length)

    def blob(self, name, value):
        assert name not in self.labels
        self.code.extend(b'\xcc'*(-len(self.code)%16))
        start=self.rva+len(self.code)
        self.code.extend(bytes_arg(value(start) if callable(value) else value))
        self.labels[name]=start
        return start

    def stub(self, name, source):
        def assemble(pc):
            s=source(pc) if callable(source) else source
            try:
                result,_=asm.asm(s,pc,as_bytes=True)
            except Exception as e:
                raise ValueError((name,hex(pc),s)) from e
            assert result
            return result
        return self.blob(name,assemble)

    def reloc(self, rva):
        self.explicit_fixes.add(rva)

    def _write(self, pos, data):
        assert pos>=0 and pos+len(data)<=len(self.output)
        self.output[pos:pos+len(data)]=data
        self.allowed.append((pos,len(data)))

    def replace(self,rva,expected_bytes,new_bytes):
        before,after=bytes_arg(expected_bytes),bytes_arg(new_bytes)
        assert len(before)==len(after)>0 and self.read(rva,len(before))==before,(hex(rva),before.hex(),self.read(rva,len(before)).hex())
        end=rva+len(before)
        for old,lo,hi in self.edits:
            assert end<=old or rva>=old+len(lo),(hex(rva),hex(old),'overlapping edits')
        for location in self.original_fixes.intersection(range(rva-3,end)):
            assert rva<=location and location+4<=end,('partial relocation',hex(location),hex(rva))
            self.dropped.add(location)
        self._write(self.pe.get_offset_from_rva(rva),after)
        self.edits.append((rva,before,after))

    def branch(self,rva,expected_bytes,to_rva,call=False):
        before=bytes_arg(expected_bytes)
        assert len(before)>=5
        inst=(b'\xe8' if call else b'\xe9')+struct.pack('<i',to_rva-rva-5)
        self.replace(rva,before,inst.ljust(len(before),b'\x90'))

    def finalize(self):
        pe=self.pe
        opt=pe.OPTIONAL_HEADER
        assert not opt.DATA_DIRECTORY[4].Size and pe.get_overlay_data_start_offset() is None
        fixes=(self.original_fixes-self.dropped)|self.explicit_fixes
        blocks={}
        for rva in sorted(fixes):
            blocks.setdefault(rva & ~4095,[]).append(0x3000|(rva&4095))
        rel=bytearray()
        for page,vals in blocks.items():
            if len(vals)%2: vals.append(0)
            rel+=struct.pack('<II',page,8+2*len(vals))+struct.pack('<'+'H'*len(vals),*vals)
        directory=opt.DATA_DIRECTORY[5]
        start=pe.get_offset_from_rva(directory.VirtualAddress)
        relocsec=pe.get_section_by_rva(directory.VirtualAddress)
        assert start+len(rel)<=relocsec.PointerToRawData+relocsec.SizeOfRawData
        assert not any(self.raw[start+directory.Size:start+len(rel)])
        self._write(start,bytes(rel).ljust(directory.Size,b'\x00'))
        self._write(directory.get_field_absolute_offset('Size'),struct.pack('<I',len(rel)))
        hdr=pe.sections[-1].get_file_offset()+40
        assert hdr+40<=opt.SizeOfHeaders and not any(self.raw[hdr:hdr+40])
        pos=align(len(self.output),opt.FileAlignment)
        size=align(len(self.code),opt.FileAlignment)
        assert size
        self._write(hdr,struct.pack('<8sIIIIIIHHI',b'.recvown',len(self.code),self.rva,size,pos,0,0,0,0,0x60000020))
        self._write(pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),struct.pack('<H',len(pe.sections)+1))
        self._write(opt.get_field_absolute_offset('SizeOfImage'),struct.pack('<I',align(self.rva+len(self.code),opt.SectionAlignment)))
        self._write(opt.get_field_absolute_offset('SizeOfCode'),struct.pack('<I',opt.SizeOfCode+size))
        self.output+=bytes(pos-len(self.output))+self.code.ljust(size,b'\x00')
        self._write(opt.get_field_absolute_offset('CheckSum'),struct.pack('<I',pefile.PE(data=self.output).generate_checksum()))
        changed=pefile.PE(data=self.output)
        assert changed.verify_checksum() and signatures(changed)==signatures(pe)
        assert changed.OPTIONAL_HEADER.DllCharacteristics==opt.DllCharacteristics and relocations(changed)==fixes
        assert changed.get_data(self.rva,len(self.code))==self.code
        for rva in self.explicit_fixes:
            val=changed.get_dword_at_rva(rva)-self.base
            assert 0<=val<changed.OPTIONAL_HEADER.SizeOfImage,(hex(rva),hex(val))
        restored=self.output[:len(self.raw)]
        for pos,n in self.allowed: restored[pos:pos+n]=self.raw[pos:pos+n]
        assert restored==self.raw
        return bytes(self.output)

def main():
    from messages.patch_messages import apply as messages
    from connections.patch_connections import apply as connections
    ctx=PatchContext()
    messages(ctx)
    connections(ctx)
    data=ctx.finalize()
    DEST.parent.mkdir(parents=True,exist_ok=True)
    temp=DEST.with_suffix('.pending')
    temp.write_bytes(data)
    temp.replace(DEST)
    report=dict(before=PIN,after=digest(data),helpers=ctx.labels,
                sites=[dict(rva=hex(a),before=b.hex(),after=c.hex()) for a,b,c in ctx.edits],
                removed_relocs=sorted(ctx.dropped-ctx.explicit_fixes),added_relocs=sorted(ctx.explicit_fixes-ctx.original_fixes))
    (WORK/'candidate/build.json').write_text(json.dumps(report,indent=2),'utf-8')
    print(report['after'],len(report['sites']),'sites',len(ctx.labels),'helpers')

if __name__=='__main__': main()
