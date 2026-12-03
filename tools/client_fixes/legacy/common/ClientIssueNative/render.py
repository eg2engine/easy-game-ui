"""Build current-client D3D readback and desktop DC ownership corrections."""

import argparse
import hashlib
import json
from pathlib import Path
import struct

from keystone import KS_ARCH_X86, KS_MODE_32, Ks
import pefile


PINS = {
    'D3D9Drv.dll': 'c837a97e78bf159b1dbae78d485fda81a67b9bcdae6a667407dc58da3e888820',
    'D3DDrv.dll': '4116b865257b7505f4b4598c5542adb61f3aabe606438483afd74f468137e76c',
    'WinDrv.dll': '21958eff6b2037e20d14a0bbc1c1c51f0f19e46381bff35a352ea7fcafce32e6',
}
ASM = Ks(KS_ARCH_X86, KS_MODE_32)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def align(value, boundary):
    return (value + boundary - 1) // boundary * boundary


class PatchImage:
    def __init__(self, name, raw, pin=None):
        assert digest(raw) == (pin or PINS[name]), (name, 'unexpected installed input')
        self.name = name
        self.raw = raw
        self.pe = pefile.PE(data=raw)
        self.output = bytearray(raw)
        self.code = bytearray()
        self.rva = self.pe.OPTIONAL_HEADER.SizeOfImage
        self.imports = {
            symbol.name: symbol.address - self.pe.OPTIONAL_HEADER.ImageBase
            for library in self.pe.DIRECTORY_ENTRY_IMPORT for symbol in library.imports
        }
        self.edits = []
        self.entries = {}
        self.relocations = []

    def emit(self, name, source, suffix=b''):
        self.code += b'\xcc' * (-len(self.code) % 16)
        address = self.rva + len(self.code)
        source = source(address) if callable(source) else source
        encoded, _ = ASM.asm(source, address, as_bytes=True)
        self.code += encoded + suffix
        self.entries[name] = address
        return address

    def hook(self, start, before, target, call=False, displaced_imports=()):
        before = bytes.fromhex(before)
        assert self.pe.get_data(start, len(before)) == before
        displaced = set(displaced_imports)
        for block in self.pe.DIRECTORY_ENTRY_BASERELOC:
            for entry in block.entries:
                if entry.type and start <= entry.rva < start + len(before):
                    assert entry.type == 3 and entry.rva in displaced
                    displaced.remove(entry.rva)
                    offset = entry.struct.get_file_offset()
                    original, = struct.unpack_from('<H', self.raw, offset)
                    struct.pack_into('<H', self.output, offset, original & 0xfff)
                    self.relocations.append((entry.rva, offset))
        assert not displaced
        replacement = (b'\xe8' if call else b'\xe9') + struct.pack('<i', target - start - 5)
        replacement += b'\x90' * (len(before) - len(replacement))
        offset = self.pe.get_offset_from_rva(start)
        self.output[offset:offset + len(before)] = replacement
        self.edits.append(dict(rva=start, offset=offset, before=before.hex(), after=replacement.hex()))

    def finish(self, section_name=b'.kxstb'):
        assert 0 < len(section_name) <= 8
        header = self.pe.sections[-1].get_file_offset() + 40
        options = self.pe.OPTIONAL_HEADER
        assert header + 40 <= options.SizeOfHeaders and not any(self.raw[header:header + 40])
        assert not options.DATA_DIRECTORY[4].Size and self.pe.get_overlay_data_start_offset() is None
        size = align(len(self.code), options.FileAlignment)
        offset = align(len(self.output), options.FileAlignment)
        self.output += bytes(offset - len(self.output)) + self.code + bytes(size - len(self.code))
        struct.pack_into('<8sIIIIIIHHI', self.output, header, section_name, len(self.code),
                         self.rva, size, offset, 0, 0, 0, 0, 0x60000020)
        count_at = self.pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections')
        struct.pack_into('<H', self.output, count_at, self.pe.FILE_HEADER.NumberOfSections + 1)
        fields = {'SizeOfCode': options.SizeOfCode + size,
                  'SizeOfImage': align(self.rva + len(self.code), options.SectionAlignment), 'CheckSum': 0}
        for field, value in fields.items():
            struct.pack_into('<I', self.output, options.get_field_absolute_offset(field), value)
        struct.pack_into('<I', self.output, options.get_field_absolute_offset('CheckSum'),
                         pefile.PE(data=self.output).generate_checksum())
        result = pefile.PE(data=self.output)
        assert result.verify_checksum()
        assert result.get_data(self.rva, len(self.code)) == self.code
        assert [(x.name, x.address) for x in result.DIRECTORY_ENTRY_EXPORT.symbols] == [
            (x.name, x.address) for x in self.pe.DIRECTORY_ENTRY_EXPORT.symbols]
        restored = bytearray(self.output[:len(self.raw)])
        allowed = [(header, 40), (count_at, 2)]
        allowed += [(options.get_field_absolute_offset(name), 4) for name in fields]
        allowed += [(entry['offset'], len(bytes.fromhex(entry['before']))) for entry in self.edits]
        allowed += [(file_offset, 2) for _, file_offset in self.relocations]
        for begin, count in allowed:
            restored[begin:begin + count] = self.raw[begin:begin + count]
        assert restored == self.raw
        return bytes(self.output), dict(before=digest(self.raw), after=digest(self.output),
                                        edits=self.edits, entries=self.entries,
                                        neutralized_relocations=[rva for rva, _ in self.relocations])


