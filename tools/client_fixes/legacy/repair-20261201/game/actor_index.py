from pathlib import Path
from localpkg import W, BASE
import json,sys
sys.path.append(str(Path(__file__).resolve().parents[2] / 'common'))
from ClientIssueNative.render import PatchImage
raw=(BASE/'Sephiroth.dll').read_bytes()
im=PatchImage('Sephiroth.dll',raw,'9d1e37d980407d01226120004deb4b9a14acab66cf2a0140ba75697b74153ab2')
assert im.pe.get_data(0x76418,6).hex()=='8b5808895db4'
assert im.pe.get_data(0x771e3,10).hex()=='b9f02c1c10e8d3edfCff'.lower()
assert im.pe.get_data(0x772fe,6).hex()=='8b86cc030000'
assert im.imports[b'?IsChildOf@UStruct@@QBEHPBV1@@Z']==0x11a164
assert next(s.address for s in im.pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name==b'?PrivateStaticClass@AMonsterServerInfo@@0VUClass@@A')==0x1c6b80
# The actor families share the live ServerInfo index. Keep unrelated map entities
# on the existing path. A genuine move-out unregisters the ID before a later enter.
def admit(pc):
    return f"""
        pushad
        call base
    base:
        pop edi
        lea edx,[eax-0xb0]
        cmp edx,9
        ja original
        mov ecx,0x28f
        bt ecx,edx
        jnc original
        lea ecx,[edi+{0x1c2cf0-(pc+6)}]
        cmp dword ptr [ecx+4],0
        je original
        lea edx,[ebp-0x4c]
        push edx
        call 0x45fc0
        test eax,eax
        jnz already_live
    original:
        popad
        cmp eax,0xb0
        jmp 0x764a4
    already_live:
        popad
        jmp 0x770b5
    """
im.hook(0x7649f,'3db0000000',im.emit('admit_actor_once',admit))
# Only monster corpses have the script timer that completes teardown.
def retire(pc):
    return f"""
        push edx
        call base
    base:
        pop edx
        test byte ptr [eax+0x948],1
        jz destroy_now
        push eax
        lea ecx,[edx+{0x1c6b80-(pc+6)}]
        push ecx
        mov ecx,[ebx+0x28]
        call dword ptr [edx+{0x11a164-(pc+6)}]
        test eax,eax
        pop eax
        pop edx
        jnz 0x77322
        jmp 0x7730d
    destroy_now:
        pop edx
        jmp 0x7730d
    """
im.hook(0x77304,'f68048090000017515',im.emit('keep_monster_corpse',retire))
out,report=im.finish()
(W/'output/Bin').mkdir(parents=True,exist_ok=True)
(W/'output/Bin/Sephiroth.dll').write_bytes(out)
(W/'occupants.json').write_text(json.dumps(report,indent=2))
