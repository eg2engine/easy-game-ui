import hashlib
import struct

from keystone import KS_ARCH_X86, KS_MODE_32, Ks
import pefile

ASM = Ks(KS_ARCH_X86, KS_MODE_32)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def align(value, boundary):
    return (value + boundary - 1) // boundary * boundary


class PatchImage:
    def __init__(self, name, raw, pin):
        assert digest(raw) == pin, (name, 'unexpected installed input')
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
