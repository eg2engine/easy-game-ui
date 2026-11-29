"""Execute original and patched x86 ReadPixels with controlled COM failures.

Uses the actual PE machine code, including original pixel-copy and cleanup paths.
COM objects, pixels and device-loss timing are deterministic substitutes, not a GPU.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

LOST, NOTRESET = 0x88760868, 0x88760869


def execute(path, base=0x10000000, stage=None, hr=LOST, fmt=21, flip=0,
            viewport=True, output=True, null_device=False, coop=0,
            width=3, height=2, success=0):
    pe = pefile.PE(str(path))
    if base != pe.OPTIONAL_HEADER.ImageBase:
        pe.relocate_image(base)
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    u.mem_map(0, 0x1000)
    u.mem_write(0, struct.pack('<I', 0x77777777))
    u.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
    u.mem_write(base, pe.get_memory_mapped_image())
    u.mem_map(0x200000, 0x20000)
    u.mem_map(0x400000, 0x20000)
    u.mem_map(0x700000, 0x10000)
    renderer, device, dvtable, surface, svtable = 0x400000, 0x405000, 0x406000, 0x407000, 0x408000
    vp, pixels, dest = 0x409000, 0x40a000, 0x40c040
    callbacks = {name:0x700000 + n*0x100 for n,name in enumerate(('coop','backbuffer','description','lockrect','unlock','release','color32','color16'))}
    def write32(p, v): u.mem_write(p, struct.pack('<I', v & 0xffffffff))
    def read32(p): return struct.unpack('<I', u.mem_read(p, 4))[0]
    write32(renderer + 0x4748, 0 if null_device else device)
    write32(device, dvtable)
    write32(dvtable + 0x0c, callbacks['coop'])
    write32(dvtable + 0x48, callbacks['backbuffer'])
    write32(surface, svtable)
    for slot, name in ((0x30,'description'), (0x34,'lockrect'), (0x38,'unlock'), (8,'release')):
        write32(svtable + slot, callbacks[name])
    write32(vp+0x9c, width)
    write32(vp+0xa0, height)
    for library in pe.DIRECTORY_ENTRY_IMPORT:
        for imp in library.imports:
            if imp.name == b'??0FColor@@QAE@K@Z': write32(imp.address, callbacks['color32'])
            if imp.name == b'??0FColor@@QAE@EEEE@Z': write32(imp.address, callbacks['color16'])
    u.mem_write(dest-64, b'\xa5' * (64+24+64))
    source_rows = [[0xff123456,0xff789abc,0xffdef012],[0xff13579b,0xff2468ac,0xff112233]]
    raw16 = [[0x0000,0xffff,0xf800],[0x07e0,0x001f,0x8410]]
    pitch = 8 if fmt == 23 else 16
    expected_rows = []
    for y in range(2):
        values = raw16[y] if fmt==23 else source_rows[y]
        u.mem_write(pixels+y*pitch, struct.pack('<' + ('H' if fmt==23 else 'I')*3, *values))
        if fmt == 23:
            expected_rows.append([0xff000000 | (((v>>8)&0xf8)<<16) | (((v>>3)&0xfc)<<8) | ((v&31)<<3) for v in values])
        else:
            expected_rows.append(values)
    if flip: expected_rows.reverse()
    expected = struct.pack('<6I', *(v for row in expected_rows for v in row))
    initial_regs = {UC_X86_REG_EBX:0xb1b1b1b1,UC_X86_REG_ESI:0x51515151,UC_X86_REG_EDI:0xd1d1d1d1,UC_X86_REG_EBP:0xbebebebe}
    for reg,v in initial_regs.items(): u.reg_write(reg,v)
    sp = 0x21f000
    sentinel=0x70f000
    u.mem_write(sp,struct.pack('<4I',sentinel,vp if viewport else 0,dest if output else 0,flip))
    u.reg_write(UC_X86_REG_ESP,sp)
    u.reg_write(UC_X86_REG_ECX,renderer)
    state=dict(calls=[],refs=0,locked=False,status=None,fatal_hr=None)
    reverse={v:k for k,v in callbacks.items()}
    def ret(value, arguments):
        s=u.reg_read(UC_X86_REG_ESP)
        address=read32(s)
        u.reg_write(UC_X86_REG_ESP,s+4+arguments*4)
        u.reg_write(UC_X86_REG_EAX,value & 0xffffffff)
        # Real COM calls may clobber either volatile register.
        u.reg_write(UC_X86_REG_ECX,0xccccdddd)
        u.reg_write(UC_X86_REG_EDX,0xddddcccc)
        u.reg_write(UC_X86_REG_EIP,address)
    def hook(u, addr, size, unused):
        if addr==sentinel:
            state['status']='returned';u.emu_stop();return
        if addr in (base+0x100e7,base+0x10132,base+0x101b0):
            state['status']='original_fatal';state['fatal_hr']=u.reg_read(UC_X86_REG_EAX);u.emu_stop();return
        name=reverse.get(addr)
        if name is None:return
        state['calls'].append(name)
        s=u.reg_read(UC_X86_REG_ESP)
        arg=lambda n:read32(s+4+n*4)
        failure=hr if stage==name else success
        if name=='coop':
            assert arg(0)==device
            ret(hr if stage=='coop' else coop,1)
        elif name=='backbuffer':
            assert [arg(n) for n in range(4)]==[device,0,0,0]
            if failure<0x80000000:
                write32(arg(4),surface);state['refs']+=1
            ret(failure,5)
        elif name=='description':
            assert arg(0)==surface
            if failure<0x80000000:
                u.mem_write(arg(1),struct.pack('<8I',fmt,1,0,0,0,0,3,2))
            ret(failure,2)
        elif name=='lockrect':
            assert arg(0)==surface and arg(3)==0x10
            if not viewport or not output:
                assert struct.unpack('<4I',u.mem_read(arg(2),16))==(0,0,1,1)
            else: assert arg(2)==0
            if failure<0x80000000:
                u.mem_write(arg(1),struct.pack('<2I',pitch,pixels));state['locked']=True
            ret(failure,4)
        elif name=='unlock':
            assert arg(0)==surface and state['locked']
            state['locked']=False;ret(0,1)
        elif name=='release':
            assert arg(0)==surface and state['refs']==1
            state['refs']-=1;ret(1,1)
        elif name in ('color32','color16'):
            this=u.reg_read(UC_X86_REG_ECX)
            value=arg(0) if name=='color32' else ((arg(3)&255)<<24)|((arg(0)&255)<<16)|((arg(1)&255)<<8)|(arg(2)&255)
            write32(this,value);ret(this,1 if name=='color32' else 4)
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(base+0x100a0,sentinel+1,count=20000)
    assert state['status'],state
    if state['status']=='returned':
        assert u.reg_read(UC_X86_REG_ESP)==sp+16,state
        assert all(u.reg_read(r)==v for r,v in initial_regs.items()),state
        assert read32(0)==0x77777777,state
        assert state['refs']==0 and not state['locked'],state
        assert u.mem_read(dest-64,64)==b'\xa5'*64
        assert u.mem_read(dest+24,64)==b'\xa5'*64
        if viewport and output and width==3 and height==2:
            returned_pixels=bytes(u.mem_read(dest,24))
            transient=(stage is not None and hr in (LOST,NOTRESET)) or null_device or coop in (LOST,NOTRESET)
            assert returned_pixels==(struct.pack('<6I',*([0xff000000]*6)) if transient else expected),(state,returned_pixels.hex(),expected.hex())
        elif not output or not viewport or width<=0 or height<=0:
            assert u.mem_read(dest,24)==b'\xa5'*24
    return state


def main(source, candidate, report_path):
    records=[]
    def check(name, path=candidate, **kwargs):
        state=execute(path,**kwargs)
        records.append(dict(name=name,parameters=kwargs,result=state))
        return state
    for base in (0x10000000,0x27000000):
        for stage in ('backbuffer','description','lockrect'):
            old=check('baseline-reproduces-'+stage,source,base=base,stage=stage)
            assert old['status']=='original_fatal' and old['fatal_hr']==LOST
        for fmt in (21,22,23):
            for flip in (0,1):
                original=check('baseline-copy',source,base=base,fmt=fmt,flip=flip)
                fixed=check('candidate-copy',base=base,fmt=fmt,flip=flip)
                assert original['calls']==fixed['calls'][1:]
        check('positive-success-code',base=base,success=1)
        for viewport,output in ((False,False),(True,False),(False,True)):
            check('null-argument-gpu-fence',base=base,viewport=viewport,output=output)
        for stage in ('coop','backbuffer','description','lockrect'):
            for hr in (LOST,NOTRESET):
                for viewport,output in ((True,True),(False,False),(True,False),(False,True)):
                    state=check('recoverable-race',base=base,stage=stage,hr=hr,viewport=viewport,output=output)
                    assert state['status']=='returned'
                    assert 'unlock' not in state['calls']
                    assert state['calls'].count('release')==(1 if stage in ('description','lockrect') else 0)
        for stage in ('backbuffer','description','lockrect'):
            for hr in (0x8876086c,0x8876017c,0x88760827,0x80004005):
                state=check('nontransient-preserves-fatal',base=base,stage=stage,hr=hr)
                assert state['status']=='original_fatal' and state['fatal_hr']==hr
        check('unexpected-coop-failure-not-masked',base=base,coop=0x80004005)
        check('null-device',base=base,null_device=True)
        check('null-device-fence',base=base,null_device=True,viewport=False,output=False)
        for width,height in ((0,2),(3,0),(-1,2),(3,-1),(0x40000000,4)):
            check('invalid-dimensions-no-write',base=base,stage='coop',width=width,height=height)
    result=dict(passed=True,cases=len(records),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),scope='Actual x86 PE instructions in Unicorn; mock COM objects; no GPU, game, network, or visual acceptance',cases_detail=records)
    report_path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='cases_detail'},indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'candidate', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    main(args.source, args.candidate, args.report)