def readback(image):
    clear = image.emit('clear_output', '''
        pushfd
        pushad
        test eax,eax
        jz done
        test edx,edx
        jz done
        mov ecx,[eax+0x9c]
        test ecx,ecx
        jle done
        mov eax,[eax+0xa0]
        test eax,eax
        jle done
        imul ecx,eax
        jo done
        mov edi,edx
        mov eax,0xff000000
        cld
        rep stosd
    done:
        popad
        popfd
        ret
    ''')
    entry = image.emit('read_pixels_entry', f'''
        push ecx
        mov eax,[ecx+0x4748]
        test eax,eax
        jz no_device
        mov edx,[eax]
        push eax
        call dword ptr [edx+0xc]
        pop ecx
        cmp eax,0x88760868
        je unavailable
        cmp eax,0x88760869
        je unavailable
        push ebp
        mov ebp,esp
        push -1
        jmp 0x100a5
    no_device:
        pop ecx
    unavailable:
        mov eax,[esp+4]
        mov edx,[esp+8]
        call {clear}
        ret 12
    ''')
    image.hook(0x100a0, '558bec6aff', entry)
    # The last two failure sites already hold a surface. Rejoin before its
    # normal Release, and after the code that would unlock a successful lock.
    for site, release, name in ((0x100e0, 0x1022b, 'get_back_buffer'),
                                (0x1012b, 0x10220, 'get_description'),
                                (0x101a9, 0x10220, 'lock_surface')):
        target = image.emit(name, f'''
            test eax,eax
            jns {site + 0x3c}
            cmp eax,0x88760868
            je unavailable
            cmp eax,0x88760869
            je unavailable
            lea esi,[ebp-0x38]
            jmp {site + 7}
        unavailable:
            mov eax,[ebp+8]
            mov edx,[ebp+12]
            call {clear}
            jmp {release}
        ''')
        image.hook(site, '85c07d388d75c8', target)


def adapters(image):
    startup = image.emit('init_adapter_fallback', '''
        call eax
        test eax,eax
        jns 0x11785
        cmp dword ptr [ebx+0x4748],0
        jne 0x1176d
        push esi
        push edi
        push eax
        mov edi,[ebx+0x4714]
        xor esi,esi
    try_next:
        cmp esi,edi
        jae failed
        cmp esi,[ebx+0x471c]
        je advance
        mov eax,[ebx+0x4744]
        mov edx,[eax]
        lea ecx,[ebx+0x4164]
        push ecx
        push 1
        push esi
        push eax
        call dword ptr [edx+0x38]
        test eax,eax
        jns found
    advance:
        inc esi
        jmp try_next
    found:
        mov [ebx+0x471c],esi
        add esp,4
        pop edi
        pop esi
        jmp 0x11785
    failed:
        pop eax
        pop edi
        pop esi
        jmp 0x1176d
    ''')
    image.hook(0x11767, 'ffd085c07d18', startup)

    # IDirect3D9 instances expose the adapter topology at creation. Take a
    # fresh snapshot on SetRes, without replacing the object owning the live
    # device or changing the ordinal used by that device's original Reset.
    runtime = image.emit('set_res_adapter_snapshot', '''
        pushad
        push 32
        call 0x1f450
        test eax,eax
        jz done
        mov ebx,eax
        mov ecx,[ebx]
        push ebx
        call dword ptr [ecx+0x10]
        mov edi,eax
        sub esp,0x450
        xor esi,esi
    enumerate:
        cmp esi,edi
        jae release
        mov eax,esp
        mov ecx,[ebx]
        push eax
        push 0
        push esi
        push ebx
        call dword ptr [ecx+0x14]
        inc esi
        jmp enumerate
    release:
        add esp,0x450
        mov ecx,[ebx]
        push ebx
        call dword ptr [ecx+8]
    done:
        popad
        xor edi,edi
        mov [ebp-0x10],esp
        jmp 0x1251d
    ''')
    image.hook(0x12518, '33ff8965f0', runtime)


