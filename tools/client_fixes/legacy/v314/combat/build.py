"""Build the V3.14 nearby-character and revival fixes on a V3.13-derived DLL."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from keystone import Ks, KS_ARCH_X86, KS_MODE_32
import pefile

here = Path(__file__).resolve().parent
updates = here.parents[2] / '更新文件'
base = next(updates.glob('V3.13-*/Bin/Sephiroth.dll'))
sha = lambda data: hashlib.sha256(data).hexdigest()
reference = base.read_bytes()
assert sha(reference) == 'c6f8903459a7e1e1c27103353370bc53cb7bcc2abf84cdf4ef6220064fed0728'
reference_pe = pefile.PE(data=reference)

parser = argparse.ArgumentParser()
parser.add_argument('source', type=Path, nargs='?', default=base)
parser.add_argument('output', type=Path, nargs='?', default=here/'candidate/Sephiroth.dll')
args = parser.parse_args()
assert args.source.resolve() != args.output.resolve()
source = args.source.read_bytes()
pe = pefile.PE(data=source)
image = bytearray(source)
assembler = Ks(KS_ARCH_X86, KS_MODE_32)
section = next(s for s in pe.sections if s.Name.rstrip(b'\0') == b'.viewout')
assert section.Characteristics == 0x60000020 and section.VirtualAddress == 0x207000
relocations = {r.rva for g in pe.DIRECTORY_ENTRY_BASERELOC for r in g.entries if r.type}
# The V3.13 monster ownership/liveness checks are intentionally reused.
for rva,size in ((0x2078f0,0x34),(0x207924,0x40),(0x41c80,0x2e)):
    assert pe.get_data(rva,size) == reference_pe.get_data(rva,size)

changes = []
def write(offset, replacement):
    changes.append({'offset':offset,'size':len(replacement)})
    image[offset:offset + len(replacement)] = replacement

def assemble(rva, instructions):
    return bytes(assembler.asm(instructions,rva)[0])

def inline(rva, old, instructions):
    old = bytes.fromhex(old)
    assert pe.get_data(rva,len(old)) == old == reference_pe.get_data(rva,len(old))
    assert not any(rva-3 <= r < rva+len(old) for r in relocations)
    code = assemble(rva,instructions)
    assert len(code) <= len(old)
    write(pe.get_offset_from_rva(rva),code.ljust(len(old),b'\x90'))

start = section.VirtualAddress + (section.Misc_VirtualSize+15)//16*16
extra = bytearray()
symbols = {}
def function(name, instructions):
    loc = start+len(extra)
    symbols[name] = loc
    extra.extend(assemble(loc,instructions))
    return loc

# On entry ECX is the record returned by the live view index. Cast the owner
# before reading Controller.Pawn. Both ends of a live possession must agree.
pawn = function('view_pawn', '''
    test ecx,ecx
    jz none
    test dword ptr [ecx+0x70],0x1000
    jnz none
    push dword ptr [ecx+0x44]
    call 0x41c80
    add esp,4
    test eax,eax
    jz none
    test dword ptr [eax+0x70],0x1000
    jnz none
    mov edx,[eax+0x3cc]
    test edx,edx
    jz none
    test dword ptr [edx+0x70],0x1000
    jnz none
    cmp [edx+0x3cc],eax
    jne none
    mov eax,edx
    ret
    none: xor eax,eax
    ret
''')
inline(0xa41bf,'f74070001000000f85aa0000003958440f84a10000008b40443bc3747e8b80cc030000',
       f'mov ecx,eax;call {pawn};test eax,eax;jz 0xa4276')

# Validate the monster's current owner once, before entering either the special
# event coordinate filter or the original movement/action serializer.
finish = function('finish', '''
    mov ecx,ebx
    call 0x2078f0
    test eax,eax
    jz 0xa2c6a
    mov ebx,eax
    mov ecx,eax
    call 0x207924
    test eax,eax
    jz 0xa2c6a
    mov eax,ebx
    jmp 0xa2b6e
''')
inline(0xa2b62,'8b5b4453e8e5f0f9ff83c404',f'jmp {finish}')

# Preserve the original dispatch by record class for live remote targets.
stun = function('remote_stun', f'''
    mov ebx,eax
    mov ecx,eax
    call {pawn}
    test eax,eax
    jz 0xa7a20
    mov eax,[ebx+0x28]
    jmp 0xa7990
''')
inline(0xa7988,'8bd88b43288d4900',f'jmp {stun}')

# FindSpot and the preceding script state change can run callbacks. EDI is
# the precise pawn selected before both. Verify it, then use its BaseEyeHeight.
revive = function('revival_height', f'''
    mov ecx,[ebp+0xc]
    call {pawn}
    cmp eax,edi
    jne 0xa26c4
    fld dword ptr [edi+0x4b4]
    jmp 0xa2668
''')
inline(0xa2659,'8b46608b88cc030000d981b4040000',f'jmp {revive}')

size = start-section.VirtualAddress+len(extra)
assert size <= section.SizeOfRawData, 'insufficient reserved .viewout capacity'
position = section.PointerToRawData+start-section.VirtualAddress
assert not any(image[position:position+len(extra)])
write(position,extra)
write(section.get_field_absolute_offset('Misc_VirtualSize'),struct.pack('<I',size))
write(pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'),struct.pack('<I',pefile.PE(data=image).generate_checksum()))
final_pe = pefile.PE(data=image)
assert final_pe.verify_checksum() and all(final_pe.get_data(r,4)==pe.get_data(r,4) for r in relocations)
restored = bytearray(image)
for change in changes:
    off=change['offset']; end=off+change['size']; restored[off:end]=source[off:end]
assert restored == source and len(image)==len(source)
args.output.parent.mkdir(exist_ok=True,parents=True)
args.output.write_bytes(image)
report = dict(input=sha(source), output=sha(image), symbols=symbols, changes=changes,viewout_size=size)
args.output.with_name('combat-build.json').write_text(json.dumps(report,indent=2),'utf8')
print(json.dumps(report))
