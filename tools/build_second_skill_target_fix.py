"""Rebuild the V3 target guard using the matching client and verified UCC donor."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from skill_fx.package import Package, compact, emit, function


ORIGINAL_SHA256 = 'f96ac7743d2da659d015d2232a051f9ac5ceb2612d9e1baab10911b8d100d3df'
DONOR_SHA256 = 'c070ae6d7d6483a816ecb45e787c8afa858a13c3f3d95d57d5df3ce80699645d'
V3_SHA256 = '0621818fffa39ec98394f3e6cab19093bddca96b0237e24fdaa46e9c5fb48f5b'
TARGET_FUNCTION = 'ClientController.SpawnFireEffect'
DONOR_FUNCTION = 'V3PatchController.SpawnFireEffect'
TARGET_TEXT = 'ClientController.ScriptText'
DONOR_TEXT = 'V3PatchController.ScriptText'
GUARD_MEMORY_SIZE = 86
FUNCTION_TEXT = re.compile(
    rb'^function Actor SpawnFireEffect\([^\r\n]+\)\r\n\{\r\n.*?^\}',
    re.MULTILINE | re.DOTALL,
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f'Unexpected package version: {path}')
    return data


def build_guard(target, donor):
    _, _, _, donor_body, donor_reader = function(donor, DONOR_FUNCTION)
    guard_end = next(node['start'] for node in donor_reader.nodes
                     if node['mem'] == GUARD_MEMORY_SIZE)
    assert guard_end == 56
    original_guard = donor_body[:guard_end]
    target_references = {target.resolve(entry['index']).casefold(): entry['index']
                         for entry in target.exports}
    target_references.update({target.resolve(-index - 1).casefold(): -index - 1
                              for index in range(len(target.imports))})

    remaps = []
    for node in donor_reader.nodes:
        if node['start'] >= guard_end:
            break
        if 'ref' not in node:
            continue
        assert node['op'] in (0, 0x20), 'The prefix only references locals and the Actor class'
        donor_name = donor.resolve(node['ref'])
        name = donor_name.replace(DONOR_FUNCTION + '.', TARGET_FUNCTION + '.')
        offset = node['start'] + 1
        previous = compact(node['ref'])
        assert original_guard[offset:offset + len(previous)] == previous
        remaps.append((offset, len(previous), compact(target_references[name.casefold()])))

    guard = bytearray(original_guard)
    for offset, length, reference in reversed(remaps):
        guard[offset:offset + length] = reference
    assert len(guard) == 65
    return guard


def patched_text(target, donor):
    target_serial = target.serial(target.export(TARGET_TEXT))
    donor_serial = donor.serial(donor.export(DONOR_TEXT))
    assert target_serial[:9] == donor_serial[:9] == bytes(9)
    # Use the donor's embedded UTF-8 source so this asset matches the V3 release,
    # including its original comments and line endings.
    donor_match = FUNCTION_TEXT.search(donor_serial)
    target_match = FUNCTION_TEXT.search(target_serial)
    assert donor_match and target_match
    text = Package.__new__(Package)
    text.d = target_serial
    text.o = 9
    original = text.take(text.compact())
    assert text.o == len(target_serial) and original.endswith(b'\0')
    old_function = target_match.group()
    assert original.count(old_function) == 1
    updated = original.replace(old_function, donor_match.group(), 1)
    return target_serial[:9] + compact(len(updated)) + updated


def build(source, donor_path, codec_path, output, plain_output=None):
    outputs = [output, plain_output] if plain_output is not None else [output]
    if len(set(path.resolve() for path in outputs)) != len(outputs):
        raise ValueError('Choose separate encoded and decoded output paths')
    for path in outputs:
        if path.exists():
            raise FileExistsError(path)

    source_bytes = read_pinned(source, ORIGINAL_SHA256)
    donor = Package(read_pinned(donor_path, DONOR_SHA256))
    key = bytes.fromhex(json.loads(codec_path.read_text(encoding='utf-8'))['key'])
    if len(key) != 100:
        raise ValueError('Expected the verified 100-byte client package codec')
    decoded = bytes(((value - offset % 79) & 255) ^ key[offset % 100]
                    for offset, value in enumerate(source_bytes))
    target = Package(decoded)
    entry, size_offset, code_offset, body, reader = function(target, TARGET_FUNCTION)
    guard = build_guard(target, donor)

    moved_body = bytearray(body)
    for position, address in reader.jumps:
        struct.pack_into('<H', moved_body, position, address + GUARD_MEMORY_SIZE)
    original_serial = target.serial(entry)
    serial = bytearray(original_serial[:code_offset]) + guard + moved_body + original_serial[-7:]
    struct.pack_into('<i', serial, size_offset, reader.mem + GUARD_MEMORY_SIZE)
    result = emit(target, {
        entry['index']: bytes(serial),
        target.export(TARGET_TEXT)['index']: patched_text(target, donor),
    })

    updated = Package(result)
    assert target.names == updated.names and target.imports == updated.imports
    assert len(target.exports) == len(updated.exports) and decoded[36:52] == result[36:52]
    changed = set()
    for old, new in zip(target.exports, updated.exports):
        assert all(old[field] == new[field]
                   for field in ('class_index', 'super_index', 'outer', 'name_index', 'flags'))
        if target.serial(old) != updated.serial(new):
            changed.add(target.resolve(old['index']))
    assert changed == {TARGET_FUNCTION, TARGET_TEXT}
    _, _, _, patched_body, patched_reader = function(updated, TARGET_FUNCTION)
    assert patched_reader.mem == reader.mem + GUARD_MEMORY_SIZE
    assert patched_body.startswith(guard) and patched_body[len(guard):] == moved_body

    encoded = bytes(((value ^ key[offset % 100]) + offset % 79) & 255
                    for offset, value in enumerate(result))
    if digest(encoded) != V3_SHA256:
        raise ValueError('Rebuilt package does not match the verified V3 SHA-256')
    for path, payload in zip(outputs, [encoded, result]):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as output_file:
            output_file.write(payload)
    print(f'PASS: V3 Sephiroth.spg SHA-256 {V3_SHA256}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True, help='Original client Sephiroth.spg')
    parser.add_argument('--donor', type=Path, required=True, help='Verified UCC V3Patch.u')
    parser.add_argument('--codec', type=Path, required=True, help='Local resource-codec.json')
    parser.add_argument('--output', type=Path, required=True, help='New Sephiroth.spg path')
    parser.add_argument('--plain-output', type=Path, help='Optional decoded Sephiroth.u path')
    args = parser.parse_args()
    build(args.source, args.donor, args.codec, args.output, args.plain_output)
