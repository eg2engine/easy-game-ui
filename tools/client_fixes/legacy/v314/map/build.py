from pathlib import Path
import hashlib
import struct
import pefile
from keystone import Ks,KS_ARCH_X86,KS_MODE_32
from capstone import Cs,CS_ARCH_X86,CS_MODE_32

work=Path(__file__).resolve().parent
root=work.parents[2]
source=next((root/'更新文件').glob('V3.13-*/Bin/Engine.dll'))
raw=source.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='a07d7f1449bd0277d41c877ad281619c5dca74288c84f1ef9aa44871fb8d0138'
p=pefile.PE(data=raw)
start=p.OPTIONAL_HEADER.SizeOfImage
assert start==0x5a5000
stamps=start+0x1000
asm=Ks(KS_ARCH_X86,KS_MODE_32)
# Entry is the conditional jump immediately following the ordinary region's
# state comparison. Leave both hot paths branch-only. ESI is a cell offset.
text=f'''
    jl 0xf863a
    je 0xf8846
    pushfd
    pushad
    call pc
pc:
    pop ebx
    sub ebx, pc
    cmp dword ptr [ebx+esi+0x404c14],1001
    jne done
    cmp dword ptr [ebx+esi+0x404c10],0
    jne done
    mov eax,esi
    xor edx,edx
    mov ecx,12
    div ecx
    mov edi,eax
    call dword ptr [ebx+0x26cc9c]
    shr eax,1
    inc eax
    mov edx,[ebx+edi*4+{stamps}]
    test edx,edx
    jnz elapsed
    mov [ebx+edi*4+{stamps}],eax
    jmp done
elapsed:
    sub eax,edx
    and eax,0x7fffffff
    cmp eax,500
    jb done
    mov dword ptr [ebx+edi*4+{stamps}],0
    mov eax,edi
    xor edx,edx
    mov ecx,80
    div ecx
    push edx
    push eax
    call dword ptr [ebx+0x26c8b4]
    add esp,8
    btr dword ptr [ebx+0x5a2020],edi
    jnc cleared
    dec dword ptr [ebx+0x5a2000]
cleared:
    mov dword ptr [ebx+esi+0x404c14],0
    mov dword ptr [ebx+esi+0x404c18],0
    lock inc dword ptr [ebx+0x5a4000]
done:
    popad
    popfd
    jmp 0xf8846
'''
code=bytes(asm.asm(text,start)[0])
decoded=list(Cs(CS_ARCH_X86,CS_MODE_32).disasm(code,start))
assert sum(i.size for i in decoded)==len(code)
pic=next(i for i in decoded if i.mnemonic=='pop' and i.op_str=='ebx')
assert f'sub ebx, {pic.address:#x}' in [i.mnemonic+' '+i.op_str for i in decoded]
site=0xf8634
assert p.get_data(site,6)==bytes.fromhex('0f8d0c020000')
modified=bytearray(raw)
def put(field,value,obj=None):
    struct.pack_into('<I',modified,(obj or p.OPTIONAL_HEADER).get_field_absolute_offset(field),value)
header=p.sections[-1].get_file_offset()+40
assert header+80<=p.OPTIONAL_HEADER.SizeOfHeaders and not any(modified[header:header+80])
assert p.get_overlay_data_start_offset() is None and len(modified)%512==0
struct.pack_into('<8sIIIIIIHHI',modified,header,b'.rgntry',len(code),start,512,len(modified),0,0,0,0,0x60000020)
struct.pack_into('<8sIIIIIIHHI',modified,header+40,b'.rgnclk',80*80*4,stamps,0,0,0,0,0,0,0xc0000080)
modified.extend(code.ljust(512,b'\0'))
struct.pack_into('<H',modified,p.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),len(p.sections)+2)
off=p.get_offset_from_rva(site)
modified[off:off+6]=b'\xe9'+struct.pack('<i',start-site-5)+b'\x90'
put('SizeOfCode',p.OPTIONAL_HEADER.SizeOfCode+512)
put('SizeOfUninitializedData',p.OPTIONAL_HEADER.SizeOfUninitializedData+80*80*4)
put('SizeOfImage',(stamps+80*80*4+4095)&~4095)
put('CheckSum',pefile.PE(data=modified,fast_load=True).generate_checksum())
final=pefile.PE(data=modified);assert final.verify_checksum()
for sec in p.sections:
    a=sec.PointerToRawData
    for index in range(a,a+sec.SizeOfRawData):
        assert raw[index]==modified[index] or off<=index<off+6
assert all(not (site<=e.rva<site+6) for block in p.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type)
(work/'Engine.dll').write_bytes(modified)
print('Engine.dll',hashlib.sha256(modified).hexdigest())
