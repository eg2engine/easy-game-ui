import hashlib,struct,types
from inspect_packages import Package
from resource_codec import unwrap,wrap

def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(value):
    negative = value < 0
    value = abs(value)
    data = bytearray([(value & 63) | (128 if negative else 0)])
    value >>= 6
    if value:
        data[0] |= 64
    while value:
        digit = value & 127
        value >>= 7
        data.append(digit | (128 if value else 0))
    return bytes(data)


def parsed(data):
    return Package(types.SimpleNamespace(read_bytes=lambda: data))


def export(package, name):
    return next(e for e in package.exports if package.resolve(e['index']) == name)


def header(package, item):
    """Read the build-specific UStruct header, preserving opaque fields verbatim."""
    package.o = item['offset']
    values = [package.compact() for _ in range(6)]
    # None property terminator, SuperField, Next, ScriptText, Children, FriendlyName.
    assert 0 <= values[0] < len(package.names) and package.names[values[0]][0] == 'None'
    word_offset = package.o
    opaque, line, text_position, script_size = struct.unpack_from('<4i', package.d, word_offset)
    return dict(fields=values, opaque=opaque, line=line, text_position=text_position,
                size_offset=word_offset + 12 - item['offset'],
                code_offset=word_offset + 16 - item['offset'], script_size=script_size)


class Decoder:
    """Strict recursive decoder for every opcode present in this small function.

    Serialized compact object/name indices expand to four bytes when loaded.
    Unknown opcodes fail closed. Jump/iterator opcodes are deliberately unsupported.
    """
    def __init__(self, package, data):
        self.package, self.data = package, data
        self.pos = self.mem = 0
        self.lines = []

    def take(self, count):
        data = self.data[self.pos:self.pos + count]
        assert len(data) == count
        self.pos += count
        return data

    def index(self):
        adapter = types.SimpleNamespace(d=self.data, o=self.pos)
        adapter.take = lambda n: self.take(n)
        value = Package.compact(adapter)
        self.mem += 4
        return value

    def expr(self, depth=0):
        pos, memory = self.pos, self.mem
        op = self.take(1)[0]
        self.mem += 1
        line = len(self.lines)
        self.lines.append('')
        label = {0x00: 'LocalVariable', 0x01: 'InstanceVariable', 0x04: 'Return',
                 0x0B: 'Nothing', 0x0F: 'Let', 0x14: 'LetBool', 0x16: 'EndFunctionParms',
                 0x19: 'Context', 0x1B: 'VirtualFunction', 0x27: 'True',
                 0x2D: 'BoolVariable', 0x2E: 'DynamicCast', 0x47: 'EndOfScript'}.get(op)
        assert label is not None, (pos, hex(op), 'unsupported opcode; no patch emitted')
        suffix = ''
        if op in (0x00, 0x01, 0x2E):
            index = self.index()
            suffix = f' {index} {self.package.resolve(index)}'
            if op == 0x2E:
                self.expr(depth + 1)
        elif op in (0x04, 0x2D):
            self.expr(depth + 1)
        elif op in (0x0F, 0x14):
            self.expr(depth + 1)
            self.expr(depth + 1)
        elif op == 0x1B:
            name = self.index()
            suffix = f' {name} {self.package.names[name][0]}'
            while self.expr(depth + 1) != 0x16:
                pass
        elif op == 0x19:
            self.expr(depth + 1)
            skip = struct.unpack('<H', self.take(2))[0]
            result_size = self.take(1)[0]
            self.mem += 3
            context_start = self.mem
            self.expr(depth + 1)
            assert self.mem - context_start == skip, ('Context skip', skip, self.mem-context_start)
            suffix = f' skip={skip} result_size={result_size}'
        self.lines[line] = f'{pos:04x} mem={memory:04x} ' + '  '*depth + label + suffix
        return op

    def script(self):
        while self.expr() != 0x47:
            pass
        assert self.pos == len(self.data)
        return self


def export_field_spans(package):
    package.o = package.eo
    spans = {}
    for entry in package.exports:
        for _ in range(2):
            package.compact()
        package.i32()
        package.compact()
        package.i32(False)
        begin = package.o
        assert package.compact() == entry['size']
        size_span = (begin, package.o)
        begin = package.o
        if entry['size']:
            assert package.compact() == entry['offset']
        spans[entry['index']] = (size_span, (begin, package.o))
    assert package.o == package.export_end
    return spans
