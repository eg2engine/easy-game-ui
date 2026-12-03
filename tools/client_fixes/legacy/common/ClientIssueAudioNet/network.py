"""Release sockets while they are still owned by the networking operation."""
from audio import transform


IPDRV_HASH = "26637107091f0639d6f28b83fddafa5163d74eaeb0bd90e5c15093f399864a08"


def socket_hooks():
    udp_cleanup = """
        mov eax,-1
        xchg [esi+0x18],eax
        push eax
        call 0x18376
        jmp 0x7484
    """
    hooks = [
        ("UDP broadcast-option rollback", 0x74f4, "895e18eb8b", udp_cleanup),
        ("UDP bind rollback", 0x7576, "c74618ffffffff", udp_cleanup),
        ("Return the accepted socket when no receive slot is available", 0x1425e,
         "83c4108b4df4", """
            add esp,16
            push ebx
            call 0x18376
            jmp 0x141c1
         """),
        ("Return the accepted socket when the receiving actor cannot be used", 0x1439b,
         "83c40c8b4df4", """
            add esp,12
            push ebx
            call 0x18376
            jmp 0x141c1
         """),
        ("Replace a listener only after its new socket is listening", 0x6581,
         "6a068bf1b802000000", """
            LOAD_BASE
            mov esi,ecx
            cmp dword ptr [esi+0x44],1
            jne original
            cmp dword ptr [esi+0x18],-1
            je original
            mov eax,[ebp+8]
            test eax,eax
            jz prepare
            cmp eax,[esi+0x14]
            je finished
        prepare:
            mov edi,edx
            push 6
            push 1
            push 2
            call 0x183c4
            cmp eax,-1
            je finished
            mov ebx,eax
            push ebx
            call 0x17b70
            add esp,4
            push 1
            push ebx
            call 0x17ba0
            add esp,8
            sub esp,16
            mov dword ptr [esp],2
            mov dword ptr [esp+8],0
            mov dword ptr [esp+12],0
            movzx eax,word ptr [ebp+8]
            push eax
            call 0x18382
            mov word ptr [esp+2],ax
            mov eax,[edi+0x1d2d4]
            push dword ptr [eax]
            call 0x1ca0
            add esp,4
            mov [esp+4],eax
            mov eax,esp
            push 16
            push eax
            push ebx
            call 0x1838e
            cmp eax,-1
            je failed
            push 200
            push ebx
            call 0x183e8
            cmp eax,-1
            je failed
            mov ecx,[esp]
            mov eax,[esp+4]
            mov [esi+4],ecx
            mov [esi+8],eax
            mov eax,[ebp+8]
            mov [esi+0x14],eax
            xchg [esi+0x18],ebx
        failed:
            add esp,16
            push ebx
            call 0x18376
        finished:
            mov ecx,[ebp-0xc]
            mov fs:[0],ecx
            pop edi
            pop esi
            pop ebx
            mov esp,ebp
            pop ebp
            ret 4
        original:
            push 6
            mov eax,2
            jmp 0x658a
         """),
        ("Release an accepted socket when its destination is the empty callback", 0x4f98,
         "8b42508bceffd0", """
            LOAD_BASE
            mov eax,[esi]
            mov eax,[eax+0x50]
            add edx,0x5c70
            cmp eax,edx
            jne delegated
            push dword ptr [esp+0x14]
            call 0x18376
            add esp,0x18
            jmp 0x4f9f
        delegated:
            mov ecx,esi
            call eax
            jmp 0x4f9f
        """),
    ]
    return hooks


def network(raw):
    return transform(raw, IPDRV_HASH, socket_hooks())
