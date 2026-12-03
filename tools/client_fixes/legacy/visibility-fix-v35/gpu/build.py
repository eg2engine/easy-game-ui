"""V3.5 skin stream pool retirement, on top of the exact released V3.4 Engine."""
from pathlib import Path
import hashlib, struct
import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

WORK=Path(__file__).resolve().parent
ROOT=WORK.parents[2]
BASE=ROOT/'更新文件/V3.4-地图区域加载与释放修复测试版/Bin/Engine.dll'
SHA256='9a506ac6d0fac2209fd2c62fedd1cc1046a78c4fe168df9160038ef6ed677fba'
SITE=0x183ad0
CODE=0x59e400
HEAD=0x536134
OBJECTS_IAT=0x26cbf4
RENDER_DEVICE_CLASS=0x401228

def build():
    image=bytearray(BASE.read_bytes())
    assert hashlib.sha256(image).hexdigest()==SHA256
    p=pefile.PE(data=image)
    assert p.verify_checksum()
    b=p.OPTIONAL_HEADER.ImageBase
    assert p.get_section_by_rva(CODE).Name.startswith(b'.mapfix')
    # Enter after the original native exception frame and head load. The original
    # epilogue owns the saved registers and releases the frame as before.
    # EDI will hold the module base without adding an absolute relocation.
    source=f"""
      test esi,esi
      jz finish
      mark:
        push 0
        mov ecx,esi
        call {b+0x183860}
        cmp dword ptr [esi+0x20],0
        jle eligible
        dec dword ptr [esi+0x20]
        jnz mark_next
      eligible:
        mov ebx,1
      mark_next:
        mov esi,[esi+0x1c]
        test esi,esi
        jnz mark
        test ebx,ebx
        jz finish
        call image_base
      after_base:
        mov eax,[ebp+8]
        test eax,eax
        jz current
        mov eax,[eax+0x84]
      current:
        push eax
        xor ebx,ebx
      next_object:
        mov edx,[edi+{OBJECTS_IAT}]
        test edx,edx
        jz devices_done
        cmp ebx,[edx+4]
        jge devices_done
        mov edx,[edx]
        test edx,edx
        jz devices_done
        mov ecx,[edx+ebx*4]
        test ecx,ecx
        jz advance
        cmp [ecx+4],ebx
        jne advance
        test dword ptr [ecx+0x20],0x800002
        jnz advance
        mov edx,[ecx+0x28]
        test edx,edx
        jz advance
        cmp ecx,[edx+0x4ec]
        je advance
        lea eax,[edi+{RENDER_DEVICE_CLASS}]
      ancestry:
        cmp edx,eax
        je device
        mov edx,[edx+0x2c]
        test edx,edx
        jnz ancestry
      advance:
        inc ebx
        jmp next_object
      device:
        push ecx
        mov esi,[edi+{HEAD}]
      next_entry:
        test esi,esi
        jz device_done
        cmp dword ptr [esi+0x20],0
        jg advance_entry
        mov ecx,[esp]
        cmp ecx,[esp+4]
        je flush
        mov eax,[ecx]
        push dword ptr [esi+8]
        push dword ptr [esi+4]
        call dword ptr [eax+0x98]
        test eax,eax
        jz advance_entry
      flush:
        mov ecx,[esp]
        mov eax,[ecx]
        push dword ptr [esi+8]
        push dword ptr [esi+4]
        call dword ptr [eax+0x94]
      advance_entry:
        mov esi,[esi+0x1c]
        jmp next_entry
      device_done:
        add esp,4
        jmp advance
      devices_done:
        add esp,4
        lea ebx,[edi+{HEAD}]
      release:
        mov esi,[ebx]
        test esi,esi
        jz finish
        cmp dword ptr [esi+0x20],0
        jle free_entry
        lea ebx,[esi+0x1c]
        jmp release
      free_entry:
        mov eax,[esi+0x1c]
        mov [ebx],eax
        mov dword ptr [esi+0x1c],0
        push 1
        mov ecx,esi
        call {b+0x183960}
        jmp release
      finish:
        jmp {b+0x183b40}
      image_base:
        mov edi,[esp]
        sub edi,after_base - {b}
        ret
    """
    asm=Ks(KS_ARCH_X86,KS_MODE_32)
    blob=bytes(asm.asm(source,addr=b+CODE)[0])
    assert len(blob)<0x380
    def replace(r,old,new):
        offset=p.get_offset_from_rva(r)
        assert len(old)==len(new) and image[offset:offset+len(old)]==old
        image[offset:offset+len(new)]=new
    replace(SITE,bytes.fromhex('85f6746c6a00'),b'\xe9'+struct.pack('<i',CODE-SITE-5)+b'\x90')
    replace(CODE,bytes(len(blob)),blob)
    from shadow import apply as apply_shadow
    apply_shadow(p,replace)
    check=p.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum')
    struct.pack_into('<I',image,check,pefile.PE(data=image,fast_load=True).generate_checksum())
    final=pefile.PE(data=image)
    assert final.verify_checksum()
    assert final.OPTIONAL_HEADER.SizeOfImage==p.OPTIONAL_HEADER.SizeOfImage
    # All original absolute fixups still designate exactly the original bytes.
    for block in p.DIRECTORY_ENTRY_BASERELOC:
        for ent in block.entries:
            if ent.type:assert p.get_data(ent.rva,4)==final.get_data(ent.rva,4)
    output=WORK/'Bin/Engine.dll'
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(image)
    print('Engine.dll',len(image),hashlib.sha256(image).hexdigest(),'code bytes',len(blob))
if __name__=='__main__':build()
