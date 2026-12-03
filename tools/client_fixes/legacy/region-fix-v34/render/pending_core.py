"""Finish orphaned progressive Core package reads at a native loader boundary."""
import struct
from pathlib import Path
import runpy
from keystone import Ks,KS_ARCH_X86,KS_MODE_32
from capstone import Cs,CS_ARCH_X86,CS_MODE_32
from capstone.x86 import X86_OP_IMM,X86_OP_MEM
BASE=0x10300000
# Persistent entries are only bits and counts. No borrowed UObject survives a frame here.
COUNT=BASE+0x5a2000
BUSY=COUNT+4
CURSOR=COUNT+8
BITS=COUNT+0x20
GRID=BASE+0x404c10
CORE=BASE+0x26ca48
PURGE=BASE+0x26c8b4
GEN=BASE+0x5a4000
CODE=BASE+0x5a1000
TRACK=CODE
PUMP=CODE+0x180
ORDINARY=CODE+0x540
NAMED=CODE+0x640
FULL=CODE+0x750
CLEAN=BASE+0x5a18c0
WORLD_ALL=CODE+0x900
WORLD_DYNAMIC=CODE+0x930
GUARD=CODE+0x960
NORMAL_CALL=CODE+0x9a0
EXCEPTION=CODE+0x9d0
NORMAL_SNAPSHOT=CODE+0xb80
RESTORE_MISSING=CODE+0xc50
CRIT_PTR=CODE+0xd90
CALL_STAGE=COUNT+0x360
CALL_CRITICAL=COUNT+0x364
# Export distances verified in the current Core.dll. Use two independent IAT
# anchors so a differently laid out module never gets a private-data write.
CORE_LOAD=BASE+0x26c8a4
CORE_REG_TO_CRIT=0xfb894-0x1b2a30
REG_MINUS_READ=0x1b2a30-0x7cea0
def apply(p):
    ks=Ks(KS_ARCH_X86,KS_MODE_32);md=Cs(CS_ARCH_X86,CS_MODE_32);md.detail=True
    def emit(va,source,limit):
        blob=bytes(ks.asm(source,va)[0]);assert va+len(blob)<=limit,hex(va+len(blob))
        p.emit(va-BASE,blob)
        for i in md.disasm(blob,va):
            for o in i.operands:
                if o.type==X86_OP_MEM and BASE<=o.mem.disp<BASE+0x5a6000:
                    assert i.disp_size==4;p.reloc(i.address-BASE+i.disp_offset)
                elif o.type==X86_OP_IMM and BASE<=o.imm<BASE+0x5a6000 and i.mnemonic!='call' and not i.mnemonic.startswith('j'):
                    assert i.imm_size==4;p.reloc(i.address-BASE+i.imm_offset)
    def site(rva,expected,where):
        old=bytes.fromhex(expected);p.patch(rva,old,b'\xe9'+struct.pack('<i',where-(BASE+rva+5))+b'\x90'*(len(old)-5))
    # Match the original stage-0 const wchar_t* catch and balance the guard via
    # C++ destruction even when an unrelated exception propagates to the caller.
    # Compiler-generated x86 C++ unwind registration uses the same version-three
    # runtime handler already imported by this Engine build. Preserve relocations.
    guard=runpy.run_path(str(Path(__file__).with_name('pending_guard.py')))
    for start,hexcode,fixups in guard['GUARD_SECTIONS']:
        blob=bytearray.fromhex(hexcode)
        for offset,dest,rel32 in fixups:
            if rel32: struct.pack_into('<i',blob,offset,dest-(start+offset+4))
            else: struct.pack_into('<I',blob,offset,BASE+dest);p.reloc(start+offset)
        p.emit(start,bytes(blob))
    emit(BASE+0x5a1b60,f"jmp dword ptr [{BASE+0x26cdb4}]",BASE+0x5a1b70)
    emit(BASE+0x5a1b70,f"jmp dword ptr [{BASE+0x26cdb0}]",NORMAL_SNAPSHOT)
    # Capture the result only after the original stage's catch has returned.
    site(0xf8728,'8b7d608b552c'.replace('2c','5c'),TRACK)
    emit(TRACK,f"""
      pushad
      mov ecx,[ebp+0x5c]
      cmp ecx,80
      jae done
      mov edx,[ebp+0x60]
      cmp edx,80
      jae done
      imul ecx,ecx,80
      add ecx,edx
      test eax,eax
      jnz complete
      imul edx,ecx,80
      add edx,[{CORE}]
      cmp dword ptr [edx+0x40],0
      je complete
      bts dword ptr [{BITS}],ecx
      jc registered
      inc dword ptr [{COUNT}]
      inc dword ptr [{GEN}]
    registered:
      cmp dword ptr [edx+0x40],-1
      jne done
      push ecx
      mov ecx,[ebp-0x40]
      mov edx,[{CALL_STAGE}]
      mov eax,[{CALL_CRITICAL}]
      call {RESTORE_MISSING}
      pop ecx
      imul edx,ecx,12
      mov dword ptr [edx+{GRID+4}],1001
      jmp done
    complete:
      btr dword ptr [{BITS}],ecx
      jnc done
      dec dword ptr [{COUNT}]
    done:
      popad
      mov edi,[ebp+0x60]
      mov edx,[ebp+0x5c]
      jmp {BASE+0xf872e}
    """,PUMP)
    # ECX engine, EDX array of four current candidates (byte_offset+1), or NULL
    # where no ordinary cell is desired. EAX progressive flag. Return 0 for no
    # eligible entry, 1 for progress/removal, 2 for publication requiring disposal.
    emit(PUMP,f"""
      push ebp
      mov ebp,esp
      sub esp,0x34
      push ebx
      push esi
      push edi
      mov ebx,ecx
      mov [ebp-4],edx
      mov [ebp-8],eax
      mov ecx,[{COUNT}]
      test ecx,ecx
      jz idle
      cmp dword ptr [{BUSY}],0
      jne idle
      test edx,edx
      jz search
      xor esi,esi
    count_active:
      cmp esi,4
      je search
      mov eax,[edx+esi*4]
      inc esi
      test eax,eax
      jz count_active
      dec eax
      push edx
      xor edx,edx
      mov edi,12
      div edi
      pop edx
      bt dword ptr [{BITS}],eax
      jnc count_active
      dec ecx
      jnz count_active
      jmp idle
    search:
      mov esi,[{CURSOR}]
      mov ecx,200
    seek_word:
      mov eax,[esi*4+{BITS}]
    test_bit:
      test eax,eax
      jz nextword
      bsf edx,eax
      mov edi,esi
      shl edi,5
      add edi,edx
      mov [ebp-0xc],edx
      mov edx,[ebp-4]
      test edx,edx
      jz choose
      imul edi,edi,12
      inc edi
      cmp edi,[edx]
      je skipbit
      cmp edi,[edx+4]
      je skipbit
      cmp edi,[edx+8]
      je skipbit
      cmp edi,[edx+12]
      je skipbit
      mov edi,esi
      shl edi,5
      add edi,[ebp-0xc]
      jmp choose
    skipbit:
      mov edx,[ebp-0xc]
      btr eax,edx
      jmp test_bit
    nextword:
      inc esi
      cmp esi,200
      jb same
      xor esi,esi
    same:
      dec ecx
      jnz seek_word
      jmp idle
    choose:
      inc esi
      cmp esi,200
      jb setcursor
      xor esi,esi
    setcursor:
      mov [{CURSOR}],esi
      imul esi,edi,12
      add esi,{GRID}
      cmp dword ptr [esi],0
      jne forget
      imul edx,edi,80
      add edx,[{CORE}]
      mov [ebp-0x10],edx
      mov eax,[edx+0x40]
      test eax,eax
      jz forget
      cmp eax,-1
      je failure
      cmp eax,2
      ja started
      mov ecx,[edx+4]
      or ecx,[edx+0x10]
      or ecx,[edx+0x1c]
      or ecx,[edx+0x24]
      or ecx,[edx+0x34]
      or ecx,[edx+0x38]
      or ecx,[edx+0x48]
      or ecx,[edx+0x4c]
      jz failure
    started:
      cmp eax,99999
      je terminal
      cmp eax,13
      ja forget
      mov [ebp-0x24],eax
      call {CRIT_PTR}
      mov dword ptr [ebp-0x1c],0
      test eax,eax
      jz snapshot_done
      mov eax,[eax]
      mov [ebp-0x1c],eax
    snapshot_done:
      mov eax,edi
      xor edx,edx
      mov ecx,80
      div ecx
      mov [ebp-0x14],eax
      mov [ebp-0x18],edx
      mov ecx,10
      xor edx,edx
      div ecx
      add eax,0x30
      add edx,0x30
      mov [ebp-0x30],ax
      mov [ebp-0x2e],dx
      mov word ptr [ebp-0x2c],0x2d
      mov eax,[ebp-0x18]
      xor edx,edx
      div ecx
      add eax,0x30
      add edx,0x30
      mov [ebp-0x2a],ax
      mov [ebp-0x28],dx
      mov word ptr [ebp-0x26],0
      mov dword ptr [ebp-0x20],0
      lea eax,[ebp-0x20]
      push eax
      push dword ptr [ebp-8]
      push dword ptr [ebp-0x18]
      push dword ptr [ebp-0x14]
      lea eax,[ebp-0x30]
      push eax
      push {BASE+0x2a2f9c}
      push {BASE+0xe3600}
      call {BASE+0x5a1a00}
      add esp,28
      cmp dword ptr [ebp-0x20],0
      jne failed_read
      test eax,eax
      jnz publish
      mov edx,[ebp-0x10]
      cmp dword ptr [edx+0x40],-1
      je failed_native
      cmp dword ptr [edx+0x40],0
      je forget
      mov eax,1
      jmp exit
    terminal:
      mov eax,[edx+0x34]
      test eax,eax
      jz failure
    publish:
      mov [eax+0x44],ebx
      mov ecx,[ebx+0x138]
      test ecx,ecx
      jz published
      mov ecx,[ecx+0x30]
      test ecx,ecx
      jz published
      mov ecx,[ecx]
      test ecx,ecx
      jz published
      mov edx,[eax+0x30]
      test edx,edx
      jz published
      mov edx,[edx]
      test edx,edx
      jz published
      mov ecx,[ecx+0x62c]
      mov [edx+0x62c],ecx
    published:
      mov [esi],eax
      mov dword ptr [esi+4],1
      mov dword ptr [esi+8],0
      mov eax,2
      jmp remove
    failed_read:
      mov edx,[ebp-0x10]
      mov dword ptr [edx+0x40],-1
      push 1
      push dword ptr [ebp-0x18]
      push dword ptr [ebp-0x14]
      push 0
      push 1
      lea eax,[ebp-0x30]
      push eax
      push {BASE+0x2a2f9c}
      push 0
      call {BASE+0xe3600}
      add esp,32
    failed_native:
      mov eax,[ebp-0x1c]
      mov edx,[ebp-0x24]
      lea ecx,[ebp-0x30]
      call {RESTORE_MISSING}
    failure:
      mov eax,edi
      xor edx,edx
      mov ecx,80
      div ecx
      push edx
      push eax
      call dword ptr [{PURGE}]
      add esp,8
      mov dword ptr [esi+4],0
      mov dword ptr [esi+8],0
    forget:
      mov eax,1
    remove:
      btr dword ptr [{BITS}],edi
      jnc exit
      dec dword ptr [{COUNT}]
      inc dword ptr [{GEN}]
      jmp exit
    idle:
      xor eax,eax
    exit:
      pop edi
      pop esi
      pop ebx
      mov esp,ebp
      pop ebp
      ret
    """,ORDINARY)
    site(0xf9499,'c745fc02000000',ORDINARY)
    emit(ORDINARY,f"""
      mov dword ptr [ebp-4],2
      cmp dword ptr [{COUNT}],0
      je done
      cmp dword ptr [ebp-0x1a8],0
      jne done
      pushad
    another:
      mov ecx,[ebp+0x54]
      lea edx,[ebp-0x1c0]
      mov eax,[ebp+0x74]
      call {PUMP}
      test eax,eax
      jz finished
      cmp eax,2
      jne budget
      call {CLEAN}
    budget:
      cmp dword ptr [ebp+0x74],0
      je another
    finished:
      popad
    done:
      jmp {BASE+0xf94a0}
    """,NAMED)

    # Cover the complete push/mov/call sequence, leaving the existing add esp,4.
    origin=0xf8055
    original=bytes.fromhex('8b45e450e8')+struct.pack('<i',0xe21a0-(origin+5))
    site(0xf8051,original.hex(),NAMED)
    emit(NAMED,f"""
      cmp dword ptr [{COUNT}],0
      je start
      pushad
    another:
      mov ecx,[ebp+0x54]
      xor edx,edx
      mov eax,[ebp+0x74]
      call {PUMP}
      test eax,eax
      jz finished
      cmp eax,2
      jne budget
      call {CLEAN}
    budget:
      cmp dword ptr [{COUNT}],0
      je finished
      cmp dword ptr [ebp+0x74],0
      je another
      popad
      mov eax,[ebx+0x138]
      jmp {BASE+0xf8010}
    finished:
      popad
    start:
      mov eax,[ebp-0x1c]
      push eax
      call {BASE+0xe21a0}
      jmp {BASE+0xf805a}
    """,FULL)
    # Full world teardown may be the last frame. Ask Core to run its normal
    # synchronous finish before the native full release sees the published level.
    emit(FULL,f"""
      pushad
      mov ebx,ecx
    again:
      cmp dword ptr [{COUNT}],0
      je done
      mov ecx,ebx
      xor edx,edx
      xor eax,eax
      call {PUMP}
      test eax,eax
      jne again
    done:
      popad
      ret
    """,CLEAN)
    # The caller frame remains that of SEP_DynamicLoadMap; partial cancellation
    # can therefore exclude any ordinary destinations currently being prepared.
    emit(CLEAN,f"""
      mov ecx,[ebp+0x78]
      test ecx,ecx
      jz skip
      inc dword ptr [{BUSY}]
      push ecx
      push dword ptr [ebp+0x70]
      mov ecx,[ebp+0x54]
      jmp {BASE+0x5a18f0}
    skip:
      ret
    """,BASE+0x5a18f0)
    emit(BASE+0x5a18f0,f"call {BASE+0xeaeb0};dec dword ptr [{BUSY}];ret",WORLD_ALL)
    # These are called directly by GameToLobby and external world switches, too.
    for rva,expected,bridge,register,old,next_rva in [
        (0xea055,'c645fc0168'+'68335a10',WORLD_ALL,'edi','push 0x105a3368',0xea05e),
        (0xea6e1,'c645fc0168'+'30345a10',WORLD_DYNAMIC,None,'push 0x105a3430',0xea6ea)]:
        p.unreloc(rva+5)
        site(rva,expected,bridge)
        this='mov ecx,edi' if register else 'mov ecx,[ebp-0x34]'
        emit(bridge,f'mov byte ptr [ebp-4],1; {this}; call {FULL}; {old};jmp {BASE+next_rva}',bridge+0x30)
    site(0xf7eef,'897558897524',GUARD)
    emit(GUARD,f"""
      cmp dword ptr [{BUSY}],0
      je normal
      mov eax,[ebx+0x138]
      jmp {BASE+0xf8010}
    normal:
      mov [ebp+0x58],esi
      mov [ebp+0x24],esi
      jmp {BASE+0xf7ef5}
    """,NORMAL_CALL)
    site(0xf86cc,('e8'+struct.pack('<i',0xe3600-0xf86d1).hex()),NORMAL_CALL)
    # A null failure-output designates the original caller. Its native typed
    # catch must receive the same exception (including the original message).
    emit(NORMAL_CALL,f"""
      call {NORMAL_SNAPSHOT}
      mov edx,esp
      push 0
      push dword ptr [edx+0x1c]
      push dword ptr [edx+0x18]
      push dword ptr [edx+0x14]
      push dword ptr [edx+8]
      push dword ptr [edx+4]
      push {BASE+0xe3600}
      call {BASE+0x5a1a00}
      add esp,28
      jmp {BASE+0xf86d1}
    """,EXCEPTION)
    # Read the original call's x/y arguments before entering Core so that an
    # exception (possibly while opening more than one package) cannot confuse
    # a later stage or another package with the requested region's open failure.
    emit(NORMAL_SNAPSHOT,f"""
      push eax
      push ecx
      push edx
      mov eax,[esp+36]
      imul eax,eax,80
      add eax,[esp+40]
      imul eax,eax,80
      add eax,[{CORE}]
      mov eax,[eax+0x40]
      mov [{CALL_STAGE}],eax
      mov dword ptr [{CALL_CRITICAL}],0
      call {CRIT_PTR}
      test eax,eax
      jz done
      mov eax,[eax]
      mov [{CALL_CRITICAL}],eax
    done:
      pop edx
      pop ecx
      pop eax
      ret
    """,RESTORE_MISSING)
    # EAX=previous critical state, EDX=previous per-coordinate Core stage,
    # ECX=the very filename supplied to SEP_StaticLoadObject. Distinguish a
    # missing primary map from an existing corrupt map or a missing dependency.
    emit(RESTORE_MISSING,f"""
      cmp edx,2
      ja done
      test ecx,ecx
      jz done
      push ebx
      push esi
      push edi
      mov ebx,eax
      mov esi,ecx
      call {CRIT_PTR}
      test eax,eax
      jz leave_regs
      mov edi,eax
      cmp dword ptr [edi],ebx
      je leave_regs
      sub esp,0x800
      lea eax,[esp]
      push 0
      push eax
      push 0
      push esi
      call dword ptr [{BASE+0x26c770}]
      add esp,0x810
      test eax,eax
      jnz leave_regs
      mov [edi],ebx
    leave_regs:
      pop edi
      pop esi
      pop ebx
    done:
      ret
    """,CRIT_PTR)
    emit(CRIT_PTR,f"""
      mov eax,[{CORE_LOAD}]
      add eax,{REG_MINUS_READ}
      cmp eax,[{CORE}]
      jne unavailable
      add eax,{CORE_REG_TO_CRIT}
      ret
    unavailable:
      xor eax,eax
      ret
    """,CODE+0xf00)
