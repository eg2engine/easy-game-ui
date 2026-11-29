"""Run the final fixed-base PE's ABI and OOM diagnostic detours in Unicorn."""
from pathlib import Path
import json,struct,pefile
from unicorn import Uc,UC_ARCH_X86,UC_MODE_32,UC_HOOK_CODE
from unicorn.x86_const import *
root=Path(__file__).resolve().parents[2];work=root/'.bug-work/MemoryV3';report=json.loads((work/'final.json').read_text());pe=pefile.PE(str(work/'final/SEP.exe'));base=pe.OPTIONAL_HEADER.ImageBase
regs=[UC_X86_REG_EAX,UC_X86_REG_ECX,UC_X86_REG_EDX,UC_X86_REG_EBX,UC_X86_REG_ESP,UC_X86_REG_EBP,UC_X86_REG_ESI,UC_X86_REG_EDI]
initial=[0x11223344,0x400000,0x55667788,0x99887766,0x21e000,0x21f000,0x44332211,0x8899aabb]
def setup():
    u=Uc(UC_ARCH_X86,UC_MODE_32)
    for at,size in [(0,4096),(base,pe.OPTIONAL_HEADER.SizeOfImage),(0x200000,0x20000),(0x400000,4096),(0x700000,4096)]:u.mem_map(at,size)
    u.mem_write(base,pe.get_memory_mapped_image())
    w=lambda a,v:u.mem_write(a,struct.pack('<I',v&0xffffffff));r=lambda a:struct.unpack('<I',u.mem_read(a,4))[0]
    for reg,value in zip(regs,initial):u.reg_write(reg,value)
    u.reg_write(UC_X86_REG_EFLAGS,0x246)
    return u,w,r
cases=0
for caller,wanted in [(0x5bfd,65520),(0x5d06,8388608),(0x12345,0)]:
    u,w,r=setup();w(initial[4],base+caller);w(initial[5]-0x18,65520);w(initial[5]+8,8388608);calls=[]
    def hook(u,address,size,data):
        if address==base+report['functions']['KXPoolOOM']:
            sp=u.reg_read(UC_X86_REG_ESP);calls.append((r(sp+4),r(sp+8)));ret=r(sp)
            for reg in [UC_X86_REG_EAX,UC_X86_REG_ECX,UC_X86_REG_EDX]:u.reg_write(reg,0xdeadbeef)
            u.reg_write(UC_X86_REG_EFLAGS,0x203);u.reg_write(UC_X86_REG_ESP,sp+12);u.reg_write(UC_X86_REG_EIP,ret)
        if address==base+0x3e07:u.emu_stop()
    u.hook_add(UC_HOOK_CODE,hook);u.emu_start(base+0x3e00,0,count=10000)
    assert calls==[(0x400000,wanted)] and all(u.reg_read(reg)==v for reg,v in zip(regs,initial) if reg!=UC_X86_REG_ESP)
    assert u.reg_read(UC_X86_REG_ESP)==initial[4]-8 and r(initial[4]-8)==base+0x21014 and r(initial[4]-4)==0 and r(initial[4])==base+caller
    assert u.reg_read(UC_X86_REG_EFLAGS)==0x246;cases+=1
for name,argc in [('Free',1),('Realloc',3)]:
    h=next(x for x in report['hooks'] if x['name']==name);u,w,r=setup();w(initial[4],0x700100)
    args=[0x401000,100248,0x402000][:argc]
    for i,v in enumerate(args):w(initial[4]+4+4*i,v)
    def entry(u,address,size,data):
        if address==base+report['functions']['KXPool'+name]:u.emu_stop()
    u.hook_add(UC_HOOK_CODE,entry);u.emu_start(base+h['rva'],0,count=10000);sp=u.reg_read(UC_X86_REG_ESP)
    assert r(sp)==0x700100 and [r(sp+4+4*i) for i in range(argc+1)]==[initial[1],*args];cases+=1
    u,w,r=setup();sp=initial[4];w(sp,0x700100);w(sp+4,initial[1])
    for i,v in enumerate(args):w(sp+8+4*i,v)
    def body(u,address,size,data):
        if address==base+h['rva']+5:u.emu_stop()
    u.hook_add(UC_HOOK_CODE,body);u.emu_start(base+report['functions']['KXPool'+name+'Body'],0,count=10000)
    bp=u.reg_read(UC_X86_REG_EBP);assert u.reg_read(UC_X86_REG_ECX)==initial[1] and r(bp+4)==0x700100 and [r(bp+8+4*i) for i in range(argc)]==args
    cases+=1
(work/'gate-verification.json').write_text(json.dumps(dict(passed=True,cases=cases,scope='Actual final PE ABI and OOM gates; controlled callbacks; fixed base matches original stripped-relocation EXE.'),indent=2))
print('MEMORY_GATES_PASS',cases)