def desktop(image, gamma=False):
    # The gamma caller already pushed the ramp. Caps callers push no arguments.
    iat = image.imports
    get_window = iat[b'GetDesktopWindow']
    get_dc = iat[b'GetDC']
    operation = iat[b'SetDeviceGammaRamp' if gamma else b'GetDeviceCaps']
    release_dc = iat.get(b'ReleaseDC')
    strings = b'USER32.dll\0ReleaseDC\0'

    def body(address):
        anchor = address + 8
        if release_dc is not None:
            prepare = f'mov edi,[ebx+{release_dc - anchor}]'
        else:
            # Resolve ReleaseDC before acquiring any DC, using the loaded USER32.
            # The inline ANSI strings precede the callable body.
            prepare = f'''
                lea eax,[ebx+{address - len(strings) - anchor}]
                push eax
                call dword ptr [ebx+{iat[b'GetModuleHandleA'] - anchor}]
                test eax,eax
                jz failed
                lea edx,[ebx+{address - len(strings) + 11 - anchor}]
                push edx
                push eax
                call dword ptr [ebx+{iat[b'GetProcAddress'] - anchor}]
                test eax,eax
                jz failed
                mov edi,eax
            '''
        argument = 'push dword ptr [esp+20]' if gamma else 'push 12'
        return f'''
            push ebx
            push esi
            push edi
            call here
        here:
            pop ebx
            {prepare}
            call dword ptr [ebx+{get_window - anchor}]
            mov esi,eax
            push esi
            call dword ptr [ebx+{get_dc - anchor}]
            test eax,eax
            jz failed
            push eax
            {argument}
            push eax
            call dword ptr [ebx+{operation - anchor}]
            pop edx
            push eax
            push edx
            push esi
            call edi
            pop eax
            jmp returned
        failed:
            xor eax,eax
        returned:
            pop edi
            pop esi
            pop ebx
            {'ret 4' if gamma else 'ret'}
        '''

    name = 'desktop_gamma' if gamma else 'desktop_caps'
    if release_dc is not None:
        return image.emit(name, body)
    padding = (-len(strings)) % 16
    image.code += b'\xcc' * (-len(image.code) % 16) + bytes(padding) + strings
    return image.emit(name, body)


CAPS = {
    'D3D9Drv.dll': ((0x11526, 'ff153825081050ff153c2508106a0c50ff15ac230810', (2, 9, 18)),
                    (0x125ce, '6a0cff153825081050ff153c25081050ff15ac230810', (4, 11, 18))),
    'D3DDrv.dll': ((0x12236, 'ff154405061050ff15480506106a0c50ff15d8030610', (2, 9, 18)),
                   (0x132dc, '6a0cff154405061050ff154805061050ff15d8030610', (4, 11, 18))),
    'WinDrv.dll': ((0x120a8, 'ff15b896121150ff15d49612116a0c50ff157c941211', (2, 9, 18)),),
}


def _transform(name, raw, pin=None):
    image = PatchImage(name, raw, pin)
    if name == 'D3D9Drv.dll':
        readback(image)
        adapters(image)
    target = desktop(image)
    for site, before, relocations in CAPS[name]:
        image.hook(site, before, target, call=True, displaced_imports=[site + x for x in relocations])
    if name == 'D3DDrv.dll':
        target = desktop(image, gamma=True)
        image.hook(0xf61b, 'ff154405061050ff154805061050ff15dc030610', target, call=True,
                   displaced_imports=(0xf61d, 0xf624, 0xf62b))
    return image.finish()


def transform(name, raw):
    return _transform(name, raw)


def reapply_d3d9(raw):
    """Reapply the reviewed graphics changes after a reproducible Studio build."""
    pe = pefile.PE(data=raw)
    assert pe.OPTIONAL_HEADER.ImageBase == 0x10000000 and pe.FILE_HEADER.Machine == 0x14c
    regions = {
        (0x100a0, 0x10242): 'be243aa2b74f360c139bfafc2e54f0d78a2ce55556614d1963f7e76a3a92879f',
        (0x11526, 0x11542): '65399c8e7f6df6e5df3dd8412b264163a97d06b1b1ed4f59ddeddd14ff8238a3',
        (0x11719, 0x11792): '182410d46bcafb558a737f6a3847d7b0c569ae3489c3a1809581adc8de3909a1',
        (0x124f8, 0x12524): '470e0ec87eec0dcf894a80f4923b696e9ffc8785302f95b21d4beee8776cb8c9',
        (0x125ce, 0x125ea): '92efc3a786915cc6e7a6505e03ac672ab1101e0bc402f5bad1f8ac2024f889a2',
        (0x1f450, 0x1f456): 'd77dfb2d332325c2bca42269d5facc5de01a977929e84b81445dbe234aefa37a',
    }
    for (start, end), expected in regions.items():
        if digest(pe.get_data(start, end - start)) != expected:
            raise ValueError(f'Studio D3D9 candidate changed a stability dependency at {start:#x}')
    assert pe.get_data(0x124f0, 8) == bytes.fromhex('e90b0d1200909090')
    return _transform('D3D9Drv.dll', raw, digest(raw))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=PINS)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('report', type=Path)
    cli = parser.parse_args()
    result, report = transform(cli.name, cli.source.read_bytes())
    cli.output.parent.mkdir(parents=True, exist_ok=True)
    cli.report.parent.mkdir(parents=True, exist_ok=True)
    cli.output.write_bytes(result)
    cli.report.write_text(json.dumps(report, indent=2), encoding='utf8')
    print('CLIENT_RENDER_STABILITY_OK', cli.name)


if __name__ == '__main__':
    main()
