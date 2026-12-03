#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <windows.h>

// Resolve these three slots against the exact client at build time.
extern "C" __declspec(naked) int __stdcall KXHandshakeRecv(SOCKET,char*,int,int) {
    __asm {mov eax,0x4b584831}
    __asm {jmp dword ptr [eax]}
}
extern "C" __declspec(naked) int __stdcall KXHandshakeLastError() {
    __asm {mov eax,0x4b584832}
    __asm {jmp dword ptr [eax]}
}
extern "C" __declspec(naked) void __stdcall KXHandshakeNativeClose(void*) {
    __asm {push esi}
    __asm {mov esi,[esp+8]}
    // The original IsValid is precisely socket != INVALID_SOCKET. Resume at
    // its return test, after the public close's fragment-cleanup entry.
    __asm {cmp dword ptr [esi+4],-1}
    __asm {setne al}
    __asm {mov edx,0x4b584833}
    __asm {call edx}
    __asm {pop esi}
    __asm {ret 4}
}
namespace {
struct Partial {
    Partial* next;
    void* object;
    SOCKET socket;
    DWORD thread;
    unsigned have;
    char data[256];
};
Partial* head;
SRWLOCK lock=SRWLOCK_INIT;
volatile LONG pumpOwner;
template<typename T> T& field(void* object,unsigned offset) {
    return *reinterpret_cast<T*>(static_cast<char*>(object)+offset);
}
Partial** find(void* object) {
    Partial** slot=&head;
    while (*slot && (*slot)->object!=object) slot=&(*slot)->next;
    return slot;
}
void drop(Partial** slot) {
    Partial* part=*slot;
    *slot=part->next;
    SecureZeroMemory(part,sizeof(*part));
    HeapFree(GetProcessHeap(),0,part);
}
void closePending(void* object) {
    field<int>(object,0x14)=0;
    KXHandshakeNativeClose(object);
}
}
extern "C" void __stdcall KXHandshakeForget(void* object) {
    DWORD error=GetLastError();
    AcquireSRWLockExclusive(&lock);
    Partial** slot=find(object);
    if (*slot) drop(slot);
    ReleaseSRWLockExclusive(&lock);
    SetLastError(error);
}
extern "C" int __stdcall KXHandshakePoll(void* object,char* output) {
    AcquireSRWLockExclusive(&lock);
    SOCKET socket=field<SOCKET>(object,4);
    Partial** slot=find(object);
    if (*slot && (*slot)->socket!=socket) {
        drop(slot);
        slot=find(object);
    }
    if (!*slot) {
        *slot=static_cast<Partial*>(HeapAlloc(GetProcessHeap(),HEAP_ZERO_MEMORY,sizeof(Partial)));
        if (*slot) {
            (*slot)->object=object;
            (*slot)->socket=socket;
            (*slot)->thread=GetCurrentThreadId();
        }
    }
    Partial* part=*slot;
    int error=part ? 0 : WSAENOBUFS;
    bool closed=false;
    if (part) {
        for (unsigned read=0;read<16 && part->have<sizeof(part->data);++read) {
            unsigned remaining=sizeof(part->data)-part->have;
            int received=KXHandshakeRecv(socket,part->data+part->have,remaining,0);
            if (received<=0) {
                if (received==0) closed=true;
                else {
                    error=KXHandshakeLastError();
                    if (error==WSAEWOULDBLOCK || error==WSAEINTR) error=0;
                }
                break;
            }
            if (static_cast<unsigned>(received)>remaining) {
                error=WSAEMSGSIZE;
                break;
            }
            part->have+=received;
        }
    }
    int result=0;
    if (closed || error) {
        if (part) drop(slot);
        closePending(object);
        result=-1;
    } else if (part->have==sizeof(part->data)) {
        for (unsigned i=0;i<sizeof(part->data);++i) output[i]=part->data[i];
        drop(slot);
        result=1;
    }
    ReleaseSRWLockExclusive(&lock);
    if (result<0) WSASetLastError(error);
    return result;
}
extern "C" void __stdcall KXHandshakeAbortThread() {
    DWORD thread=GetCurrentThreadId();
    AcquireSRWLockExclusive(&lock);
    Partial** slot=&head;
    while (*slot) {
        if ((*slot)->thread!=thread) {
            slot=&(*slot)->next;
            continue;
        }
        void* object=(*slot)->object;
        SOCKET expected=(*slot)->socket;
        drop(slot);
        if (field<SOCKET>(object,4)==expected) closePending(object);
    }
    ReleaseSRWLockExclusive(&lock);
}
extern "C" BOOL __stdcall KXLoginWait(DWORD milliseconds) {
    BOOL keep=TRUE;
    LONG thread=static_cast<LONG>(GetCurrentThreadId());
    if (InterlockedCompareExchange(&pumpOwner,thread,0)==0) {
        MSG message;
        for (unsigned i=0;i<32 && PeekMessageW(&message,nullptr,0,0,PM_REMOVE);++i) {
            if (message.message==WM_QUIT) {
                PostQuitMessage(static_cast<int>(message.wParam));
                keep=FALSE;
                break;
            }
            TranslateMessage(&message);
            DispatchMessageW(&message);
        }
        InterlockedExchange(&pumpOwner,0);
    }
    if (keep) Sleep(milliseconds);
    return keep;
}
