"""Build section-aligned V3.4 changes on the verified, unmodified V3.3 Engine image."""
from collections import defaultdict
from pathlib import Path
import hashlib
import struct
import pefile

ROOT = Path(__file__).resolve().parents[2]
WORK = Path(__file__).resolve().parent
BASELINE = ROOT / "更新文件/V3.3-客户端资源释放修复测试版/Bin/Engine.dll"
BASE_HASH = "27abc33a682614f8d41de534b7d84c2ad0a3157a5d07ade751d8a77f659c1cc5"

class Patch:
    def __init__(self, source=BASELINE):
        self.image = bytearray(Path(source).read_bytes())
        assert hashlib.sha256(self.image).hexdigest() == BASE_HASH
        pe = pefile.PE(data=self.image)
        self.base = pe.OPTIONAL_HEADER.ImageBase
        assert self.base == 0x10300000
        self.relocations = {entry.rva for block in pe.DIRECTORY_ENTRY_BASERELOC
                            for entry in block.entries if entry.type == pefile.RELOCATION_TYPE["IMAGE_REL_BASED_HIGHLOW"]}
        assert all(e.type in (0, 3) for b in pe.DIRECTORY_ENTRY_BASERELOC for e in b.entries)
        assert pe.get_overlay_data_start_offset() is None
        self.claimed = set()
        self.edits = []
        self._add_sections(pe)

    def _add_sections(self, pe):
        directory_end = pe.sections[-1].get_file_offset() + 40
        file_alignment = pe.OPTIONAL_HEADER.FileAlignment
        assert file_alignment == 0x200 and pe.OPTIONAL_HEADER.SectionAlignment == 0x1000
        assert directory_end + 80 <= pe.OPTIONAL_HEADER.SizeOfHeaders
        assert not any(self.image[directory_end:directory_end + 80])
        start_rva = pe.OPTIONAL_HEADER.SizeOfImage
        assert start_rva == 0x59e000
        for i, (name, size, flags) in enumerate(((b".mapfix", 0x4000, 0x60000020), (b".mapctx", 0x3000, 0xc0000040))):
            raw = len(self.image)
            assert raw % file_alignment == 0
            struct.pack_into("<8sIIIIIIHHI", self.image, directory_end + i*40, name,
                             size, start_rva, size, raw, 0, 0, 0, 0, flags)
            self.image.extend(bytes(size))
            start_rva += size
        def put(field, value):
            struct.pack_into("<I", self.image, pe.OPTIONAL_HEADER.get_field_absolute_offset(field), value)
        put("SizeOfImage", start_rva)
        put("SizeOfCode", pe.OPTIONAL_HEADER.SizeOfCode + 0x4000)
        put("SizeOfInitializedData", pe.OPTIONAL_HEADER.SizeOfInitializedData + 0x3000)
        struct.pack_into("<H", self.image, pe.FILE_HEADER.get_field_absolute_offset("NumberOfSections"), len(pe.sections)+2)
        self.pe = pefile.PE(data=self.image, fast_load=True)

    def read(self, rva, size):
        off = self.pe.get_offset_from_rva(rva)
        return bytes(self.image[off:off + size])

    def patch(self, rva, expected, new):
        assert expected and len(expected) == len(new), (hex(rva), len(expected), len(new))
        assert self.read(rva, len(expected)) == expected, f"unexpected input at {rva:#x}"
        indices = range(rva, rva + len(new))
        assert self.claimed.isdisjoint(indices), f"overlapping changes at {rva:#x}"
        self.claimed.update(indices)
        off = self.pe.get_offset_from_rva(rva)
        self.image[off:off + len(new)] = new
        self.edits.append((rva, len(new)))

    def emit(self, rva, blob):
        assert 0x59e000 <= rva and rva + len(blob) <= 0x5a5000
        self.patch(rva, bytes(len(blob)), blob)

    def reloc(self, rva):
        assert rva not in self.relocations, f"existing relocation {rva:#x}"
        self.relocations.add(rva)

    def unreloc(self, rva):
        assert rva in self.relocations, f"absent relocation {rva:#x}"
        self.relocations.remove(rva)

    def finish(self):
        pages = defaultdict(list)
        for rva in sorted(self.relocations):
            pages[rva & ~0xfff].append(0x3000 | (rva & 0xfff))
        rebuilt = bytearray()
        for page, entries in sorted(pages.items()):
            if len(entries) % 2:
                entries.append(0)
            rebuilt += struct.pack("<II", page, 8 + 2 * len(entries)) + struct.pack("<"+"H"*len(entries), *entries)
        directory = self.pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
        section = self.pe.get_section_by_rva(directory.VirtualAddress)
        assert section.Name.startswith(b".reloc") and directory.VirtualAddress == section.VirtualAddress
        assert len(rebuilt) <= min(section.SizeOfRawData, section.Misc_VirtualSize)
        raw = section.PointerToRawData
        self.image[raw:raw+len(rebuilt)] = rebuilt
        if len(rebuilt)<directory.Size:
            self.image[raw+len(rebuilt):raw+directory.Size] = bytes(directory.Size-len(rebuilt))
        struct.pack_into("<I", self.image, directory.get_field_absolute_offset("Size"), len(rebuilt))
        pe = pefile.PE(data=self.image, fast_load=True)
        struct.pack_into("<I", self.image, pe.OPTIONAL_HEADER.get_field_absolute_offset("CheckSum"), pe.generate_checksum())
        verified = pefile.PE(data=self.image)
        assert verified.verify_checksum()
        assert self.relocations == {e.rva for b in verified.DIRECTORY_ENTRY_BASERELOC for e in b.entries if e.type==3}
        return bytes(self.image)
