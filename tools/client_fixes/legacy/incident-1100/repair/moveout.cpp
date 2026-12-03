// Replaces the ModelServerInfo arm only. Called after the original PanID lookup.
// The addresses below belong to the SHA-256 pinned by build.py.
using Actor = unsigned char*;
struct Array { Actor* data; int count, capacity; };
template<typename T> __forceinline T& at(Actor obj, unsigned offset) {
    return *reinterpret_cast<T*>(obj + offset);
}
template<typename T> __forceinline T fn(Actor image, unsigned rva) {
    return reinterpret_cast<T>(image+rva);
}
using Lookup = Actor (__thiscall*)(Actor, int*);
using Erase = void (__thiscall*)(Actor, int*);
using Remove = int (__thiscall*)(Array*, Actor*);
using Notify = void (__thiscall*)(Actor, Actor, Actor);
using ActorMethod = void (__thiscall*)(Actor);
using ActorArg = void (__thiscall*)(Actor, Actor);
using Destroy = int (__thiscall*)(Actor, Actor, int);

// GetIndex is UObject+4 in this build. Save it before script callbacks, then
// consult GObjObjects before touching the saved actor again.
struct Snapshot {
    Actor actor;
    int index,name;
    __forceinline void take(Actor value) {
        actor = value;
        index = value ? at<int>(value,4) : -1;
        name = value ? at<int>(value,0x24) : 0;
    }
    __forceinline bool present(const Array& objects) const {
        return unsigned(index) < unsigned(objects.count) && objects.data[index] == actor &&
               at<int>(actor,0x24)==name;
    }
    __forceinline bool live(const Array& objects) const {
        return present(objects) && !(at<unsigned>(actor,0x70) & 0x1000);
    }
};
__forceinline bool isA(Actor obj, Actor type) {
    for (Actor c=at<Actor>(obj,0x28); c; c=at<Actor>(c,0x2c))
        if (c==type) return true;
    return false;
}
__forceinline bool includes(const Array& table, Actor actor) {
    for (int i=0; i<table.count; ++i) if (table.data[i]==actor) return true;
    return false;
}
__forceinline bool controllerOwns(Actor controller, Actor info) {
    Actor boundInfo=at<Actor>(controller,0x588);
    return !boundInfo || boundInfo==info;
}
__forceinline bool adoptedPawn(Actor pawn,Actor controller,Actor info,
                               const Snapshot& controllerRef,const Array& objects) {
    Actor now=at<Actor>(pawn,0x3cc);
    if (now && now!=controller) return true;
    return controllerRef.live(objects) && at<Actor>(controller,0x3cc)==pawn &&
           !controllerOwns(controller,info);
}
__forceinline bool adoptedInfo(Actor info,Actor initialOwner,int initialID) {
    Actor current=at<Actor>(info,0x44);
    return (current && current!=initialOwner) || at<int>(info,0x420)!=initialID;
}
__forceinline Actor detached(Actor image,Actor info,const Array& roster) {
    for (int i=0; i<roster.count; ++i) {
        Actor actor=roster.data[i];
        if (actor && at<Actor>(actor,0x44)==info &&
            isA(actor,image+0x1b89b8) && !at<Actor>(actor,0x3cc) &&
            (at<unsigned>(actor,0x948)&1)) return actor;
    }
    return nullptr;
}
__forceinline void destroyActor(Actor image,Actor level,Actor actor,const Array& objects) {
    Actor world=at<Actor>(actor,0x9c);
    // Streamed creatures, controllers and info actors may migrate separately.
    // Take the actor's registered world if it differs from the network world.
    // A transient or missing world retains the engine's normal network fallback.
    if (world && world!=level && includes(objects,world) &&
        isA(world,at<Actor>(image,0x1f6070)) && includes(at<Array>(world,0x30),actor))
        level=world;
    if (level) at<Destroy>(at<Actor>(level,0),0xc4)(level,actor,0);
}
__forceinline void clear(Actor client,unsigned offset,Actor pawn) {
    Actor& current=at<Actor>(client,offset);
    if (current==pawn) current=nullptr;
}

