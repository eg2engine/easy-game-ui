// Embedded into the existing SEP image; no auxiliary client DLL is shipped.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stddef.h>
using B=unsigned char;
extern "C" void* __stdcall KXPoolReallocBody(void*,void*,unsigned,const wchar_t*);
extern "C" void __stdcall KXPoolFreeBody(void*,void*);
extern "C" void __stdcall KXPoolOOM(void* self,unsigned requested){
    DWORD error=GetLastError();
    MEMORYSTATUSEX status={};status.dwLength=sizeof(status);GlobalMemoryStatusEx(&status);
    SIZE_T largest=0,total=0;unsigned address=0x10000;
    while(address<0x80000000u){
        MEMORY_BASIC_INFORMATION region;
        if(!VirtualQuery(reinterpret_cast<void*>(address),&region,sizeof(region)))break;
        if(region.State==MEM_FREE){total+=region.RegionSize;if(region.RegionSize>largest)largest=region.RegionSize;}
        unsigned next=reinterpret_cast<unsigned>(region.BaseAddress)+region.RegionSize;
        if(next<=address)break;address=next;
    }
    wchar_t path[MAX_PATH];DWORD n=GetModuleFileNameW(nullptr,path,MAX_PATH);
    if(!n || n>=MAX_PATH)return;while(n && path[n-1]!=L'\\')--n;
    const wchar_t filename[]=L"MemoryPool.log";
    if(!n || n+sizeof(filename)/sizeof(wchar_t)>MAX_PATH)return;
    for(unsigned i=0;i<sizeof(filename)/sizeof(wchar_t);++i)path[n+i]=filename[i];
    HANDLE file=CreateFileW(path,FILE_APPEND_DATA,FILE_SHARE_READ|FILE_SHARE_WRITE,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(file==INVALID_HANDLE_VALUE)return;
    SYSTEMTIME time;GetLocalTime(&time);char line[512];
    auto counters=reinterpret_cast<unsigned*>(static_cast<B*>(self)+0x20664);
    int length=wsprintfA(line,"%04u-%02u-%02u %02u:%02u:%02u V3.1 pid=%lu tid=%lu VirtualAlloc failed requested=%u error=%lu pool_os=%u pool_used=%u live=%u free_virtual=%u largest_free=%u avail_virtual_kb=%lu avail_phys_kb=%lu\r\n",time.wYear,time.wMonth,time.wDay,time.wHour,time.wMinute,time.wSecond,GetCurrentProcessId(),GetCurrentThreadId(),requested,error,counters[0],counters[2],counters[4],static_cast<unsigned>(total),static_cast<unsigned>(largest),static_cast<DWORD>(status.ullAvailVirtual>>10),static_cast<DWORD>(status.ullAvailPhys>>10));
    DWORD written;if(length>0 && length<sizeof(line))WriteFile(file,line,length,&written,nullptr);CloseHandle(file);
    SetLastError(error);
}
extern "C" void* __stdcall KXPoolRealloc(void* self,void* pointer,unsigned size,const wchar_t* tag){
    auto cs=reinterpret_cast<CRITICAL_SECTION*>(static_cast<B*>(self)+0x20684);
    void* result=nullptr;
    EnterCriticalSection(cs);
    __try {
        unsigned oldBytes=0;unsigned* info=nullptr;
        if(pointer && size){
            auto address=reinterpret_cast<unsigned>(pointer);
            auto table=reinterpret_cast<B**>(static_cast<B*>(self)+0x25c)[address>>24];
            auto candidate=table+((address>>16)&255)*32;
            if(*reinterpret_cast<void**>(candidate+0x10)==static_cast<B*>(self)+0x250){info=reinterpret_cast<unsigned*>(candidate);oldBytes=*info;}
        }
        result=KXPoolReallocBody(self,pointer,size,tag);
        // Native big-block in-place realloc updates PoolInfo.Bytes but omits
        // the matching MemoryUsed delta; Free later subtracts the new size.
        if(info && result==pointer){
            auto used=reinterpret_cast<unsigned*>(static_cast<B*>(self)+0x2066c);
            *used+=*info-oldBytes;
            auto peak=reinterpret_cast<unsigned*>(static_cast<B*>(self)+0x20670);
            if(*used>*peak)*peak=*used;
        }
    }
    __finally {LeaveCriticalSection(cs);}
    return result;
}
extern "C" void __stdcall KXPoolFree(void* self,void* pointer){
    auto cs=reinterpret_cast<CRITICAL_SECTION*>(static_cast<B*>(self)+0x20684);
    EnterCriticalSection(cs);
    __try {KXPoolFreeBody(self,pointer);}
    __finally {LeaveCriticalSection(cs);}
}
// Replaced with PIC jumps to each original function's displaced prologue.
extern "C" __declspec(naked) void* __stdcall KXPoolReallocBody(void*,void*,unsigned,const wchar_t*){__asm {mov eax,0x4b58504c} __asm {int 3} __asm {ret 16}}
extern "C" __declspec(naked) void __stdcall KXPoolFreeBody(void*,void*){__asm {mov eax,0x4b58504c} __asm {int 3} __asm {ret 8}}
#pragma function(memset)
extern "C" void* __cdecl memset(void* destination,int value,size_t count){auto p=static_cast<volatile unsigned char*>(destination);while(count--)*p++=static_cast<unsigned char>(value);return destination;}
