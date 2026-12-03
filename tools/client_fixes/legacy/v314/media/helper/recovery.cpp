#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d9.h>
#include <new>
#include <cstring>

// All offsets are for the verified x86 V3.8 renderer/viewport ABI.
namespace {
static_assert(sizeof(void*) == 4, "EGClient is x86");
constexpr ULONGLONG retryDelay = 500;
constexpr wchar_t dirtyProperty[] = L"KX.D3D9.DisplayDirty";
// This client imports Direct3DCreate9 with 0x1f (Init+0x86).
// Use its exact SDK contract for both enumeration and the subsequent Init.
constexpr UINT clientSdk = 0x1f;

template<class T> T& field(void* object, size_t offset) {
    return *reinterpret_cast<T*>(static_cast<char*>(object) + offset);
}
template<class F> F method(void* object, size_t offset) {
    return field<F>(*static_cast<void**>(object), offset);
}
using ViewWindow = HWND (__thiscall*)(void*);
using Init = int (__thiscall*)(void*);
using Exit = void (__thiscall*)(void*, void*);
using SetRes = int (__thiscall*)(void*, void*, int, int, int, int, int, int);

struct Mode {
    int width{}, height{}, fullscreen{}, color{}, save{}, fake{};
};
struct Output {
    HMONITOR monitor{};
    UINT ordinal{};
    wchar_t device[CCHDEVICENAME]{};
    GUID identifier{};
    unsigned long long topology{};
    D3DFORMAT desktopFormat{};
};
struct Recovery {
    void* rd{};
    void* vp{};
    HWND hwnd{};
    Recovery* next{};
    Mode mode{};
    Output binding{};
    bool haveMode{}, haveBinding{};
    bool retryMode{}, rescan{true}, reinitialize{}, lost{};
    bool insideMode{}, rebinding{}, internalExit{}, deferred{}, replay{};
    bool uploadFailed{};
    unsigned uploadEpoch{}, modeEpoch{};
    ULONGLONG retryAt{}, checkNameAt{};
};
// Each renderer is used by its viewport thread. D3D can synchronously dispatch
// window messages, so no lock is held across any D3D or window operation.
struct ThreadState {
    Recovery* head{};
    IDirect3D9* initSnapshot{};
    unsigned failedFrames{};
    ~ThreadState() { while (head) { auto* next=head->next; delete head; head=next; } }
};
thread_local ThreadState local;

Recovery* get(void* rd, bool create) {
    for (auto* s=local.head; s; s=s->next) if (s->rd==rd) return s;
    if (!create || !rd) return nullptr;
    auto* s = new(std::nothrow) Recovery;
    if (s) { s->rd=rd; s->next=local.head; local.head=s; }
    return s;
}
HWND windowOf(void* vp) {
    if (!vp) return nullptr;
    return method<ViewWindow>(vp,0xB4)(vp);
}
bool owner(HWND hwnd) {
    return hwnd && GetWindowThreadProcessId(hwnd,nullptr)==GetCurrentThreadId();
}
void retire(Recovery* victim) {
    auto** link=&local.head;
    while (*link && *link!=victim) link=&(*link)->next;
    if (*link) {
        if (victim->uploadFailed) --local.failedFrames;
        *link=victim->next;
        delete victim;
    }
}
void schedule(Recovery& s) {
    s.retryAt=GetTickCount64()+retryDelay;
}
void attach(Recovery& s, void* vp, HWND hwnd) {
    if (s.vp!=vp || s.hwnd!=hwnd) {
        if (s.vp!=vp) s.haveMode=false;
        s.vp=vp; s.hwnd=hwnd;
        s.rescan=true;
    }
}
void primeDeferredViewport(const Recovery& s) {
    // TryRenderDevice keeps a deferred renderer. Give the main loop a usable
    // viewport size before the first successful native ResizeViewport.
    if (!s.vp || !s.haveMode || field<void*>(s.rd,0x4748)) return;
    RECT client{};
    if (s.hwnd) GetClientRect(s.hwnd,&client);
    int& width=field<int>(s.vp,0x9c);
    int& height=field<int>(s.vp,0xa0);
    if (width<=0) width=s.mode.width>0 ? s.mode.width : client.right;
    if (height<=0) height=s.mode.height>0 ? s.mode.height : client.bottom;
}
void hashBytes(unsigned long long& hash,const void* data,size_t size) {
    auto* bytes=static_cast<const unsigned char*>(data);
    for (size_t i=0;i<size;++i) { hash^=bytes[i]; hash*=1099511628211ULL; }
}
// Use both D3D's identifier and the HWND monitor. Ordinals and HMONITORs
// can be reused after a dock, disconnect, or primary display change.
bool enumerate(IDirect3D9* api,HMONITOR target,const MONITORINFOEXW& monitor,Output& out) {
    if (!api) return false;
    UINT count=api->GetAdapterCount();
    unsigned long long topology=14695981039346656037ULL;
    hashBytes(topology,&count,sizeof count);
    bool matched=false;
    for (UINT i=0;i<count;++i) {
        D3DADAPTER_IDENTIFIER9 id{};
        if (FAILED(api->GetAdapterIdentifier(i,0,&id))) return false;
        HMONITOR h=api->GetAdapterMonitor(i);
        hashBytes(topology,&id.DeviceIdentifier,sizeof id.DeviceIdentifier);
        hashBytes(topology,id.DeviceName,sizeof id.DeviceName);
        hashBytes(topology,&h,sizeof h);
        if (h!=target || matched) continue;
        wchar_t name[CCHDEVICENAME]{};
        if (!MultiByteToWideChar(CP_ACP,0,id.DeviceName,-1,name,CCHDEVICENAME) ||
            lstrcmpiW(name,monitor.szDevice)!=0) continue;
        D3DDISPLAYMODE desktop{};
        if (FAILED(api->GetAdapterDisplayMode(i,&desktop))) return false;
        out.monitor=h;out.ordinal=i;out.identifier=id.DeviceIdentifier;
        lstrcpynW(out.device,monitor.szDevice,CCHDEVICENAME);
        out.desktopFormat=desktop.Format;
        matched=true;
    }
    out.topology=topology;
    return matched;
}
bool sameOutput(const Output& a,const Output& b) {
    return a.monitor==b.monitor && a.ordinal==b.ordinal &&
        lstrcmpiW(a.device,b.device)==0 && IsEqualGUID(a.identifier,b.identifier) &&
        a.topology==b.topology && a.desktopFormat==b.desktopFormat;
}
bool canPrepare(Recovery& s, HMONITOR& monitor) {
    if (!owner(s.hwnd)) return false;
    if (RemovePropW(s.hwnd,dirtyProperty)) s.rescan=true;
    if (IsIconic(s.hwnd)) return false;
    monitor=MonitorFromWindow(s.hwnd,MONITOR_DEFAULTTONEAREST);
    if (!monitor) { s.rescan=true; return false; }
    if (s.haveBinding && monitor!=s.binding.monitor) s.rescan=true;
    const auto now=GetTickCount64();
    // A reconnected output can reuse the old HMONITOR. Also catch a renamed
    // display if Windows coalesces the notification across a mode transition.
    if (s.haveBinding && !s.rescan && now>=s.checkNameAt) {
        MONITORINFOEXW info{}; info.cbSize=sizeof(info);
        s.checkNameAt=now+1000;
        if (!GetMonitorInfoW(monitor,&info) || lstrcmpiW(s.binding.device,info.szDevice)!=0) s.rescan=true;
    }
    return now>=s.retryAt && !field<void*>(s.rd,0x4728);
}
bool rebind(Recovery& s,IDirect3D9* fresh,const Output& target) {
    D3DCAPS9 caps{};
    D3DDEVTYPE type=field<int>(s.vp,0xE0) ? D3DDEVTYPE_REF : D3DDEVTYPE_HAL;
    // Native Init first queries HAL even when the viewport requests REF.
    if (FAILED(fresh->GetDeviceCaps(target.ordinal,D3DDEVTYPE_HAL,&caps)) ||
        (type==D3DDEVTYPE_REF && FAILED(fresh->GetDeviceCaps(target.ordinal,type,&caps)))) return false;
    s.rebinding=true;
    s.internalExit=true;
    if (field<void*>(s.rd,0x4744) || field<void*>(s.rd,0x4748))
        method<Exit>(s.rd,0x8C)(s.rd,s.vp);
    s.internalExit=false;
    int& configured=field<int>(s.rd,0x4144);
    int saved=configured;
    configured=static_cast<int>(target.ordinal);
    fresh->AddRef(); // ownership passes to native Init through EDR_Create9
    auto* prior=local.initSnapshot;
    local.initSnapshot=fresh;
    int initialized=method<Init>(s.rd,0x84)(s.rd);
    if (local.initSnapshot) local.initSnapshot->Release();
    local.initSnapshot=prior;
    configured=saved;
    s.rebinding=false;
    s.reinitialize=!initialized || field<IDirect3D9*>(s.rd,0x4744)!=fresh ||
                   field<UINT>(s.rd,0x471c)!=target.ordinal;
    if (s.reinitialize) return false;
    s.retryMode=true;
    return true;
}
// Re-enumerate only after a window move, a topology notification or a lost
// device. The steady-state frame path just checks the window monitor.
bool prepare(Recovery& s,HMONITOR target) {
    if (s.haveBinding && !s.rescan && !s.reinitialize) return true;
    MONITORINFOEXW info{};
    info.cbSize=sizeof(info);
    if (!GetMonitorInfoW(target,&info)) { schedule(s); return false; }
    // On first SetRes reuse the initialized interface if its output already
    // matches. A notification or a retry must see a newly enumerated snapshot.
    auto* old=field<IDirect3D9*>(s.rd,0x4744);
    auto* fresh=Direct3DCreate9(clientSdk);
    Output output{};
    if (!enumerate(fresh,target,info,output)) {
        if (fresh) fresh->Release();
        s.rescan=true; schedule(s); return false;
    }
    bool replace=s.reinitialize || !old || field<UINT>(s.rd,0x471c)!=output.ordinal;
    if (!replace && (!s.haveBinding || s.rescan)) {
        Output initial{};
        replace=!enumerate(old,target,info,initial) || !sameOutput(initial,output);
    }
    if (!replace && s.haveBinding) replace=!sameOutput(s.binding,output);
    // A dirty notification received reentrantly during Init/SetRes stays on
    // the HWND and will be processed on the next safe frame.
    bool ready=!replace || rebind(s,fresh,output);
    fresh->Release();
    if (!ready) { s.rescan=true; schedule(s); return false; }
    s.binding=output; s.haveBinding=true; s.rescan=false;
    s.checkNameAt=GetTickCount64()+1000;
    if (replace) s.lost=false;
    return true;
}
}

