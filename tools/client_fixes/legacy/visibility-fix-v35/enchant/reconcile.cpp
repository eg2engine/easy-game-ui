#include <stddef.h>
using Byte = unsigned char;
using Actor = Byte*;
using Equal = int(__thiscall*)(void*, const wchar_t*);
using Remove = void(__thiscall*)(void*, int, int);
using Destroy = int(__thiscall*)(void*, Actor, int);
struct ActorList { Actor* data; int count; int capacity; };
template<class T> static __forceinline T& field(void* p, size_t off) {return *reinterpret_cast<T*>(static_cast<Byte*>(p)+off);}
static __forceinline bool live(Actor a) {return a && !(field<unsigned>(a,0x70)&0x1000);}
enum Mode { ReuseExisting, KeepNew, EndState };
// Display-only instances belong to the target and the original state key. The
// resolved class must still agree when reusing across a detail/equipment change.
extern "C" Actor __cdecl Reconcile(Actor character, const wchar_t* key, Actor expected, Mode mode, Byte* image) {
    ActorList& entries=field<ActorList>(character,0x978);
    Equal equal=field<Equal>(image,0x11a1b0);
    Remove remove=reinterpret_cast<Remove>(image+0x13520);
    Actor keep= mode==KeepNew ? expected : nullptr;
    if(mode==ReuseExisting) {
        for(int j=0;j<entries.count;++j) {
            Actor a=entries.data[j];
            if(live(a) && field<Actor>(a,0x44)==character && field<Actor>(a,0x28)==expected && equal(a+0x3d8,key)) {keep=a;break;}
        }
        if(!keep)return nullptr; // Keep the prior visual until the replacement has actually spawned.
    }
    bool kept=false;
    for(int j=0;j<entries.count;) {
        Actor a=entries.data[j];
        if(!a){remove(&entries,j,1);continue;}
        if(!equal(a+0x3d8,key)){++j;continue;}
        if(a==keep && !kept){kept=true;++j;continue;}
        remove(&entries,j,1);
        if(a==keep || !live(a) || field<Actor>(a,0x44)!=character)continue;
        // Remove all copies of this exact pointer before a Destroyed callback
        // can reenter the owner; no borrowed array element survives the call.
        for(int k=entries.count-1;k>=0;--k)if(entries.data[k]==a)remove(&entries,k,1);
        Actor level=field<Actor>(a,0x9c);
        if(level)field<Destroy>(field<void*>(level,0),0xc4)(level,a,0);
        j=0;kept=false;
    }
    return keep;
}
