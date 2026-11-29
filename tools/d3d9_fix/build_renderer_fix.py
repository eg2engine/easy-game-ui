"""Build a version-locked, relocation-safe ReadPixels device-loss fix.

Never changes the source client. Only DEVICELOST / DEVICENOTRESET readback
failures are recoverable; all other HRESULTs retain the original fatal path.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct

import capstone
import pefile
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

BASELINE = '8bc77f4daf5bae237b1a6664a0a8748662aab3efd20029017bbcd3e0e0afb18a'
HOOKS = {
    0x100a0: bytes.fromhex('55 8b ec 6a ff'),
    0x100e0: bytes.fromhex('85 c0 7d 38 8d 75 c8'),
    0x1012b: bytes.fromhex('85 c0 7d 38 8d 75 c8'),
    0x101a9: bytes.fromhex('85 c0 7d 38 8d 75 c8'),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def align(n, by):
    return (n + by - 1) // by * by


def build(source, output, report):
    original = source.read_bytes()
    if digest(original) != BASELINE:
        raise ValueError('Source renderer is a different build; refusing to patch')
    if output.exists() or report.exists():
        raise ValueError('Refusing to overwrite existing output or report')
    pe = pefile.PE(data=original)
    assert pe.FILE_HEADER.Machine == 0x14c
    assert not pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
    assert pe.get_overlay_data_start_offset() is None
    for rva, expected in HOOKS.items():
        assert pe.get_data(rva, len(expected)) == expected, hex(rva)
    base = pe.OPTIONAL_HEADER.ImageBase
    last = pe.sections[-1]
    section_rva = align(last.VirtualAddress + max(last.Misc_VirtualSize, last.SizeOfRawData), pe.OPTIONAL_HEADER.SectionAlignment)
    section_offset = align(len(original), pe.OPTIONAL_HEADER.FileAlignment)
    header_offset = last.get_file_offset() + 40
    assert header_offset + 40 <= min(s.PointerToRawData for s in pe.sections)
    assert original[header_offset:header_offset + 40] == bytes(40)
    assembler = Ks(KS_ARCH_X86, KS_MODE_32)
    payload = bytearray()
    entries = {}
    assembly = {}

    def emit(name, text):
        while len(payload) % 16:
            payload.append(0xcc)
        address = base + section_rva + len(payload)
        encoded, _ = assembler.asm(text, address)
        payload.extend(encoded)
        entries[name] = address - base
        assembly[name] = text
        return address

    # EAX = viewport, EDX = FColor*. Void ReadPixels cannot signal failure;
    # initialize a requested image to opaque black instead of leaving garbage.
    zero = emit('zero_pixels', '''
        pushfd
        pushad
        test eax, eax
        jz done
        test edx, edx
        jz done
        mov ecx, dword ptr [eax + 0x9c]
        test ecx, ecx
        jle done
        mov eax, dword ptr [eax + 0xa0]
        test eax, eax
        jle done
        imul ecx, eax
        jo done
        mov edi, edx
        mov eax, 0xff000000
        cld
        rep stosd
    done:
        popad
        popfd
        ret
    ''')
    emit('entry', f'''
        push ecx
        mov eax, dword ptr [ecx + 0x4748]
        test eax, eax
        jz no_device
        mov edx, dword ptr [eax]
        push eax
        call dword ptr [edx + 0x0c]
        pop ecx
        cmp eax, 0x88760868
        je unavailable
        cmp eax, 0x88760869
        je unavailable
        push ebp
        mov ebp, esp
        push -1
        jmp {base + 0x100a5}
    no_device:
        pop ecx
    unavailable:
        mov eax, dword ptr [esp + 4]
        mov edx, dword ptr [esp + 8]
        call {zero}
        ret 0x0c
    ''')
    for name, success, fatal, cleanup in (
        ('backbuffer', 0x1011c, 0x100e7, 0x1022b),
        ('description', 0x10167, 0x10132, 0x10220),
        ('lockrect', 0x101e5, 0x101b0, 0x10220),
    ):
        emit(name, f'''
            test eax, eax
            jns {base + success}
            cmp eax, 0x88760868
            je unavailable
            cmp eax, 0x88760869
            je unavailable
            lea esi, [ebp - 0x38]
            jmp {base + fatal}
        unavailable:
            mov eax, dword ptr [ebp + 8]
            mov edx, dword ptr [ebp + 0x0c]
            call {zero}
            jmp {base + cleanup}
        ''')

    patched = bytearray(original)
    changes = []
    for (rva, expected), name in zip(HOOKS.items(), ('entry', 'backbuffer', 'description', 'lockrect')):
        jump = b'\xe9' + struct.pack('<i', entries[name] - (rva + 5))
        replacement = jump + b'\x90' * (len(expected) - 5)
        off = pe.get_offset_from_rva(rva)
        patched[off:off + len(expected)] = replacement
        changes.append(dict(rva=hex(rva), offset=hex(off), before=expected.hex(), after=replacement.hex(), stub_rva=hex(entries[name])))
    raw_size = align(len(payload), pe.OPTIONAL_HEADER.FileAlignment)
    header = struct.pack('<8sIIIIIIHHI', b'.bugfix\0', len(payload), section_rva,
                         raw_size, section_offset, 0, 0, 0, 0, 0x60000020)
    patched[header_offset:header_offset + 40] = header
    struct.pack_into('<H', patched, pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'), pe.FILE_HEADER.NumberOfSections + 1)
    struct.pack_into('<I', patched, pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfImage'), align(section_rva + len(payload), pe.OPTIONAL_HEADER.SectionAlignment))
    struct.pack_into('<I', patched, pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfCode'), pe.OPTIONAL_HEADER.SizeOfCode + raw_size)
    patched.extend(bytes(section_offset - len(patched)))
    patched.extend(payload)
    patched.extend(bytes(raw_size - len(payload)))
    newpe = pefile.PE(data=patched)
    checksum = newpe.generate_checksum()
    struct.pack_into('<I', patched, newpe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'), checksum)
    newpe = pefile.PE(data=patched)
    assert newpe.verify_checksum()
    assert newpe.OPTIONAL_HEADER.SizeOfImage > pe.OPTIONAL_HEADER.SizeOfImage
    assert [(e.name, e.address) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols] == [(e.name, e.address) for e in newpe.DIRECTORY_ENTRY_EXPORT.symbols]
    assert [(b.struct.VirtualAddress, b.struct.SizeOfBlock, [(e.type, e.rva) for e in b.entries]) for b in pe.DIRECTORY_ENTRY_BASERELOC] == [(b.struct.VirtualAddress, b.struct.SizeOfBlock, [(e.type, e.rva) for e in b.entries]) for b in newpe.DIRECTORY_ENTRY_BASERELOC]
    # Every new branch/call is relative. No appended absolute addresses need new relocations.
    cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    cs.detail = True
    for i in cs.disasm(bytes(payload), base + section_rva):
        for op in i.operands:
            if op.type == capstone.x86.X86_OP_MEM:
                assert op.mem.base != 0 or op.mem.index != 0, (hex(i.address), i.op_str)
    allowed = [(pe.get_offset_from_rva(r), pe.get_offset_from_rva(r) + len(x)) for r, x in HOOKS.items()]
    for start, size in [(header_offset, 40), (pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'), 2), (pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfImage'), 4), (pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfCode'), 4), (pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'), 4)]:
        allowed.append((start, start + size))
    assert all(any(a <= i < b for a, b in allowed) for i, (a, b) in enumerate(zip(original, patched)) if a != b)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(patched)
    assert source.read_bytes() == original
    data = dict(source=str(source), source_sha256=digest(original), output=str(output), output_sha256=digest(patched), source_size=len(original), output_size=len(patched), hooks=changes, added_section=dict(rva=hex(section_rva), size=len(payload), permissions='read/execute'), entries={k:hex(v) for k,v in entries.items()}, checksum=hex(checksum), verification=dict(exports_unchanged=True, old_relocations_unchanged=True, original_client_unchanged=True, original_code_changes_limited_to_four_hooks=True, appended_code_position_independent=True), assembly=assembly)
    report.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k:data[k] for k in ('source_sha256','output_sha256','source_size','output_size','verification')}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    build(args.source, args.output, args.report)