extern "C" IDirect3D9* __cdecl EDR_Create9(unsigned sdk) {
    if (local.initSnapshot && sdk==clientSdk) {
        auto* prepared=local.initSnapshot; local.initSnapshot=nullptr; return prepared;
    }
    return Direct3DCreate9(sdk);
}
extern "C" int __cdecl EDR_DriverBeforeSetRes(void* rd,void* vp,int x,int y,int full,int color,int save,int fake) {
    HWND hwnd=windowOf(vp);
    if (hwnd && !owner(hwnd)) return 0;
    auto* s=get(rd,true);
    if (!s || s->insideMode || s->rebinding) return 0;
    attach(*s,vp,hwnd);
    s->mode={x,y,full,color,save,fake};s->haveMode=true;s->retryMode=true;
    HMONITOR monitor{};
    // Leave established-device topology changes to the next frame: an external
    // SetRes can originate in WM_SIZE while the display driver dispatches messages.
    if (!canPrepare(*s,monitor) || (!s->replay && s->haveBinding && (s->rescan || s->reinitialize)) ||
        !prepare(*s,monitor)) {
        primeDeferredViewport(*s);
        return 0;
    }
    s->insideMode=true;s->deferred=false;s->modeEpoch=s->uploadEpoch;
    return 1;
}
extern "C" int __cdecl EDR_DriverBeforeLock(void* rd,void* vp) {
    HWND hwnd=windowOf(vp);
    if (!owner(hwnd)) return 0;
    auto* s=get(rd,true);
    if (!s || s->insideMode || s->rebinding || s->replay) return 0;
    attach(*s,vp,hwnd);
    HMONITOR monitor{};
    if (!canPrepare(*s,monitor) || !prepare(*s,monitor)) return 0;
    if (s->lost && field<IDirect3DDevice9*>(rd,0x4748)) {
        HRESULT hr=field<IDirect3DDevice9*>(rd,0x4748)->TestCooperativeLevel();
        if (hr==D3DERR_DEVICELOST) { s->rescan=true;schedule(*s);return 0; }
        if (FAILED(hr) && hr!=D3DERR_DEVICENOTRESET) {
            s->reinitialize=true;s->rescan=true;schedule(*s);return 0;
        }
        s->lost=false;
    }
    if (!s->retryMode && field<void*>(rd,0x4748)) return 1;
    Mode mode=s->mode;
    if (!s->haveMode) mode={field<int>(vp,0x9c),field<int>(vp,0xa0),field<int>(rd,0x4724),0,1,0};
    if (mode.width<=0 || mode.height<=0) {
        RECT rect{};
        if (GetClientRect(hwnd,&rect) && rect.right>0 && rect.bottom>0) {
            mode.width=rect.right; mode.height=rect.bottom;
        } else {schedule(*s);return 0;}
    }
    s->replay=true;
    int result=method<SetRes>(rd,0x88)(rd,vp,mode.width,mode.height,mode.fullscreen,mode.color,mode.save,mode.fake);
    s->replay=false;
    return result && !s->retryMode && field<void*>(rd,0x4748)!=nullptr;
}
extern "C" void __cdecl EDR_DriverFailure(void* rd,void* vp,unsigned stage,long hr) {
    auto* s=get(rd,true);
    if (!s) return;
    if (stage==1 || stage==2 || stage==5) {
        s->deferred=true;s->retryMode=true;s->rescan=true;
        if (stage==1 || stage==5 || hr==D3DERR_DRIVERINTERNALERROR) s->reinitialize=true;
        schedule(*s);
    } else if (stage==3 || stage==4) {
        if (SUCCEEDED(hr) || (stage==4 && hr==D3DERR_WASSTILLDRAWING)) return;
        const bool first=!s->lost;
        s->lost=true;s->rescan=true;
        if (hr!=D3DERR_DEVICELOST && hr!=D3DERR_DEVICENOTRESET) s->reinitialize=true;
        if (first) schedule(*s);
    }
}
extern "C" int __cdecl EDR_DriverSetResResult(void* rd,void* vp,int ready,long) {
    auto* s=get(rd,false);
    if (!s) return ready!=0;
    if (!vp) return !ready && s->deferred && !s->rebinding;
    s->insideMode=false;
    if (ready && field<void*>(rd,0x4748)) {
        if (s->uploadFailed && s->uploadEpoch!=s->modeEpoch) return 0;
        if (s->uploadFailed) { s->uploadFailed=false; --local.failedFrames; }
        s->retryMode=false;s->deferred=false;s->lost=false;s->retryAt=0;
        return 1;
    }
    if (s->deferred) { primeDeferredViewport(*s); return !s->replay; }
    s->retryMode=false;
    return 0;
}

