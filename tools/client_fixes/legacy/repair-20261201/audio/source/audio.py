"""Bound ownership fixes for the installed OpenAL driver, entirely in its own PE."""
import hashlib
import struct

from keystone import KS_ARCH_X86, KS_MODE_32, Ks
import pefile


AUDIO_HASH = "269e8cfec4707ea10e3237c92e51e2414798bc56fc68eea5b61e505ed9706bb9"


def align(n, boundary):
    return (n + boundary - 1) & -boundary


def transform(raw, expected, hooks, support=b"", section_name=b".kxown"):
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Installed module does not match the bound input")
    pe = pefile.PE(data=raw)
    opt = pe.OPTIONAL_HEADER
    last = pe.sections[-1]
    header = last.get_file_offset() + 40
    assert header + 40 <= opt.SizeOfHeaders and not any(raw[header:header + 40])
    assert last.PointerToRawData + last.SizeOfRawData == len(raw) and not opt.DATA_DIRECTORY[4].Size
    start = align(last.VirtualAddress + max(last.SizeOfRawData, last.Misc_VirtualSize), opt.SectionAlignment)
    assembler = Ks(KS_ARCH_X86, KS_MODE_32)
    relocs = {entry.rva for block in pe.DIRECTORY_ENTRY_BASERELOC for entry in block.entries if entry.type}
    result, body, sites = bytearray(raw), bytearray(support), []
    for label, site, old_hex, asm in hooks:
        old = bytes.fromhex(old_hex)
        assert len(old) >= 5 and pe.get_data(site, len(old)) == old, label
        assert not any(site - 3 <= r < site + len(old) for r in relocs), label
        entry = start + len(body)
        # LOAD_BASE uses CALL/POP and no absolute image addresses or new relocations.
        load_base = "call load_base_pc\nload_base_pc: pop edx\nsub edx,load_base_pc"
        if "LOAD_BASE" in asm:
            asm = asm.replace("LOAD_BASE", load_base)
        chunk = assembler.asm(asm, entry, as_bytes=True)[0]
        body.extend(chunk)
        body.extend(b"\xcc" * (align(len(body), 8) - len(body)))
        offset = pe.get_offset_from_rva(site)
        jump = b"\xe9" + struct.pack("<i", entry - site - 5)
        result[offset:offset + len(old)] = jump.ljust(len(old), b"\x90")
        sites.append(dict(label=label, rva=hex(site), old=old_hex, target=hex(entry)))
    disk = align(len(result), opt.FileAlignment)
    length = align(len(body), opt.FileAlignment)
    result.extend(bytes(disk - len(result)) + body + bytes(length - len(body)))
    result[header:header + 40] = struct.pack("<8sIIIIIIHHI", section_name, len(body), start,
                                             length, disk, 0, 0, 0, 0, 0x60000020)
    struct.pack_into("<H", result, pe.FILE_HEADER.get_field_absolute_offset("NumberOfSections"),
                     pe.FILE_HEADER.NumberOfSections + 1)
    struct.pack_into("<I", result, opt.get_field_absolute_offset("SizeOfCode"), opt.SizeOfCode + length)
    struct.pack_into("<I", result, opt.get_field_absolute_offset("SizeOfImage"),
                     align(start + len(body), opt.SectionAlignment))
    field = opt.get_field_absolute_offset("CheckSum")
    struct.pack_into("<I", result, field, 0)
    struct.pack_into("<I", result, field, pefile.PE(data=result).generate_checksum())
    return bytes(result), sites


def audio(raw, extra_hooks=()):
    hooks = [
        ("Free caller-owned prefetch after stream creation failed", 0x7472, "8b550c8b5a34", """
            push dword ptr [ebp-0x1c]
            call 0x1240
            add esp,4
            xor eax,eax
            mov edx,[ebp+0xc]
            mov ebx,[edx+0x34]
            jmp 0x7478
        """),
        ("Close caller-owned file if ov_open rejected it", 0x2ffb, "83c41085c07ccb", """
            LOAD_BASE
            add esp,0x10
            test eax,eax
            jns 0x3002
            xor eax,eax
            xchg [esi+0x14],eax
            test eax,eax
            jz 0x2fcd
            push eax
            call dword ptr [edx+0xb384]
            add esp,4
            jmp 0x2fcd
        """),
        ("Initialize the unregistered WAV buffer handle", 0x78c6, "8d4de8516a01", """
            mov dword ptr [ebp-0x18],0
            lea ecx,[ebp-0x18]
            push ecx
            push 1
            jmp 0x78cc
        """),
        ("Delete a generated WAV buffer when upload failed", 0x7929, "85c08b82a00000008bce", """
            LOAD_BASE
            test eax,eax
            jz success
            cmp dword ptr [ebp-0x18],0
            je failure
            lea eax,[ebp-0x18]
            push eax
            push 1
            call dword ptr [edx+0x17384]
            add esp,8
        failure:
            mov edx,[esi]
            mov eax,[edx+0xa0]
            mov ecx,esi
            jmp 0x7846
        success:
            mov edx,[esi]
            mov eax,[edx+0xa0]
            mov ecx,esi
            jmp 0x7939
        """),
        ("Release device and driver after context creation failed", 0x54de, "895dfc3bc37514", """
            LOAD_BASE
            mov [ebp-4],ebx
            cmp eax,ebx
            jne 0x54f9
            push edx
            xor ecx,ecx
            xchg [edi+0xcc],ecx
            push ecx
            call dword ptr [edx+0x17350]
            add esp,4
            pop edx
            xor ecx,ecx
            xchg [edi+0xd4],ecx
            test ecx,ecx
            jz 0x54e5
            push ecx
            call dword ptr [edx+0xb224]
            add esp,4
            jmp 0x54e5
        """),
    ]
    return transform(raw, AUDIO_HASH, hooks + list(extra_hooks))