extern "C" void __cdecl retire(Actor image, Actor net, Actor info, int id) {
    Actor pan=at<Actor>(net,0x30), client=at<Actor>(net,0x60);
    Actor level=at<Actor>(pan,0x30), game=at<Actor>(pan,0x3c);
    Array& roster=at<Array>(game,0x898);
    Array& objects=*at<Array*>(image,0x11a198);
    Actor map=image+0x1c2cf0;
    auto lookup=fn<Lookup>(image,0x45fc0);
    // The event receives the departing SI and Pawn directly. Retire the old
    // entry first so a repeated departure during its callback is idempotent
    // and a new registration under the same ID belongs solely to the new entry.
    if (lookup(map,&id)==info) fn<Erase>(image,0x5e630)(map,&id);
    auto setOwner=at<ActorArg>(image,0x11a794);
    Snapshot infoRef, controllerRef, pawnRef;
    infoRef.take(info);
    Actor initialOwner=at<Actor>(info,0x44);
    int initialID=at<int>(info,0x420);
    Actor controller=initialOwner;
    if (controller && (!isA(controller,image+0x1b6378) || !controllerOwns(controller,info)))
        controller=nullptr;
    controllerRef.take(controller);
    Actor pawn=nullptr;
    Actor initialBinding=nullptr;
    if (controllerRef.live(objects)) {
        Actor binding=at<Actor>(controller,0x3cc);
        initialBinding=binding;
        // The reflected array contains typed engine references. An unregistered
        // native binding is accepted only if it still names a registered Creature.
        if (binding && (includes(roster,binding) ||
            (includes(objects,binding) && isA(binding,image+0x1b89b8))) &&
            at<Actor>(binding,0x3cc)==controller)
            pawn=binding;
    }
    if (!pawn) pawn=detached(image,info,roster);
    pawnRef.take(pawn);
    if (pawn) fn<Remove>(image,0x67c20)(&roster,&pawn);
    if (pawnRef.live(objects)) fn<Notify>(image,0xd880)(client,info,pawn);

    if (pawn && !(pawnRef.live(objects) && adoptedPawn(pawn,controller,info,controllerRef,objects))) {
        if (pawnRef.live(objects)) fn<ActorMethod>(image,0x40f80)(pawn);
        if (at<Actor>(client,0xae8)==pawn) fn<ActorArg>(image,0x40d20)(client,nullptr);
        clear(client,0xb2c,pawn);
        clear(client,0xc44,pawn);
        clear(client,0xb5c,pawn);
        clear(client,0xaf4,pawn);
    }
    if (infoRef.live(objects) && !adoptedInfo(info,initialOwner,initialID) &&
        at<Actor>(info,0x44)==controller)
        setOwner(info,nullptr);
    if (pawnRef.live(objects)) {
        Actor owner=at<Actor>(pawn,0x44);
        Actor boundController=at<Actor>(pawn,0x3cc);
        if (!adoptedPawn(pawn,controller,info,controllerRef,objects) &&
            (!owner || owner==controller || owner==info)) {
            setOwner(pawn,nullptr);
            // SetOwner dispatches LostChild synchronously. The real controller
            // can complete UnPossess and clear both links inside that callback.
            if (pawnRef.live(objects) && !adoptedPawn(pawn,controller,info,controllerRef,objects) &&
                !at<Actor>(pawn,0x44) &&
                (!at<Actor>(pawn,0x3cc) || at<Actor>(pawn,0x3cc)==boundController)) {
                at<Actor>(pawn,0x3cc)=nullptr;
                // V3.3 lets dead monsters finish the original four-second timer.
                if (!(at<unsigned>(pawn,0x948)&1) ||
                    !infoRef.present(objects) || !isA(info,image+0x1c6b80))
                    destroyActor(image,level,pawn,objects);
            }
        }
    }
    if (controllerRef.live(objects) && controllerOwns(controller,info)) {
        Actor& binding=at<Actor>(controller,0x3cc);
        if (binding==initialBinding || binding==pawn) binding=nullptr;
        if (!binding) destroyActor(image,level,controller,objects);
    }
    if (infoRef.live(objects) && !adoptedInfo(info,initialOwner,initialID)) {
        setOwner(info,nullptr);
        if (infoRef.live(objects) && !adoptedInfo(info,initialOwner,initialID))
            destroyActor(image,level,info,objects);
    }
}
