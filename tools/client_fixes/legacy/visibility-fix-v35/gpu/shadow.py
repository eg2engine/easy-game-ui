"""Batch an actor's shadow IDs before its existing projector disposal routine."""
from keystone import Ks,KS_ARCH_X86,KS_MODE_32
from pathlib import Path
import struct
SHADOW=0x59e600
STATE=0x5a4700
LIMIT=64
def apply(p,replace):
    b=p.OPTIONAL_HEADER.ImageBase
    ks=Ks(KS_ARCH_X86,KS_MODE_32)
    def emit(at,source,limit):
        blob=bytes(ks.asm(source,addr=b+at)[0]);assert at+len(blob)<=limit
        replace(at,bytes(len(blob)),blob)
    def hook(site,dest,old):
        expected=bytes.fromhex(old)
        replace(site,expected,b'\xe9'+struct.pack('<i',dest-site-5)+b'\x90'*(len(expected)-5))
    # Cached values are object-array slot numbers, never borrowed device pointers.
    # Build once and reuse across ordinary shadow removals. Invalidate when URenderDevice
    # is constructed/copied/destroyed (all supplied D3D/D3D9/OpenGL backends use the
    # exported base constructors). Unsupported future device counts fall back to a
    # complete enumeration without imposing a fixed number of releasable resources.
    assert not any(p.get_data(STATE,8+LIMIT*4))
    for pos,(epilogue,pop_args) in enumerate(((0x3614,0),(0x366e,0),(0x3777,4))):
        at=0x59e940+pos*0x28
        if pop_args:
            old='83c410c20400'
        else:
            old='83c410c3cc'
        hook(epilogue,at,old)
        emit(at,f"""
            call pc
          anchor:
            mov byte ptr [edx+{STATE-at-5}],0
            add esp,0x10
            ret {pop_args}
          pc:
            mov edx,[esp]
            ret
        """,at+0x28)
    # In D3D9, ResourceCached is a readiness test: for texture wrappers it only
    # tests two of the four COM resource members. A render target can still occupy
    # the hash even if that public query returns false. Backends providing caching
    # perform the actual lookup inside FlushResource. Keep optional non-caching
    # backends on their original, primary-only contract.
    hook(0x94017,SHADOW,'3bfb74448b17')
    emit(SHADOW,f"""
        push ebp
        mov ebp,esp
        push ebx
        push esi
        push edi
        sub esp,0x30
        mov dword ptr [ebp-0x10],0
        test edi,edi
        jz auxiliary
        mov ecx,edi
        mov eax,[ecx]
        call dword ptr [eax+0xb8]
        test eax,eax
        jz auxiliary
        mov ecx,eax
        call add_id
      auxiliary:
        mov eax,[esi+0x260]
        mov ecx,[eax+0x3f0]
        test ecx,ecx
        jz collected
        mov [ebp-0x14],ecx
        mov ecx,[ecx+0x5c]
        test ecx,ecx
        jz second
        call add_id
      second:
        mov ecx,[ebp-0x14]
        mov ecx,[ecx+0x60]
        test ecx,ecx
        jz collected
        call add_id
      collected:
        cmp dword ptr [ebp-0x10],0
        je done
        call pc
      base_anchor:
        mov eax,[edi+0x404b44]
        test eax,eax
        jz primary
        mov eax,[eax+0x3c]
      primary:
        mov [ebp-0x18],eax
        cmp byte ptr [edi+{STATE}],1
        je cached
        mov dword ptr [edi+{STATE+4}],0
        xor ebx,ebx
      scan:
        mov edx,[edi+0x26cbf4]
        test edx,edx
        jz done
        cmp ebx,[edx+4]
        jge scan_end
        mov eax,ebx
        call valid_device
        test ecx,ecx
        jz advance
        mov eax,[edi+{STATE+4}]
        cmp eax,{LIMIT}
        jae overflow
        mov [edi+eax*4+{STATE+8}],ebx
        inc dword ptr [edi+{STATE+4}]
        jmp advance
      overflow:
        mov eax,ebx
        mov [ebp-0x1c],eax
        jmp flush_cached_prefix
      advance:
        inc ebx
        jmp scan
      scan_end:
        mov byte ptr [edi+{STATE}],1
      cached:
        mov dword ptr [ebp-0x1c],-1
      flush_cached_prefix:
        xor ebx,ebx
      visit_cached:
        cmp ebx,[edi+{STATE+4}]
        jae extra
        mov eax,[edi+ebx*4+{STATE+8}]
        call valid_device
        test ecx,ecx
        jz next_cached
        call release_ids
      next_cached:
        inc ebx
        jmp visit_cached
      extra:
        mov ebx,[ebp-0x1c]
        test ebx,ebx
        js done
      extra_entry:
        mov edx,[edi+0x26cbf4]
        test edx,edx
        jz done
        cmp ebx,[edx+4]
        jge done
        mov eax,ebx
        call valid_device
        test ecx,ecx
        jz extra_next
        call release_ids
      extra_next:
        inc ebx
        jmp extra_entry
      done:
        add esp,0x30
        pop edi
        pop esi
        pop ebx
        pop ebp
        jmp {b+0x940e2}
      add_id:
        mov eax,[ecx]
        call dword ptr [eax]
        xor ecx,ecx
      check_id:
        cmp ecx,[ebp-0x10]
        jge store
        cmp eax,[ebp+ecx*8-0x38]
        jne try_id
        cmp edx,[ebp+ecx*8-0x34]
        je added
      try_id:
        inc ecx
        jmp check_id
      store:
        mov [ebp+ecx*8-0x38],eax
        mov [ebp+ecx*8-0x34],edx
        inc dword ptr [ebp-0x10]
      added:
        ret
      valid_device:
        mov edx,[edi+0x26cbf4]
        test edx,edx
        jz invalid
        cmp eax,[edx+4]
        jae invalid
        mov ecx,[edx]
        test ecx,ecx
        jz invalid
        mov ecx,[ecx+eax*4]
        test ecx,ecx
        jz invalid
        cmp [ecx+4],eax
        jne invalid
        mov edx,[ecx+0x28]
        test edx,edx
        jz invalid
        cmp ecx,[edx+0x4ec]
        je invalid
        lea eax,[edi+0x401228]
      ancestry:
        cmp edx,eax
        je valid_class
        mov edx,[edx+0x2c]
        test edx,edx
        jnz ancestry
      invalid:
        xor ecx,ecx
        ret
      valid_class:
        ret
      release_ids:
        test dword ptr [ecx+0x20],0x800002
        jnz returned
        push esi
        push ebx
        mov esi,ecx
        xor ebx,ebx
      one:
        cmp ebx,[ebp-0x10]
        jae released
        mov eax,[esi]
        cmp esi,[ebp-0x18]
        je flush
        lea ecx,[edi+0x1a530]
        cmp [eax+0x98],ecx
        je later
      flush:
        mov ecx,esi
        push dword ptr [ebp+ebx*8-0x34]
        push dword ptr [ebp+ebx*8-0x38]
        call dword ptr [eax+0x94]
      later:
        inc ebx
        jmp one
      released:
        pop ebx
        pop esi
      returned:
        ret
      pc:
        mov edi,[esp]
        sub edi,base_anchor-{b}
        ret
    """,0x59e940)
