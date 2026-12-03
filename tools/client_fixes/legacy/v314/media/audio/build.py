from pathlib import Path
import sys, hashlib, json

work=Path(__file__).resolve().parent
root=work.parents[3]
sys.path.insert(0,str(root/".bug-work/repair-20261201/audio/source"))
from audio import transform

source=next((root/"更新文件").glob("V3.13-*/Bin/ALAudio.dll"))
pin="2d9e9c2b76c0b8fbd6e4b499349b8fa3dc18e651a644868fec619cf04f2cef6e"
hooks=[
    ("Initialize the last rewind position in the existing decoder call frame",0x30b8,
     "85f60f8486000000","""
        mov dword ptr [esp+0x38],-1
        test esi,esi
        jz 0x3146
        jmp 0x30c0
    """),
    ("Stop an unseekable or nonprogressing looping stream",0x310d,
     "83c40cff4728eb04","""
        add esp,12
        test eax,eax
        jnz finish
        cmp dword ptr [esp+0x38],ebx
        je finish
        mov dword ptr [esp+0x38],ebx
        inc dword ptr [edi+0x28]
        jmp 0x3119
    finish:
        mov dword ptr [edi+0x38],0
        jmp 0x312b
    """)
]
data,sites=transform(source.read_bytes(),pin,hooks,section_name=b".oggend")
target=work.parent/"candidate"/"ALAudio.dll"
target.parent.mkdir(exist_ok=True)
target.write_bytes(data)
(work/'build.json').write_text(json.dumps(dict(before=pin,after=hashlib.sha256(data).hexdigest(),sites=sites),indent=2))
