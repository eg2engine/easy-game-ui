"""Port the held-arrow recovery to the shipped EGClient V3.14 UI."""
import argparse
import struct
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent / "legacy/repair-20261201/game/tools"
sys.path.insert(0, str(TOOLS / "PlayerLatency"))
from bytecode import (ScriptEdit, call, cast, code, compact, context, emit_tables,
                      export, instance, measure, nested, parsed, sha, unwrap, wrap)
from resource_codec import configure

PULL = "NephilimPlayer.Pull"
END = "NephilimPlayer.BowAttacking.ActionEnd"
RELEASE = "NephilimPlayer.NetRecv_BowAttackFire"
BASE = "59a6a4ebe16f27efd9d60f5c395a396cd8fc26b4692af4bfa0bc0e040e671eae"
EXPECTED = "17bee0ceba918389beb6f7dcdb7dbaa71f03a07347f23cd2bc01710cf61cce81"


def nock(edit, address):
    hero = cast(edit.ref("Sephiroth.Hero"), instance(edit.ref("Engine.Controller.Pawn")))
    attachments = instance(edit.ref("Sephiroth.Hero.Attachments"))

    def slot(index):
        return context(hero, b"\x1a\x2c" + bytes([index]) + attachments, size=4)

    def flag(name):
        return context(hero, b"\x2d" + instance(edit.ref(name)), size=4)

    def is_a(obj, name):
        return context(obj, b"\x61\x2f\x21" + compact(edit.name(name)) + b"\x16", size=4)

    conditions = [
        b"\x77" + hero + b"\x2a\x16",
        b"\x81" + flag("Engine.Actor.bDeleteMe") + b"\x16",
        b"\x81" + flag("Sephiroth.Character.bIsDead") + b"\x16",
        flag("Sephiroth.Hero.bArmed"),
        is_a(hero, "Nephilim"),
        b"\x72" + slot(3) + b"\x2a\x16",
        b"\x77" + slot(2) + b"\x2a\x16",
        is_a(slot(2), "Bow"),
    ]
    return nested(conditions, context(hero, call(edit.name("CheckArrow"))), address)


def matching_source(pkg):
    entry = export(pkg, "NephilimPlayer.ScriptText")
    pkg.o = entry["offset"]
    assert pkg.compact() == 0
    pkg.take(8)
    prefix = pkg.d[entry["offset"]:pkg.o]
    source = pkg.take(pkg.compact())
    assert source.endswith(b"\0") and pkg.o == entry["offset"] + entry["size"]
    guard = (
        "if (Hero(Pawn) != None && !Hero(Pawn).bDeleteMe && !Hero(Pawn).bIsDead\n"
        "    && Hero(Pawn).bArmed && Hero(Pawn).IsA('Nephilim')\n"
        "    && Hero(Pawn).Attachments[3] == None && Hero(Pawn).Attachments[2] != None\n"
        "    && Hero(Pawn).Attachments[2].IsA('Bow'))\n"
        "\tHero(Pawn).CheckArrow();"
    )

    def indented_guard(level):
        return "\n".join("\t" * level + line for line in guard.splitlines())

    draw = "\t\tShotName = 'Shot';"
    idle = "\t\t\tCharacter(Pawn).StartIdle(bTweenToIdle, TweenTime);"
    remote = "event NetRecv_BowAttackFire(Actor Target)\n{\n"
    disarm = "Hero(Pawn).DisarmArrow();"
    for before, after in [
        (draw, "\t{\n" + draw + "\n" + indented_guard(2) + "\n\t}"),
        (idle, "\t\t{\n" + indented_guard(3) + "\n" + idle + "\n\t\t}"),
        (remote + "\t" + disarm, remote + "\tif (BowSkill(ThisSkill) != None)\n\t\t" + disarm),
    ]:
        old = before.replace("\n", "\r\n").encode("ascii")
        assert source.count(old) == 1
        source = source.replace(old, after.replace("\n", "\r\n").encode("ascii"))
    return entry, prefix + compact(len(source)) + source


def build(raw):
    if sha(raw) != BASE:
        raise ValueError("The input must be the V3.14 EGClient SephirothUI.spg.")
    pkg = parsed(unwrap(raw)[1])
    edit = ScriptEdit(pkg, "SephirothUI", {})
    for func, pos, addr, fingerprint in [
        (PULL, 473, 593, "85ad9670556dd9d8c1102b8ebc78f3387fa75178326b35fb25675f8b7930c705"),
        (END, 9, 11, "7faa2ffff6a709f5c31dc79413867a89756e88f4d987cc8db3c7b54ff83ddf02"),
        (RELEASE, 0, 0, "e714f60bda993a8e1d3763fd1538e3268c85efc2bc58dc2d88b903db5c5ede8d"),
    ]:
        _, _, body, tree = code(pkg, func)
        nodes = {n["start"]: n for n in tree.nodes}
        assert sha(body) == fingerprint and nodes[pos]["mem"] == addr
        if func == PULL:
            assert pkg.names[nodes[470]["ref"]][0] == "Shot"
            assert (464, addr) in tree.jumps  # The crossbow jumps past the new code.
        if func == END:
            assert pkg.names[nodes[19]["ref"]][0] == "StartIdle" and tree.jumps == [(1, 42)]
        if func == RELEASE:
            assert pkg.names[nodes[10]["ref"]][0] == "DisarmArrow"
            assert pkg.names[nodes[14]["ref"]][0] == "FireBow"
            active = cast(edit.ref("Sephiroth.BowSkill"), instance(edit.ref("Sephiroth.ClientController.ThisSkill")))
            condition = b"\x77" + active + b"\x2a\x16"
            skip = nodes[14]["mem"] + 3 + measure(condition)
            addition = b"\x07" + struct.pack("<H", skip) + condition
        else:
            addition = nock(edit, addr)
        edit.change(func, [(pos, pos, addition)])
    edit.changes.append(matching_source(pkg))
    assert [name for name, _ in pkg.names[pkg.nc:]] == ["Nephilim", "CheckArrow"]
    result = bytearray(unwrap(emit_tables(pkg, raw, edit.changes))[1])
    assert struct.unpack_from("<III", result, 52) == (1, pkg.ec, pkg.nc)
    struct.pack_into("<I", result, 60, len(pkg.names))
    return wrap(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="V3.14 Bin/SephirothUI.spg")
    parser.add_argument("--codec", type=Path, required=True, help="Local EGClient resource-codec.json")
    parser.add_argument("--output", type=Path, required=True, help="New candidate package path")
    args = parser.parse_args()
    configure(args.codec)
    result = build(args.input.read_bytes())
    digest = sha(result)
    if digest != EXPECTED:
        raise ValueError(f"Unexpected V3.15 package SHA-256: {digest}")
    with args.output.open("xb") as stream:
        stream.write(result)
    print(args.output, len(result), digest)
