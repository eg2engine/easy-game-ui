from pathlib import Path
import argparse
import hashlib
import json
import struct
import subprocess
import pefile

w=Path(__file__).resolve().parent
root=w.parents[2]
release=next((root/'更新文件').glob('V3.13-*/Bin/Sephiroth.dll'))
v313='c6f8903459a7e1e1c27103353370bc53cb7bcc2abf84cdf4ef6220064fed0728'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def widen_headers(source, dest):
    raw=bytearray(source.read_bytes())
    p=pefile.PE(data=raw)
    hdr=p.OPTIONAL_HEADER.SizeOfHeaders
    a=p.OPTIONAL_HEADER.FileAlignment
    assert p.FILE_HEADER.PointerToSymbolTable==0 and not p.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
    assert min(s.PointerToRawData for s in p.sections if s.SizeOfRawData)==hdr
    last=p.sections[-1].get_file_offset()+40
    assert not any(raw[last:hdr])
    n=max(0,(last+5*40-hdr+a-1)//a)*a
    assert all(not s.PointerToRelocations and not s.PointerToLinenumbers for s in p.sections)
    for dbg in getattr(p,'DIRECTORY_ENTRY_DEBUG',[]):
        if dbg.struct.PointerToRawData:
            struct.pack_into('<I',raw,dbg.struct.get_field_absolute_offset('PointerToRawData'),dbg.struct.PointerToRawData+n)
    for s in p.sections:
        if s.PointerToRawData:
            struct.pack_into('<I',raw,s.get_field_absolute_offset('PointerToRawData'),s.PointerToRawData+n)
    struct.pack_into('<I',raw,p.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfHeaders'),hdr+n)
    raw[hdr:hdr]=bytes(n)
    dest.write_bytes(raw)
def compile_sources():
    subprocess.run(['cmd','/d','/c','build.cmd'],cwd=w,check=True)
def build(source,output):
    assert sha(release)==v313
    assert sha(source) in {v313, '4f2b0a046321baf87238a2be6572bb9db4c00f6d027a7db8262366080535627b'}
    orig=pefile.PE(str(release))
    pe=pefile.PE(str(source))
    for rva,size in [(0x8a50,0x8b),(0x8ad0,0x40),(0x8cc0,0x1ac),(0x9290,0x2a),(0x96a0,8),(0x69170,0x2a0)]:
        assert pe.get_data(rva,size)==orig.get_data(rva,size)
    output.mkdir(exist_ok=True,parents=True)
    prepared=output/'prepared.dll'
    widen_headers(source,prepared)
    from embed_handshake import build_module
    target=output/'Sephiroth.dll'
    meta=output/'network.json'
    for f in (target,meta):
        if f.exists():f.unlink()
    build_module(prepared,w/'helper.dll',target,meta,sha(prepared))
    report=json.loads(meta.read_bytes())
    report['v313']=v313
    report['before_network']=sha(source)
    meta.write_text(json.dumps(report,indent=2),'utf8')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=release)
    parser.add_argument('--out',type=Path,default=w/'preview')
    parser.add_argument('--compile',action='store_true')
    args=parser.parse_args()
    if args.compile:compile_sources()
    build(args.source,args.out)
