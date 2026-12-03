"""Current-project UE2 helpers plus a generic append-only import resolver.

The parser, jump relocation and emitter are owned by Tools/UE2. ScriptEdit is
adapted from the read-only baseline patch_remote_motion.py, without its build,
legacy paths, gameplay methods or deployment entry points.
"""
from pathlib import Path
import struct
import sys

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS/'UE2'))
from package_tools import compact, parsed, unwrap, wrap, export, header, sha
from script_tools import Reader, code
from bytecode_edit import measure, local, instance, cast, context, call, final, guarded, edited
from package_emit import emit, emit_tables


class ScriptEdit:
    def __init__(self, p, package, pools):
        self.p, self.package, self.pools = p, package, pools
        self.names = {n: i for i, (n, _) in enumerate(p.names)}
        self.refs = {p.resolve(e['index']): e['index'] for e in p.exports}
        self.refs.update({p.resolve(-i - 1): -i - 1 for i in range(len(p.imports))})
        self.changes, self.report = [], []

    def name(self, name):
        if name not in self.names:
            self.names[name] = len(self.p.names)
            self.p.names.append((name, 0x70010))
        return self.names[name]

    def ref(self, name):
        existing=next((v for k,v in self.refs.items() if k.casefold()==name.casefold()),None)
        if existing is not None:return existing
        parts = name.split('.')
        if parts[0] not in self.pools:
            name = 'Sephiroth.' + name
            parts = name.split('.')
        pkg = parts[0]
        short = '.'.join(parts[1:]) if pkg == self.package else name
        if short in self.refs:
            return self.refs[short]
        if len(parts) == 1:
            cls, outer = 'Package', 0
        else:
            donor = self.pools[pkg]
            e = next(e for e in donor.exports if donor.resolve(e['index']).casefold() == '.'.join(parts[1:]).casefold())
            cls = donor.resolve(e['class_index']).split('.')[-1] if e['class_index'] else 'Class'
            outer = self.ref('.'.join(parts[:-1]))
        entry = dict(class_package='Core', class_name=cls, outer=outer, name=parts[-1])
        for n in ('Core', cls, parts[-1]):
            self.name(n)
        self.p.imports.append(entry)
        index = -len(self.p.imports)
        self.refs[short] = index
        return index

    def static(self, name, *args, size=0):
        owner = name.rsplit('.', 1)[0]
        body = final(self.ref(name), *args)
        return b'\x12\x20' + compact(self.ref(owner)) + struct.pack('<HB', measure(body), size) + body

    def change(self, fn, edits, define=False):
        item, serial, report = edited(self.p, fn, edits)
        if define:
            serial = bytearray(serial)
            struct.pack_into('<I', serial, len(serial)-4, struct.unpack_from('<I', serial, len(serial)-4)[0] | 2)
            serial = bytes(serial)
            report['defined'] = True
        self.changes.append((item, serial))
        self.report.append(report)


def integer(n):
    return b'\x25' if n == 0 else b'\x26' if n == 1 else b'\x2c'+bytes((n,)) if 0 < n < 256 else b'\x1d'+struct.pack('<i', n)


def literal(text):
    return b'\x1f'+text.encode('gbk')+b'\0'


def f32(n):
    return b'\x1e'+struct.pack('<f', n)


def nested(conditions, body, at):
    if not conditions:
        return body
    condition = conditions[0]
    return guarded(condition, nested(conditions[1:], body, at+3+measure(condition)), at)
