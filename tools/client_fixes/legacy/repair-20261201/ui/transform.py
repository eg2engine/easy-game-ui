"""Repair synchronous UI ownership in the installed version of SephirothUI."""
import json
import struct
import sys
from pathlib import Path

from project import TOOLS as ROOT
sys.path[:0] = [str(ROOT / 'PlayerLatency'), str(ROOT / 'UE2'), str(ROOT)]
from bytecode import (Reader, ScriptEdit, call, code, context, emit, guarded, instance,
                      integer, local, measure, parsed, sha, unwrap)
from preserve import preserve

PACKAGE = 'Bin/SephirothUI.spg'
PIN = '51a2455d351b400fe0cced41b737fa1c535408e37177efb75adf15544adbcfa3'
NONE = b'\x2a'
END = b'\x04\x0b\x47'
DESTROY = b'\x61\x17\x16'


def build(raw):
    if sha(raw) != PIN:
        raise ValueError('Installed SephirothUI differs from the reviewed input')
    package = parsed(unwrap(raw)[1])
    edit = ScriptEdit(package, 'SephirothUI', {})

    def member(name):
        return instance(edit.refs[name])

    def method(name, *args):
        return call(edit.names[name], *args)

    def exists(expr):
        return b'\x77' + expr + NONE + b'\x16'

    def remove(expr, owner=None, hide=None):
        """Detach an owned widget before clearing the actual field or fixed slot."""
        action = context(expr, hide or method('HideInterface'))
        unlink = method('RemoveInterface', expr)
        action += context(owner, unlink) if owner else unlink
        return action + b'\x0f' + expr + NONE

    def free_actor(expr):
        return context(expr, DESTROY, 4) + b'\x0f' + expr + NONE

    def actions(objects, start=0):
        out = b''
        for expr, action in objects:
            out += guarded(exists(expr), action, start + measure(out))
        return out

    def controls(*names):
        return [(member(name), remove(member(name))) for name in names]

    def replace(name, body):
        # Fresh structured absolute jumps belong to the new body. The original
        # function metadata, locals, flags, linkage and serialized trailer stay.
        e, h, old, _ = code(package, name)
        checked = Reader(body).all()
        data = bytearray(package.d[e['offset']:e['offset']+h['code_offset']])
        struct.pack_into('<i', data, h['size_offset'], checked.mem)
        data += body + package.d[e['offset']+e['size']-7:e['offset']+e['size']]
        edit.changes.append((e, bytes(data)))
        edit.report.append(dict(function=name, before=sha(old), after=sha(body),
                                old_memory=h['script_size'], new_memory=checked.mem))

    help_file = member('CHelp.FileLoader')
    edit.change('CHelp.OnFlush', [(0, 0, actions([(help_file, free_actor(help_file))]))])

    hud = 'SephirothInterface.'
    equip = member(hud + 'IPlayerEquip')
    parent = member('CPlayerEquip.TooltipBoxes')
    # Replace the old six-pass content-only cleanup with the six declared slots.
    # The guards also handle partially constructed panels and empty slots.
    condition = exists(equip)
    start = 3 + measure(condition)
    compare = member(hud + 'ItemCompareBox')
    close = actions([(compare, context(compare, method('SetInfo', NONE)))], start)
    for slot in range(6):
        element = b'\x1a' + integer(slot) + context(equip, parent, 4)
        close += actions([(element, remove(element, equip, method('SetInfo', NONE)))], start + measure(close))
    close += remove(equip)
    replace(hud+'HidePlayerEquip', guarded(condition, close, 0) + END)

    stash = 'CStashLobby.'
    pair = controls(stash+'Bag', stash+'StashBox')
    # Closing the lobby tears down its widgets without adding the protocol
    # notification used by the separate CloseStashBox action. A repeated open
    # may refer to items just received, so preserve a live grid and its contents.
    edit.change(stash+'OnFlush', [(0, 0, actions(pair + controls(stash+'MyStashes', stash+'OtherStashes')))])
    _, _, opened, _ = code(package, stash+'OpenStashBox')
    box, bag = member(stash+'StashBox'), member(stash+'Bag')
    opening = b''
    for obj, constructor, show in ((box, opened[:34], opened[43:54]),
                                   (bag, opened[54:82], opened[91:102])):
        missing = b'\x72' + obj + NONE + b'\x16'
        create_at = measure(opening) + 3 + measure(missing)
        new_window = constructor + guarded(exists(obj), show, create_at+measure(constructor))
        opening += guarded(missing, new_window, measure(opening))
    # On a failed half-open release the real lease once through CloseStashBox.
    # Existing ShowInterface and layout initialization keep their original order.
    for obj in (box, bag):
        missing = b'\x72' + obj + NONE + b'\x16'
        opening += guarded(missing, method('CloseStashBox') + b'\x04\x0b', measure(opening))
    # SetBank can replace the Bank or its StashItems. Rebind the existing grid
    # through its original initialization without clearing either inventory.
    bank = member(stash+'Bank')
    old_bank = context(box, member('CStashBox.Bank'), 4)
    displayed = context(box, member('CBag.SepInventory'), 4)
    actual = context(bank, member('Sephiroth.Bank.StashItems'), 4)
    changed_bank = b'\x77' + old_bank + bank + b'\x16'
    changed_items = b'\x77' + displayed + actual + b'\x16'
    # The original OnInit stores both references during the first creation.
    for condition in (changed_bank, changed_items):
        opening += guarded(condition, context(box, method('OnInit')), measure(opening))
    opening += opened[102:143] + END
    replace(stash+'OpenStashBox', opening)

    hidden = member('RandomBoxDiag.HideEffectSpriteRes')
    edit.change('RandomBoxDiag.OnFlush', [(0, 0, actions([(hidden, free_actor(hidden))]))])

    _, _, init, _ = code(package, hud+'OnInit')
    assert init[48:84] == init[126:162] and b'SephirothUI.CItemInfoBox' in init[48:84]
    edit.change(hud+'OnInit', [(48, 84, b'')])
    edit.change(hud+'OnFlush', [(0, 0, actions(controls(hud+'Buff', hud+'m_QuestBrowser', hud+'m_CustomBrowser', hud+'ClanBattleInfo')))])

    clan = member(hud+'ClanBattleInfo')
    # Returning early avoids adding a replacement child or reinitializing it.
    edit.change(hud+'ClanBattleInfoAdd', [(0, 0, guarded(exists(clan), b'\x04\x0b', 0))])
    replace(hud+'ClanBattleInfoRemove', actions([(clan, remove(clan))]) + END)

    fn = hud+'ClientCommand'
    _, _, body, _ = code(package, fn)
    ccp = local(edit.refs[fn+'.ccp'])
    assert body[38:] == END
    # RunCommand's native dispatch completes inline. Neither recognized native
    # action retains this processor. Unknown/empty commands return inline too.
    call_body = body[10:38]
    deleted = context(ccp, b'\x2d'+member('Engine.Actor.bDeleteMe'), 4)
    cleanup = guarded(b'\x81'+deleted+b'\x16', context(ccp, DESTROY, 4),
                      measure(body[:10])+3+measure(exists(ccp))+measure(call_body))
    replace(fn, body[:10] + guarded(exists(ccp), call_body+cleanup, measure(body[:10])) + END)

    result = emit(package, raw, edit.changes)
    changed = {package.resolve(e['index']) for e, _ in edit.changes}
    verification = preserve(raw, result, changed)
    reread = parsed(unwrap(result)[1])
    for fn in sorted(changed):
        code(reread, fn)
    return result, dict(before=PIN, after=sha(result), input_bytes=len(raw), output_bytes=len(result),
                        preservation=verification, changes=edit.report)
