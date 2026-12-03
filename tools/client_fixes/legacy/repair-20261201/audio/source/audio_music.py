"""Keep the private backend buffer's own cache index and its exclusive voice.

The cache is unordered. Moving its last element preserves existing membership
and updates one index. Original backend copy operations conservatively retain
shared buffers under the original cache lifetime.
"""


def music_hooks():
    # FALSoundBuffer is private to this binary, constructed at one heap site.
    # Its trailing fields are cache index and exclusive voice, respectively.
    # A voice of -1 denotes ordinary/shared, 0 an unbound stream and -2 a
    # detached stream being destroyed directly by its last exclusive voice.
    hooks = [
        ("Allocate private cache and source metadata", 0x7342, "6a24ffd08bc8",
         "push 0x2c; call eax; mov ecx,eax; jmp 0x7348"),
        ("Initialize the cache index and conservative lifetime", 0x70e7, "89461c894620",
         "mov [esi+0x1c],eax; mov [esi+0x20],eax; mov dword ptr [esi+0x24],-1; "
         "mov dword ptr [esi+0x28],-1; jmp 0x70ed"),
        ("Record a newly registered stream's cache position", 0x75c6, "893c8189770c",
         "mov [ecx+eax*4],edi; mov [edi+0x24],eax; mov dword ptr [edi+0x28],0; "
         "mov [edi+0xc],esi; jmp 0x75cc"),
        ("Record a voice packet buffer's cache position", 0x7730, "8b0f8b7dec",
         "mov ecx,[edi]; mov edi,[ebp-0x14]; mov [edi+0x24],eax; jmp 0x7735"),
        ("Record a WAV buffer's cache position", 0x795b, "e880f0ffff",
         "call 0x69e0; mov [edi+0x24],eax; jmp 0x7960"),
        ("Associate exclusive streams with the actual voice", 0x7dcb, "894e748b13",
         """
            cmp dword ptr [ecx+0x28],0
            je assign
            cmp dword ptr [ecx+0x28],esi
            je original
            mov dword ptr [ecx+0x28],-1
            jmp original
         assign:
            mov [ecx+0x28],esi
         original:
            mov [esi+0x74],ecx
            mov edx,[ebx]
            jmp 0x7dd0
         """),
        ("Detach an exclusive stream after stopping the backend voice", 0x4c62,
         "897e74897e04897e6c897e08897e18897e34", """
            mov ebx,[esi+0x74]
            mov [esi+0x74],edi
            mov [esi+4],edi
            mov [esi+0x6c],edi
            mov [esi+8],edi
            mov [esi+0x18],edi
            mov [esi+0x34],edi
            test ebx,ebx
            jz 0x4c74
            cmp [ebx+0x28],esi
            jne 0x4c74
            mov edx,[ebx]
            mov ecx,[ebx+0x24]
            cmp ecx,[edx+0xac]
            jae 0x4c74
            mov edi,[edx+0xa8]
            cmp [edi+ecx*4],ebx
            jne 0x4c74
            mov eax,[edx+0xac]
            dec eax
            cmp eax,ecx
            je remove_last
            mov esi,[edi+eax*4]
            mov [edi+ecx*4],esi
            mov [esi+0x24],ecx
         remove_last:
            mov dword ptr [edi+eax*4],0
            mov [edx+0xac],eax
            mov dword ptr [ebx+0x24],-1
            mov dword ptr [ebx+0x28],-2
            mov ecx,ebx
            push 1
            call 0x71d0
            jmp 0x4c74
         """),
        ("Release detached streaming buffers together after unbinding", 0x6b48,
         "395e147425", """
            cmp dword ptr [esi+0x28],-2
            jne ordinary
            LOAD_BASE
            push dword ptr [esi+0x10]
            push dword ptr [esi+0x14]
            call dword ptr [edx+0x17384]
            add esp,8
            mov [esi+0x14],ebx
            jmp 0x6b8e
         ordinary:
            mov dword ptr [esi+0x28],-1
            cmp [esi+0x14],ebx
            je 0x6b72
            jmp 0x6b4d
         """),
        ("Finish an exclusive stream at the decoder's original EOF event", 0x690f,
         "83c40485ff74af", """
            add esp,4
            mov eax,[esi+0x74]
            cmp [eax+0x28],esi
            jne original
            test edi,edi
            jz stop_only
            cmp dword ptr [edi+0x34],0
            je stop_only
            mov ecx,[eax+0xc]
            mov edx,[ecx]
            call dword ptr [edx+0xa4]
            test al,8
            jnz stop_only
            LOAD_BASE
            push edx
            mov ecx,[esi+0x74]
            mov ecx,[ecx+0xc]
            call dword ptr [edx+0xb200]
            push eax
            mov ecx,esi
            call 0x4c10
            pop eax
            pop edx
            push 0
            push eax
            mov ecx,[edi+0x34]
            call dword ptr [edx+0xb2b0]
            jmp 0x68c5
         stop_only:
            mov ecx,esi
            call 0x4c10
            jmp 0x68c5
         original:
            test edi,edi
            je 0x68c5
            jmp 0x6916
         """),
    ]
    # A copied voice or copied cache no longer has exclusive lifetime.
    for label, site in (("constructor", 0x15b1), ("assignment", 0x15db)):
        hooks.append((f"Preserve shared stream on voice {label}", site, "8b57745f895674",
                      f"mov edx,[edi+0x74]; cmp edi,esi; je done; test edx,edx; jz done; "
                      f"mov dword ptr [edx+0x28],-1; done: pop edi; mov [esi+0x74],edx; jmp {site+7:#x}"))
    for site, old, source, end in (
        (0x18ac, "8b0cba8908", "mov ecx,[edx+edi*4]; mov [eax],ecx", 0x18b1),
        (0x1c6f, "8b14b98910", "mov edx,[ecx+edi*4]; mov [eax],edx", 0x1c74),
    ):
        copied = "ecx" if site == 0x18ac else "edx"
        hooks.append(("Retain a buffer copied into another cache", site, old,
                      f"{source}; test {copied},{copied}; jz done; mov dword ptr [{copied}+0x28],-1; done: jmp {end:#x}"))
    # The legacy Flush/NoteDestroy loops already revisit their removed slot.
    for site, old, end in ((0x7290, "8bc66a01508bcb4ee8f3a6ffff", 0x729d),
                           (0x7a6e, "8bc66a01508bcb4ee8159fffff", 0x7a7b)):
        hooks.append(("Update the moved buffer's known position during normal cache removal", site, old,
                      f"""
                        mov eax,[ebx+4]
                        dec eax
                        cmp eax,esi
                        je remove_last
                        mov edx,[ebx]
                        mov ecx,[edx+eax*4]
                        mov [edx+esi*4],ecx
                        mov [ecx+0x24],esi
                      remove_last:
                        push 1
                        push eax
                        mov ecx,ebx
                        dec esi
                        call 0x1990
                        jmp {end:#x}
                      """))
    return hooks
