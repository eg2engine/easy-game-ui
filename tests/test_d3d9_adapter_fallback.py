"""Run actual selection / GetDeviceCaps machine code with COM fault injection."""
from pathlib import Path
import argparse
import hashlib
import itertools
import json
import random
import struct

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *

FAILURES=(0x8876086a,0x8876086b,0x8876086c,0x8876017c,0x80004005)


def run(path, *, patched, configured=0, count=2, live_count=None, results=None, device=False, base=0x10000000):
    if live_count is None:live_count=count
    if results is None:results=[0x8876086a]*count
    pe=pefile.PE(str(path))
    if base!=pe.OPTIONAL_HEADER.ImageBase:pe.relocate_image(base)
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    u.mem_map(0,0x1000);u.mem_write(0,struct.pack('<I',0x12345678))
    u.mem_map(base,(pe.OPTIONAL_HEADER.SizeOfImage+4095)&~4095)
    u.mem_write(base,pe.get_memory_mapped_image())
    u.mem_map(0x200000,0x20000)
    u.mem_map(0x400000,0x40000)
    u.mem_map(0x700000,0x10000)
    renderer,d3d,vtable=0x400000,0x408000,0x409000
    metadata=0x410000
    getcount,getcaps,logger=0x700100,0x700200,0x700300
    def w(p,v):u.mem_write(p,struct.pack('<I',v&0xffffffff))
    def r(p):return struct.unpack('<I',u.mem_read(p,4))[0]
    w(renderer+0x4144,configured);w(renderer+0x4710,metadata)
    w(renderer+0x4714,count);w(renderer+0x4718,count)
    w(renderer+0x471c,0xdeadbeef);w(renderer+0x4744,d3d)
    w(renderer+0x4748,0x40f000 if device else 0)
    w(d3d,vtable);w(vtable+0x10,getcount);w(vtable+0x38,getcaps)
    w(base+0x82204,logger)
    u.mem_write(renderer+0x4160,b'\x5a'*4+b'\xa5'*0x130+b'\x5a'*4)
    for n in range(count):u.mem_write(metadata+0x44c*n,bytes([n+1])*0x44c)
    ebp,sp=0x21f000,0x21e000
    u.reg_write(UC_X86_REG_EBP,ebp);u.reg_write(UC_X86_REG_ESP,sp)
    u.reg_write(UC_X86_REG_EBX,renderer);u.reg_write(UC_X86_REG_ESI,0x12341234)
    u.reg_write(UC_X86_REG_EDI,0x99999999)
    state=dict(queries=[],count_calls=0,branch=None,hr=None,copy_verified=False)
    def ret(hr,args):
        s=u.reg_read(UC_X86_REG_ESP);addr=r(s)
        u.reg_write(UC_X86_REG_ESP,s+4+args*4)
        u.reg_write(UC_X86_REG_EAX,hr&0xffffffff)
        u.reg_write(UC_X86_REG_ECX,0xccccdddd);u.reg_write(UC_X86_REG_EDX,0xddddcccc)
        u.reg_write(UC_X86_REG_EIP,addr)
    def hook(u,addr,size,unused):
        if addr in (base+0x11785,base+0x1176d):
            state['branch']='success' if addr==base+0x11785 else 'fatal'
            state['hr']=u.reg_read(UC_X86_REG_EAX)
            u.emu_stop();return
        if addr==base+0x11dbe:
            state['copy_verified']=True;u.emu_stop();return
        s=u.reg_read(UC_X86_REG_ESP)
        if addr==getcount:
            assert r(s+4)==d3d
            state['count_calls']+=1
            ret(live_count,1)
        elif addr==getcaps:
            this,ordinal,kind,caps=struct.unpack('<4I',u.mem_read(s+4,16))
            assert this==d3d and kind==1 and caps==renderer+0x4164
            assert ordinal<count and ordinal<len(results)
            state['queries'].append(ordinal)
            hr=results[ordinal]
            # Failed drivers may leave a partially written output. A later
            # success must completely replace it before the normal Init resumes.
            u.mem_write(caps,bytes([0xf0|ordinal])*16)
            if hr<0x80000000:u.mem_write(caps,bytes([ordinal+1])*0x130)
            ret(hr,4)
    u.hook_add(UC_HOOK_CODE,hook)
    u.emu_start(base+0x11719,base+0x11786,count=10000)
    assert state['branch'] is not None
    assert u.reg_read(UC_X86_REG_ESP)==sp
    assert u.reg_read(UC_X86_REG_EBP)==ebp
    assert u.reg_read(UC_X86_REG_EBX)==renderer
    assert u.reg_read(UC_X86_REG_ESI)==8
    assert u.reg_read(UC_X86_REG_EDI)==logger
    assert r(ebp-4)==8 and r(0)==0x12345678
    assert u.mem_read(renderer+0x4160,4)==b'\x5a'*4
    assert u.mem_read(renderer+0x4294,4)==b'\x5a'*4
    assert r(renderer+0x4144)==configured&0xffffffff
    assert r(renderer+0x4748)==(0x40f000 if device else 0)
    first=configured if 0<=configured<count else 0
    expected=[first]
    if patched and results[first]>=0x80000000 and not device:
        for n in range(min(max(count,0),max(live_count,0))):
            if n==first:continue
            expected.append(n)
            if results[n]<0x80000000:break
    assert state['queries']==expected,(state,expected)
    successes=[n for n in expected if results[n]<0x80000000]
    assert state['branch']==('success' if successes else 'fatal'),state
    selected=successes[0] if successes else first
    assert r(renderer+0x471c)==selected
    assert state['hr']==(results[selected] if successes else results[first])
    expected_count=int(patched and results[first]>=0x80000000 and not device)
    assert state['count_calls']==expected_count
    if successes:
        assert u.mem_read(renderer+0x4164,0x130)==bytes([selected+1])*0x130
        # Execute the original downstream identity copy, using the chosen
        # runtime ordinal. This catches stale original-adapter metadata.
        u.emu_start(base+0x11d9d,base+0x11dbf,count=3000)
        assert state['copy_verified']
        assert u.mem_read(renderer+0x4294,0x44c)==bytes([selected+1])*0x44c
    state['selected']=selected
    return state


