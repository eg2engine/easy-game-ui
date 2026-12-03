"""Bound resolver ownership for both native callers and the asynchronous worker."""
import hashlib
import struct
import subprocess
import tempfile
from pathlib import Path

import pefile

from audio import align, transform
from network import IPDRV_HASH, network


SOCKET_STAGE = "8014057382f16178bb62fb5793ae3f4ae16ceb8dcd5fa8d103e150d4214382af"


def make_registry(source, compiler, linker):
    with tempfile.TemporaryDirectory(dir=".") as temp:
        work = Path(temp).resolve()
        subprocess.run([str(compiler), "/nologo", "/c", "/O2", "/Oi", "/GS-", "/Zl",
                        "/Gy-", "/GR-", "/Focore.obj", str(source.resolve())], cwd=work, check=True)
        subprocess.run([str(linker), "/nologo", "/dll", "/noentry", "/nodefaultlib", "/incremental:no",
                        "/fixed:no", "/dynamicbase:no", "/manifest:no", "/machine:x86", "/out:core.dll",
                        "/export:DnsRegistry=_DnsRegistry@12", "core.obj"], cwd=work, check=True)
        pe = pefile.PE(data=(work / "core.dll").read_bytes())
        assert not pe.OPTIONAL_HEADER.DATA_DIRECTORY[1].Size and not pe.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size
        text = next(s for s in pe.sections if s.Name.startswith(b".text"))
        entry = next(e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name == b"DnsRegistry")
        return text.get_data()[:text.Misc_VirtualSize], entry - text.VirtualAddress


def append_state(raw):
    pe = pefile.PE(data=raw)
    opt = pe.OPTIONAL_HEADER
    last = pe.sections[-1]
    va = align(last.VirtualAddress + max(last.SizeOfRawData, last.Misc_VirtualSize), opt.SectionAlignment)
    assert va == 0x41000
    state = bytearray(0x500)
    module = b"KERNEL32.dll\0"
    state.extend(module)
    names = []
    for name in (b"AcquireSRWLockExclusive", b"ReleaseSRWLockExclusive"):
        if len(state) % 2:
            state.append(0)
        names.append(va + len(state))
        state.extend(b"\0\0" + name + b"\0")
    state.extend(bytes(align(len(state), 4) - len(state)))
    lookup = len(state)
    state.extend(struct.pack("<III", *names, 0))
    for index, name in enumerate(names):
        struct.pack_into("<I", state, 4 * (index + 1), name)
    desc = len(state)
    old = opt.DATA_DIRECTORY[1]
    for entry in pe.DIRECTORY_ENTRY_IMPORT:
        state.extend(entry.struct.__pack__())
    state.extend(struct.pack("<IIIII", va + lookup, 0, 0, va + 0x500, va + 4))
    state.extend(bytes(20))
    result = bytearray(raw)
    disk = align(len(result), opt.FileAlignment)
    length = align(len(state), opt.FileAlignment)
    result.extend(bytes(disk - len(result)) + state + bytes(length - len(state)))
    header = last.get_file_offset() + 40
    assert header + 80 <= opt.SizeOfHeaders and not any(result[header:header+80])
    result[header:header+40] = struct.pack("<8sIIIIIIHHI", b".kxquery", len(state), va, length, disk,
                                           0, 0, 0, 0, 0xc0000040)
    struct.pack_into("<H", result, pe.FILE_HEADER.get_field_absolute_offset("NumberOfSections"),
                     pe.FILE_HEADER.NumberOfSections + 1)
    struct.pack_into("<I", result, opt.get_field_absolute_offset("SizeOfInitializedData"),
                     opt.SizeOfInitializedData + length)
    code_va = align(va + len(state), opt.SectionAlignment)
    struct.pack_into("<I", result, opt.get_field_absolute_offset("SizeOfImage"), code_va)
    struct.pack_into("<II", result, old.get_file_offset(), va + desc, len(state)-desc)
    return bytes(result), code_va