extern "C" void __cdecl EDR_ResourceFailed(void* rd) {
    auto* s=get(rd,true);
    if (!s) return;
    ++s->uploadEpoch;
    if (s->uploadFailed) return;
    s->uploadFailed=true;
    ++local.failedFrames;
    s->retryMode=true;
    s->reinitialize=true;
    s->rescan=true;
    schedule(*s);
}
extern "C" int __cdecl EDR_FrameUsable(void* rd) {
    if (!local.failedFrames) return 1;
    auto* s=get(rd,false);
    return !s || !s->uploadFailed;
}
extern "C" void __cdecl EDR_DriverExit(void* rd) {
    auto* s=get(rd,false);
    if (s && !s->internalExit) {
        if (owner(s->hwnd)) RemovePropW(s->hwnd,dirtyProperty);
        retire(s);
    }
}
extern "C" int __cdecl EDR_DriverModeRetry(void* rd,void* vp) {
    auto* s=get(rd,false);
    if (!s || s->vp!=vp) return 0;
    if (s->insideMode && s->haveBinding && s->haveMode && s->mode.fullscreen) {
        // Both native callers reached this function after exhausting display modes.
        // Keep the user's saved fullscreen preference for a future explicit change.
        auto& next=s->mode;
        next.fullscreen=0;
        next.fake=0;
        next.save=0;
        next.color=(s->binding.desktopFormat==D3DFMT_R5G6B5 ||
                    s->binding.desktopFormat==D3DFMT_X1R5G5B5 ||
                    s->binding.desktopFormat==D3DFMT_A1R5G5B5) ? 2 : 4;
        MONITORINFO info{};
        info.cbSize=sizeof(info);
        if (GetMonitorInfoW(s->binding.monitor,&info)) {
            int width=info.rcWork.right-info.rcWork.left;
            int height=info.rcWork.bottom-info.rcWork.top;
            if (width>0 && (next.width<=0 || next.width>width)) next.width=width;
            if (height>0 && (next.height<=0 || next.height>height)) next.height=height;
        }
        return 1;
    }
    return s->replay || s->rebinding || s->reinitialize || s->lost;
}