def main(source, candidate, report_path):
    records=[]
    def check(name,path=candidate,**kw):
        state=run(path,patched=path==candidate,**kw)
        records.append(dict(name=name,parameters=kw,result=state))
    for base in (0x10000000,0x27000000):
        check('original-stops-with-usable-secondary',source,base=base,results=[0x8876086a,0])
        # Exhaust all success/failure combinations and preferred ordinals for
        # one through four adapters, including invalid configured ordinals.
        for count in range(1,5):
            for values in itertools.product((0,0x8876086a),repeat=count):
                for configured in [-2,-1,*range(count),count,count+10]:
                    check('adapter-combinations',base=base,count=count,results=list(values),configured=configured)
        for fail in FAILURES:
            check('each-failure-selects-alternative',base=base,count=3,results=[fail,fail,0],configured=1)
            check('all-fail-preserves-first-HRESULT',base=base,count=3,results=[fail,0x80004005,0x8876086c])
        for live in (0,1,2,3,10,0xffffffff):
            check('cached-identity-list-bound',base=base,count=3,live_count=live,results=[0x8876086a,0x80004005,0])
        for configured in (0,1,2):
            check('existing-device-not-rebound',base=base,count=3,configured=configured,device=True,results=[0x8876086a,0,0])
        check('nonnegative-success-value',base=base,results=[0x8876086a,1])
        check('first-nonnegative-success-value',base=base,results=[1,0])
    rng=random.Random(20261122)
    for n in range(150):
        count=rng.randrange(1,9)
        check('randomized-order-and-HRESULT',count=count,configured=rng.randrange(-2,count+3),
              results=[rng.choice([0,1,*FAILURES]) for _ in range(count)],live_count=rng.randrange(count+3),
              device=rng.choice([False,False,False,True]),base=rng.choice([0x10000000,0x27000000]))
    report=dict(passed=True,cases=len(records),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),
                scope='Actual x86 PE selection, COM calls, and downstream adapter identity copy; mock COM; no actual GPU or full game',cases_detail=records)
    report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='cases_detail'},indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'candidate', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    main(args.source, args.candidate, args.report)