def dns_hooks(registry):
    def op(action, value):
        return f"push {value}; push {action}; push edx; call {registry:#x}; "

    def detach(member, action=2):
        return "pushad; xor ebx,ebx; xchg " + member + ",ebx; LOAD_BASE\n" + op(action, "ebx") + "popad; "

    hooks = [
        ("Initialize resolver slot on construction", 0x45dd, "899e28040000",
         "mov [esi+0x430],ebx; mov [esi+0x428],ebx; jmp 0x45e3"),
        ("Track only the two resolver owners when launching their worker", 0x17df, "8d4604506a00",
         f"""
            LOAD_BASE
            mov ecx,[esp+8]
            sub ecx,edx
            cmp ecx,0x7991
            je managed
            cmp ecx,0x6a8b
            jne original
         managed:
            push edx
            {op(0, "esi")}
            pop edx
            test eax,eax
            jz no_record
            lea eax,[esi+4]
            lea ecx,[esp+0xc]
            push ecx
            push 0
            push esi
            lea ecx,[edx+managed_worker]
            push ecx
            jmp 0x17eb
         original:
            lea eax,[esi+4]
            push eax
            push 0
            jmp 0x17e5
         no_record:
            push esi
            mov ecx,[edx+0x1d1e8]
            mov ecx,[ecx]
            mov eax,[ecx]
            call dword ptr [eax+8]
            pop edi
            xor eax,eax
            pop esi
            ret 4
         managed_worker:
            push ebx
            mov ebx,[esp+8]
            push ebx
            call 0x17d10
            push eax
            call worker_pc
         worker_pc:
            pop edx
            sub edx,worker_pc
            {op(2,"ebx")}
            pop eax
            pop ebx
            ret 4
         """),
        ("Publish the thread ID only while the resolver is still active", 0x17fb, "8bf885ff7518",
         f"""
            mov edi,eax
            LOAD_BASE
            mov ecx,[esp+8]
            sub ecx,edx
            cmp ecx,0x7991
            je check_managed
            cmp ecx,0x6a8b
            jne original
         check_managed:
            push edx
            {op(3, "esi")}
            pop edx
            test eax,eax
            jz original
            test edi,edi
            jz no_worker
            mov ecx,[esp+0xc]
            mov eax,1
            lock cmpxchg [esi+4],ecx
            jmp 0x1819
         no_worker:
            push edx
            {op(2,"esi")}
            pop edx
            push edx
            {op(2,"esi")}
            pop edx
            push 0x81
            lea eax,[edx+0x1dd80]
            push eax
            lea eax,[edx+0x1dd78]
            push eax
            call dword ptr [edx+0x1d1fc]
            add esp,12
            pop edi
            xor eax,eax
            pop esi
            ret 4
         original:
            test edi,edi
            jnz 0x1819
            jmp 0x1801
         """),
        ("Release the previous Actor request before its next resolve", 0x7935, "6800040000",
         detach("[edi+0x430]") + "push 0x400; jmp 0x793a"),
        ("Release the previous TCP request before its next resolve", 0x6a34, "6800040000",
         detach("[ecx+0x34]") + "push 0x400; jmp 0x6a39"),
        ("Release the Actor's request on Destroy", 0x5eef, "8b8624040000",
         detach("[esi+0x430]") + "mov eax,[esi+0x424]; jmp 0x5ef5"),
        ("Release the Actor's request during final destruction", 0x5d93, "c744241000000000",
         detach("[esi+0x430]") + "mov dword ptr [esp+0x10],0; jmp 0x5d9b"),
        ("Release the TCP link's request during final destruction", 0x4dfc, "c745fc00000000",
         detach("[esi+0x34]") + "mov dword ptr [ebp-4],0; jmp 0x4e03"),
        ("Finish the Actor's failed request before its script callback", 0x77a6, "8b166a006a00",
         detach("[esi+0x430]", 4) + "mov edx,[esi]; push 0; push 0; jmp 0x77ac"),
        ("Preserve a new request started by the failure callback", 0x77b4, "e990000000", "jmp 0x7869"),
        ("Finish the Actor's request before its success callback", 0x7838, "33c951894de4",
         detach("[esi+0x430]", 4) + "xor ecx,ecx; push ecx; mov [ebp-0x1c],ecx; jmp 0x783e"),
        ("Preserve a new request started by the success callback", 0x7844, "e847feffff",
         "call 0x7690; jmp 0x7869"),
        ("Release failed TCP results on the existing Poll path", 0x6718, "8b098b11508b4208ffd0",
         detach("[esi+0x34]", 4) + "jmp 0x6722"),
        ("Release completed TCP results on the existing Poll path", 0x6746, "8b4634508b4208ffd0",
         detach("[esi+0x34]", 4) + "jmp 0x674f"),
    ]
    for site, old, member, end, assignment in (
        (0x86d4,"8b5734895634","0x34",0x86da,False),(0x8766,"8b5734895634","0x34",0x876c,True),
        (0x88de,"8b8730040000898630040000","0x430",0x88ea,False),
        (0x8968,"8b8730040000898630040000","0x430",0x8974,True),
    ):
        assign = f"mov ecx,[esi+{member}]; push ecx;" if assignment else ""
        drop = ("pop ecx; call copy_pc; copy_pc:pop edx; sub edx,copy_pc; " + op(2,"ecx")) if assignment else ""
        hooks.append(("Retain the independent owner of a copied pending result", site, old,
                      f"cmp esi,edi; je done; pushad; {assign} mov ebx,[edi+{member}]; "
                      + "LOAD_BASE\n" + op(1,"ebx") + f"mov [esi+{member}],ebx; {drop} popad; done: jmp {end:#x}"))
    return hooks


def network_dns(raw, source, compiler, linker):
    if hashlib.sha256(raw).hexdigest() == IPDRV_HASH:
        raw, _ = network(raw)
    if hashlib.sha256(raw).hexdigest() != SOCKET_STAGE:
        raise ValueError("Unexpected IpDrv input")
    blob, entry = make_registry(source, compiler, linker)
    prepared, code = append_state(raw)
    return transform(prepared, hashlib.sha256(prepared).hexdigest(),
                     dns_hooks(code + entry), blob + bytes(align(len(blob), 8) - len(blob)), b".kxres")
