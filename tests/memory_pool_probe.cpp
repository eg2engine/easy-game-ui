// Private probe: executes the version-pinned SEP allocator, never the launcher.
#define _CRT_SECURE_NO_WARNINGS
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <vector>
#include <algorithm>
using B=unsigned char;
template<class T>T& F(void* p,unsigned n){return *(T*)((B*)p+n);}
static FILE* logFile;
static unsigned checks;
static B* image;
static void* allocator;
static volatile LONG workerDone;
static unsigned heldTests;
static void Check(bool v,const char* s){++checks;if(!v){fprintf(logFile,"FAIL %s\n",s);fflush(logFile);TerminateProcess(GetCurrentProcess(),81);}}
static void Log(const char* s){fprintf(logFile,"%s\n",s);fflush(logFile);}
using Alloc=void*(__thiscall*)(void*,unsigned,const wchar_t*);
using Resize=void*(__thiscall*)(void*,void*,unsigned,const wchar_t*);
using Free=void(__thiscall*)(void*,void*);
static Alloc alloc;
static Resize resize;
static Free release;
static DWORD raceThread;
static HANDLE raceReached,raceResume;
static void* raceContinuation;
static void __stdcall RacePause(){if(GetCurrentThreadId()==raceThread){SetEvent(raceReached);WaitForSingleObject(raceResume,5000);}}
__declspec(naked) static void RaceGate(){__asm {mov eax,dword ptr [esi+14h]} __asm {pushfd} __asm {pushad} __asm {call RacePause} __asm {popad} __asm {popfd} __asm {mov dword ptr [ebx],eax} __asm {jmp raceContinuation}}
static B* Map(const wchar_t* path,bool rebase){
    FILE* f;_wfopen_s(&f,path,L"rb");Check(f!=nullptr,"open pinned SEP image");fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);std::vector<B> raw(n);Check(fread(raw.data(),1,n,f)==(size_t)n,"read image");fclose(f);
    auto nt=(IMAGE_NT_HEADERS32*)(raw.data()+((IMAGE_DOS_HEADER*)raw.data())->e_lfanew);
    Check(!rebase,"source executable has stripped relocations; preserve its fixed base");
    // Real image mapping registers its SafeSEH metadata with the OS. No entry
    // point or static initializers run under DONT_RESOLVE_DLL_REFERENCES.
    B* base=(B*)LoadLibraryExW(path,nullptr,DONT_RESOLVE_DLL_REFERENCES);Check(base!=nullptr,"Windows maps private executable without entry or DLL initialization");
    Check((DWORD)base==nt->OptionalHeader.ImageBase,"original fixed image base preserved");
    LONG delta=(LONG)(base-nt->OptionalHeader.ImageBase);auto dir=nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_BASERELOC];
    if(delta)for(DWORD at=dir.VirtualAddress;at<dir.VirtualAddress+dir.Size;){auto block=(IMAGE_BASE_RELOCATION*)(base+at);if(!block->SizeOfBlock)break;auto entries=(WORD*)(block+1);for(unsigned i=0;i<(block->SizeOfBlock-8)/2;++i)if((entries[i]>>12)==IMAGE_REL_BASED_HIGHLOW)F<DWORD>(base,block->VirtualAddress+(entries[i]&0xfff))+=delta;at+=block->SizeOfBlock;}
    auto descriptors=(IMAGE_IMPORT_DESCRIPTOR*)(base+nt->OptionalHeader.DataDirectory[1].VirtualAddress);
    for(auto d=descriptors;d->Name;++d){const char* lib=(char*)base+d->Name;
        // Exclude launcher/protection DLL initialization and unused UI imports.
        if(_stricmp(lib,"Core.dll") && _stricmp(lib,"KERNEL32.dll") && _stricmp(lib,"MSVCR90.dll") && _stricmp(lib,"USER32.dll"))continue;
        auto module=GetModuleHandleA(lib);if(!module)module=LoadLibraryA(lib);Check(module!=nullptr,"resolve allocator runtime only");
        auto names=(DWORD*)(base+d->OriginalFirstThunk);auto slots=(DWORD*)(base+d->FirstThunk);
        for(unsigned i=0;names[i];++i){const char* name=names[i]&0x80000000?(const char*)(names[i]&0xffff):(char*)base+names[i]+2;DWORD old,ignored;Check(!!VirtualProtect(slots+i,4,PAGE_READWRITE,&old),"resolve private IAT");slots[i]=(DWORD)GetProcAddress(module,name);VirtualProtect(slots+i,4,old,&ignored);Check(slots[i]!=0,"resolve runtime import");}
    }
    return base;
}
static DWORD WINAPI FreeWorker(void* p){release(allocator,p);InterlockedExchange(&workerDone,1);return 0;}
struct ResizeArgs{void* p;unsigned size;void* result;};
static DWORD WINAPI ResizeWorker(void* p){auto a=(ResizeArgs*)p;a->result=resize(allocator,a->p,a->size,L"PoolProbe");InterlockedExchange(&workerDone,1);return 0;}
static bool LockTrial(bool reallocating,bool inPlace){
    void* p=alloc(allocator,320,L"PoolProbe");Check(p!=nullptr,"fixture allocate");memset(p,0x5a,320);
    auto cs=(CRITICAL_SECTION*)((B*)allocator+0x20684);EnterCriticalSection(cs);workerDone=0;
    ResizeArgs args={p,inPlace?319u:500u,nullptr};HANDLE thread=CreateThread(nullptr,0,reallocating?ResizeWorker:FreeWorker,reallocating?(void*)&args:p,0,nullptr);Check(thread!=nullptr,"start isolated operation");
    DWORD waited=WaitForSingleObject(thread,120);bool respected=waited==WAIT_TIMEOUT && workerDone==0;
    LeaveCriticalSection(cs);Check(WaitForSingleObject(thread,5000)==WAIT_OBJECT_0,"operation finishes after releasing lock");CloseHandle(thread);
    if(reallocating){Check(args.result!=nullptr,"realloc result");Check(((B*)args.result)[0]==0x5a && ((B*)args.result)[318]==0x5a,"realloc payload");release(allocator,args.result);}
    ++heldTests;fprintf(logFile,"LOCK_TEST op=%s in_place=%d respected=%d\n",reallocating?"Realloc":"Free",inPlace,respected);fflush(logFile);return respected;
}
static void LostFreeTrial(bool candidate){
    void* a=alloc(allocator,320,L"RaceA");void* b=alloc(allocator,320,L"RaceB");void* survivor=alloc(allocator,320,L"Survivor");
    Check(((DWORD)a>>16)==((DWORD)b>>16) && ((DWORD)a>>16)==((DWORD)survivor>>16),"race fixtures share a native pool");
    B* site=image+0x5ff9;B oldBytes[5];memcpy(oldBytes,site,5);Check(!memcmp(oldBytes,"\x8b\x46\x14\x89\x03",5),"exact native freelist load/store");
    DWORD old,ignored;Check(!!VirtualProtect(site,5,PAGE_EXECUTE_READWRITE,&old),"private scheduling fixture");raceContinuation=image+0x5ffe;
    site[0]=0xe9;F<LONG>(site,1)=(B*)&RaceGate-site-5;FlushInstructionCache(GetCurrentProcess(),site,5);
    raceReached=CreateEventW(nullptr,TRUE,FALSE,nullptr);raceResume=CreateEventW(nullptr,TRUE,FALSE,nullptr);
    HANDLE first=CreateThread(nullptr,0,FreeWorker,a,CREATE_SUSPENDED,&raceThread);Check(first!=nullptr,"first native free thread");ResumeThread(first);
    Check(WaitForSingleObject(raceReached,5000)==WAIT_OBJECT_0,"first free paused after reading shared freelist");
    HANDLE second=CreateThread(nullptr,0,FreeWorker,b,0,nullptr);Check(second!=nullptr,"second native free thread");DWORD secondWait=WaitForSingleObject(second,120);
    Check(secondWait==(candidate?WAIT_TIMEOUT:WAIT_OBJECT_0),"candidate excludes second free while baseline permits interleaving");
    SetEvent(raceResume);Check(WaitForSingleObject(first,5000)==WAIT_OBJECT_0 && WaitForSingleObject(second,5000)==WAIT_OBJECT_0,"both native frees complete");
    raceThread=0;CloseHandle(first);CloseHandle(second);CloseHandle(raceReached);CloseHandle(raceResume);
    memcpy(site,oldBytes,5);FlushInstructionCache(GetCurrentProcess(),site,5);VirtualProtect(site,5,old,&ignored);
    DWORD address=(DWORD)survivor;B* info=F<B*>(allocator,0x25c+(address>>24)*4)+((address>>16)&255)*32;
    bool foundA=false,foundB=false;void* node=F<void*>(info,0x14);
    for(unsigned i=0;node && i<2048;++i){if(node==a)foundA=true;if(node==b)foundB=true;node=*(void**)node;}
    fprintf(logFile,"FREELIST_INTERLEAVING returned_A=%d returned_B=%d expected_B=%d\n",foundA,foundB,candidate);fflush(logFile);
    Check(foundA && foundB==candidate,"baseline loses a free block; candidate retains both");
    release(allocator,survivor);
}
static volatile LONG stressFailed;
static DWORD WINAPI Stress(void* context){
    struct Slot{B* p;unsigned size;B value;};Slot slots[48]={};
    unsigned random=(unsigned)context*1234567+17;
    auto next=[&](){random=random*1664525+1013904223;return random;};
    auto verify=[&](Slot& s){if(!s.p)return true;unsigned n=std::min(s.size,64u);for(unsigned j=0;j<n;++j)if(s.p[j]!=s.value || s.p[s.size-1-j]!=s.value)return false;return true;};
    auto fill=[&](Slot& s){unsigned n=std::min(s.size,64u);memset(s.p,s.value,n);memset(s.p+s.size-n,s.value,n);};
    for(unsigned i=0;i<20000 && !stressFailed;++i){
        Slot& s=slots[next()%48];if(!verify(s)){InterlockedExchange(&stressFailed,1);break;}
        unsigned choice=next()%4;
        if(s.p && choice==0){release(allocator,s.p);s={};continue;}
        unsigned size=1+next()%131072;
        if(!s.p){s.p=(B*)alloc(allocator,size,L"PoolStress");s.size=size;s.value=(B)next();}
        else {unsigned oldSize=s.size;B oldValue=s.value;s.p=(B*)resize(allocator,s.p,size,L"PoolStress");unsigned preserved=std::min(std::min(size,oldSize),64u);for(unsigned j=0;j<preserved;++j)if(s.p[j]!=oldValue)InterlockedExchange(&stressFailed,1);s.size=size;}
        if(!s.p){InterlockedExchange(&stressFailed,1);break;}fill(s);
    }
    for(auto& s:slots)if(s.p){if(!verify(s))InterlockedExchange(&stressFailed,1);release(allocator,s.p);}
    return 0;
}
static void __stdcall ThrowFree(void*,void*){RaiseException(0xe042504c,0,0,nullptr);}
static void* __stdcall ThrowResize(void*,void*,unsigned,const wchar_t*){RaiseException(0xe042504c,0,0,nullptr);return nullptr;}
static bool CatchFree(){__try{release(allocator,nullptr);}__except(GetExceptionCode()==0xe042504c?EXCEPTION_EXECUTE_HANDLER:EXCEPTION_CONTINUE_SEARCH){return true;}return false;}
static bool CatchResize(){__try{resize(allocator,nullptr,0,L"ExceptionProbe");}__except(GetExceptionCode()==0xe042504c?EXCEPTION_EXECUTE_HANDLER:EXCEPTION_CONTINUE_SEARCH){return true;}return false;}
static bool CatchResizeLive(void* p,unsigned size){__try{resize(allocator,p,size,L"ExceptionProbe");}__except(GetExceptionCode()==0xe042504c?EXCEPTION_EXECUTE_HANDLER:EXCEPTION_CONTINUE_SEARCH){return true;}return false;}
static bool CatchDirect(){__try{RaiseException(0xe042504c,0,0,nullptr);}__except(GetExceptionCode()==0xe042504c?EXCEPTION_EXECUTE_HANDLER:EXCEPTION_CONTINUE_SEARCH){return true;}return false;}
static void ExceptionTrials(){
    unsigned freeBody=0,resizeBody=0,oom=0;FILE* f=fopen("pool-rvas.txt","rb");Check(f!=nullptr,"open exact candidate wrapper RVAs");Check(fscanf(f,"%x %x %x",&freeBody,&resizeBody,&oom)==3,"read exact wrapper RVAs");fclose(f);
    SetLastError(ERROR_NOT_ENOUGH_MEMORY);((void(__stdcall*)(void*,unsigned))(image+oom))(allocator,8388608);Check(GetLastError()==ERROR_NOT_ENOUGH_MEMORY,"diagnostic preserves original allocation error");
    f=fopen("MemoryPool.log","rb");Check(f!=nullptr,"failure diagnostic created in private executable directory");fseek(f,0,SEEK_END);long n=ftell(f);fseek(f,n>1024?n-1024:0,SEEK_SET);char diagnostic[1025]={};fread(diagnostic,1,1024,f);fclose(f);Check(strstr(diagnostic,"V3.1") && strstr(diagnostic,"requested=8388608") && strstr(diagnostic,"largest_free="),"diagnostic records request and address-space evidence");
    for(unsigned i=0;i<2;++i){
        B* site=image+(i?resizeBody:freeBody);B original[5];memcpy(original,site,5);DWORD old,ignored;Check(!!VirtualProtect(site,5,PAGE_EXECUTE_READWRITE,&old),"inject private exception fixture");
        site[0]=0xe9;F<LONG>(site,1)=(B*)(i?(void*)&ThrowResize:(void*)&ThrowFree)-site-5;FlushInstructionCache(GetCurrentProcess(),site,5);
        for(unsigned n=0;n<50;++n){Check(i?CatchResize():CatchFree(),"original exception reaches caller");Check(((CRITICAL_SECTION*)((B*)allocator+0x20684))->RecursionCount==0,"finally releases shared lock on exception");}
        void* live=nullptr;
        if(i){live=alloc(allocator,100000,L"ExceptionOld");memset(live,0x6b,100000);Check(CatchResizeLive(live,200000),"growth exception propagates");Check(((B*)live)[0]==0x6b && ((B*)live)[99999]==0x6b,"failed growth leaves original allocation intact");Check(((CRITICAL_SECTION*)((B*)allocator+0x20684))->RecursionCount==0,"growth exception unlocks");}
        memcpy(site,original,5);FlushInstructionCache(GetCurrentProcess(),site,5);VirtualProtect(site,5,old,&ignored);
        if(live)release(allocator,live);
    }
    Check(LockTrial(false,false) && LockTrial(true,true),"allocator remains usable after exception unwinds");
    Log("EXCEPTION_PASS propagated=101 finally_unlocked=101 original_growth_block_preserved=1");
}
static void Boundaries(){
    const unsigned sizes[]={0,1,7,8,9,15,16,31,32,255,256,319,320,321,4095,4096,32767,32768,32769,65535,65536,100248,8388608};
    for(unsigned oldSize:sizes)for(unsigned newSize:sizes){
        B* p=(B*)alloc(allocator,oldSize,L"Boundary");Check(p!=nullptr,"native zero/small/large malloc");if(oldSize)memset(p,0x53,oldSize);
        B* q=(B*)resize(allocator,p,newSize,L"Boundary");
        if(!newSize){Check(q==nullptr,"zero realloc frees and returns null");continue;}
        Check(q!=nullptr,"boundary realloc result");unsigned preserved=std::min(oldSize,newSize);bool intact=true;for(unsigned j=0;j<preserved;++j)if(q[j]!=0x53){intact=false;break;}Check(intact,"full resized payload preserved");release(allocator,q);
    }
    B* survivor=(B*)alloc(allocator,320,L"PressureSurvivor");memset(survivor,0x63,320);unsigned before=F<unsigned>(allocator,0x20664);
    for(unsigned i=0;i<200;++i){B* p=(B*)resize(allocator,nullptr,8388608,L"8MBTextureLikeArray");Check(p!=nullptr,"8 MB allocation");p[0]=0x2a;p[8388607]=0x6b;release(allocator,p);Check(F<unsigned>(allocator,0x20664)==before,"8 MB pages returned with another pool alive");Check(survivor[0]==0x63 && survivor[319]==0x63,"live small block not reclaimed");}
    release(allocator,survivor);Log("BOUNDARY_PASS size_pairs=529 repeated_8MB_cycles=200 live_survivor_preserved=1");
}
extern "C" __declspec(dllexport) int __cdecl RunProbe(){
    logFile=fopen("memory-pool-native.txt","wb");if(!logFile)return 80;
    Check(CatchDirect(),"probe caller SEH catch works");Log("DIRECT_SEH_CATCH_PASS");
    bool candidate=wcsstr(GetCommandLineW(),L"-candidate")!=nullptr,rebase=wcsstr(GetCommandLineW(),L"-rebase")!=nullptr;
    image=Map(candidate?L"SEP.poolfix.exe":L"SEP.baseline.exe",rebase);
    allocator=VirtualAlloc(nullptr,0x20700,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);Check(allocator!=nullptr,"allocator instance");F<void*>(allocator,0)=image+0x20fec;
    auto core=GetModuleHandleW(L"Core.dll");auto ctor=(void*(__thiscall*)(void*))GetProcAddress(core,"??0FCriticalSection@@QAE@XZ");Check(ctor!=nullptr,"original critical section constructor");ctor((B*)allocator+0x20684);
    ((void(__thiscall*)(void*))(image+0x3fe0))(allocator);
    auto table=(void**)(image+0x20fec);alloc=(Alloc)table[0];resize=(Resize)table[1];release=(Free)table[2];
    bool freeLock=LockTrial(false,false),sameLock=LockTrial(true,true),moveLock=LockTrial(true,false);
    Check(candidate?(freeLock&&sameLock&&moveLock):(!freeLock&&!sameLock&&moveLock),"baseline race evidence / candidate shared-lock behavior");
    void* big=alloc(allocator,100000,L"Accounting");void* shrunk=resize(allocator,big,90000,L"Accounting");Check(shrunk==big,"real large block shrinks in place");release(allocator,shrunk);
    fprintf(logFile,"INPLACE_ACCOUNTING used_after_free=%u\n",F<unsigned>(allocator,0x2066c));fflush(logFile);
    Check(F<unsigned>(allocator,0x2066c)==(candidate?0u:10000u),"baseline accounting mismatch / candidate balanced in-place size change");
    LostFreeTrial(candidate);
    if(candidate)ExceptionTrials();
    Boundaries();
    if(wcsstr(GetCommandLineW(),L"-stress")){
        HANDLE threads[4];for(unsigned i=0;i<4;++i)threads[i]=CreateThread(nullptr,0,Stress,(void*)(i+1),0,nullptr);
        Check(WaitForMultipleObjects(4,threads,TRUE,60000)==WAIT_OBJECT_0,"parallel native allocation stress completes");for(auto h:threads)CloseHandle(h);
        Check(stressFailed==0,"parallel data and realloc preservation");Log("STRESS_PASS threads=4 operations=80000 payload_verified=1");
    }
    fprintf(logFile,"COUNTERS live=%u os=%u used=%u\n",F<unsigned>(allocator,0x20674),F<unsigned>(allocator,0x20664),F<unsigned>(allocator,0x2066c));fflush(logFile);
    Check(F<unsigned>(allocator,0x20674)==0 && F<unsigned>(allocator,0x20664)==0,"all test objects/pool pages returned");
    if(candidate)Check(F<unsigned>(allocator,0x2066c)==0,"all byte accounting returned to zero");
    fprintf(logFile,"POOL_PROBE_PASS candidate=%d rebase=%d checks=%u lock_cases=%u\n",candidate,rebase,checks,heldTests);fflush(logFile);TerminateProcess(GetCurrentProcess(),0);return 0;
}
