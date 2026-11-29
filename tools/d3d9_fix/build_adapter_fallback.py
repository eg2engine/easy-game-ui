"""Add bounded adapter fallback to the exact V1 renderer; never touch a client.

The first GetDeviceCaps call stays in its original position. On failure, query
each other adapter once, within both the D3D object and cached identity list.
Commit the runtime ordinal only after success. Never rebind an existing device.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct

import capstone
import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

SOURCE_SHA256 = '485c12d2dbef87a651824d957ef16e9c34bae170a817a71ca1057c32628c5d4d'
ORIGINAL_SHA256 = '8bc77f4daf5bae237b1a6664a0a8748662aab3efd20029017bbcd3e0e0afb18a'
HOOK_RVA = 0x11767
HOOK_BYTES = bytes.fromhex('ff d0 85 c0 7d 18')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build(source: Path, output: Path, manifest: Path):
    raw = source.read_bytes()
    if sha(raw) != SOURCE_SHA256:
        raise ValueError('V1 input hash mismatch; refusing another renderer build')
    if output.exists() or manifest.exists():
        raise ValueError('Refusing to overwrite existing output')
    pe = pefile.PE(data=raw)
    assert pe.FILE_HEADER.Machine == 0x14c
    assert pe.get_data(HOOK_RVA, len(HOOK_BYTES)) == HOOK_BYTES
    section = pe.sections[-1]
    assert section.Name.rstrip(b'\0') == b'.bugfix'
    assert section.Characteristics == 0x60000020
    assert section.Misc_VirtualSize == 254
    assert not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
    stub_offset = (section.Misc_VirtualSize + 15) // 16 * 16
    stub_rva = section.VirtualAddress + stub_offset
    base = pe.OPTIONAL_HEADER.ImageBase
    text = f'''
        call eax
        test eax, eax
        jns {base + 0x11785}
        cmp dword ptr [ebx + 0x4748], 0
        jne {base + 0x1176d}
        push esi
        push edi
        sub esp, 8
        mov dword ptr [esp], eax
        mov esi, dword ptr [ebx + 0x471c]
        mov eax, dword ptr [ebx + 0x4744]
        mov ecx, dword ptr [eax]
        push eax
        call dword ptr [ecx + 0x10]
        mov ecx, dword ptr [ebx + 0x4714]
        test ecx, ecx
        jle exhausted
        cmp eax, ecx
        jbe count_ready
        mov eax, ecx
    count_ready:
        mov dword ptr [esp + 4], eax
        xor edi, edi
    next_adapter:
        cmp edi, dword ptr [esp + 4]
        jae exhausted
        cmp edi, esi
        je advance
        lea edx, [ebx + 0x4164]
        mov eax, dword ptr [ebx + 0x4744]
        mov ecx, dword ptr [eax]
        push edx
        push 1
        push edi
        push eax
        call dword ptr [ecx + 0x38]
        test eax, eax
        jns found
    advance:
        inc edi
        jmp next_adapter
    found:
        mov dword ptr [ebx + 0x471c], edi
        jmp finish
    exhausted:
        mov eax, dword ptr [esp]
    finish:
        add esp, 8
        pop edi
        pop esi
        test eax, eax
        jns {base + 0x11785}
        jmp {base + 0x1176d}
    '''
    code = bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm(text, base + stub_rva)[0])
    assert stub_offset + len(code) <= section.SizeOfRawData, 'Do not grow outside V1 section'
    at = section.PointerToRawData + stub_offset
    assert raw[at:at + len(code)] == bytes(len(code))
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    cs.detail = True
    instructions = list(cs.disasm(code, base + stub_rva))
    assert sum(len(i.bytes) for i in instructions) == len(code)
    for i in instructions:
        for operand in i.operands:
            if operand.type == capstone.x86.X86_OP_MEM:
                assert operand.mem.base or operand.mem.index, 'No new absolute memory references'
            elif operand.type == capstone.x86.X86_OP_IMM and base <= operand.imm < base + pe.OPTIONAL_HEADER.SizeOfImage:
                assert i.mnemonic.startswith(('j', 'call')), 'No new absolute code pointers'
    patched = bytearray(raw)
    hook_offset = pe.get_offset_from_rva(HOOK_RVA)
    hook = b'\xe9' + struct.pack('<i', stub_rva - HOOK_RVA - 5) + b'\x90'
    patched[hook_offset:hook_offset+6] = hook
    patched[at:at + len(code)] = code
    size_at = section.get_field_absolute_offset('Misc_VirtualSize')
    struct.pack_into('<I', patched, size_at, stub_offset + len(code))
    checksum_at = pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum')
    newpe = pefile.PE(data=patched)
    struct.pack_into('<I', patched, checksum_at, newpe.generate_checksum())
    newpe = pefile.PE(data=patched)
    assert newpe.verify_checksum()
    assert len(patched) == len(raw)
    assert pe.OPTIONAL_HEADER.SizeOfImage == newpe.OPTIONAL_HEADER.SizeOfImage
    assert [(e.address,e.name,e.ordinal) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols] == [(e.address,e.name,e.ordinal) for e in newpe.DIRECTORY_ENTRY_EXPORT.symbols]
    for index in (1,2,5,12):
        a,b = pe.OPTIONAL_HEADER.DATA_DIRECTORY[index], newpe.OPTIONAL_HEADER.DATA_DIRECTORY[index]
        assert (a.VirtualAddress,a.Size) == (b.VirtualAddress,b.Size)
        assert pe.get_data(a.VirtualAddress,a.Size) == newpe.get_data(b.VirtualAddress,b.Size)
    allowed = [(hook_offset,hook_offset+6),(at,at+len(code)),(size_at,size_at+4),(checksum_at,checksum_at+4)]
    assert all(any(a<=idx<b for a,b in allowed) for idx,(x,y) in enumerate(zip(raw,patched)) if x!=y)
    # V1's four hooks and all 254 bytes of V1 payload stay byte-identical.
    for rva,length in ((0x100a0,5),(0x100e0,7),(0x1012b,7),(0x101a9,7),(section.VirtualAddress,254)):
        assert pe.get_data(rva,length) == newpe.get_data(rva,length)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(patched)
    assert source.read_bytes() == raw
    result = dict(version='V2',source=str(source),source_sha256=sha(raw),original_renderer_sha256=ORIGINAL_SHA256,
                  output=str(output),output_sha256=sha(patched),size=len(patched),hook_rva=hex(HOOK_RVA),
                  hook_original=HOOK_BYTES.hex(),hook_updated=hook.hex(),stub_rva=hex(stub_rva),stub_size=len(code),
                  verification=dict(v1_payload_and_hooks_unchanged=True,exports_unchanged=True,imports_unchanged=True,
                                    resources_unchanged=True,relocations_unchanged=True,image_size_unchanged=True,
                                    position_independent_new_code=True,pe_checksum_valid=True),assembly=text,
                  disassembly=[f'{i.address-base:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}' for i in instructions])
    manifest.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('version','output_sha256','size','hook_rva','stub_rva','stub_size','verification')},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True)
    args=parser.parse_args()
    build(args.source,args.output,args.manifest)
