// This freestanding x86 routine is embedded in the pinned client module.
// Hints are only integer indices. Each hit is rechecked against the live table.
using Byte = unsigned char;
using Object = Byte*;
struct Array { Object* data; int count, capacity; };
struct Slots { unsigned one, two; };
struct Hints { Slots objects[4096], levels[64], actors[4096]; };
template<typename T> __forceinline T& member(Object o, unsigned offset) {
    return *reinterpret_cast<T*>(o + offset);
}
__forceinline unsigned hash(Object p) {
    unsigned n = reinterpret_cast<unsigned>(p);
    return (n >> 5) ^ (n >> 15) ^ (n >> 23);
}
__forceinline bool contains(const Array& a, Object p, Slots& slots) {
    if (!p || !a.data || a.count <= 0) return false;
    const unsigned n = static_cast<unsigned>(a.count);
    if (slots.one < n && a.data[slots.one] == p) return true;
    if (slots.two < n && a.data[slots.two] == p) return true;
    for (unsigned i = 0; i < n; ++i) {
        if (a.data[i] == p) {
            slots.two = slots.one;
            slots.one = i;
            return true;
        }
    }
    return false;
}
__forceinline bool isA(Object obj, Object baseClass) {
    for (Object c = member<Object>(obj, 0x28); c; c = member<Object>(c, 0x2c))
        if (c == baseClass) return true;
    return false;
}
extern "C" int __cdecl validate(Object controller, const Array* objects,
                                 Object pawnClass, Hints* hints, Object levelClass,
                                 Object infoClass, Object gameClass) {
    Object& binding = member<Object>(controller, 0x3cc);
    Object pawn = binding;
    if (!pawn) return 1;
    const unsigned h = hash(pawn);
    if (!contains(*objects, pawn, hints->objects[h & 4095]) ||
        !member<Object>(pawn, 0) || !isA(pawn, pawnClass) ||
        (member<unsigned>(pawn, 0x70) & 0x1000u) ||
        member<Object>(pawn, 0x3cc) != controller) {
        binding = nullptr;
        return 1;
    }
    Object world = member<Object>(pawn, 0x9c);
    Object controllerWorld = member<Object>(controller, 0x9c);
    if (!contains(*objects, world, hints->levels[hash(world) & 63]) || !isA(world,levelClass))
        return 0;
    if (world != controllerWorld) {
        if (!contains(*objects,controllerWorld,hints->levels[hash(controllerWorld)&63]) || !isA(controllerWorld,levelClass))
            return 0;
        Object from=member<Object>(controller,0x98), to=member<Object>(pawn,0x98);
        if (!contains(*objects,from,hints->levels[hash(from)&63]) || !isA(from,infoClass) ||
            !contains(*objects,to,hints->levels[hash(to)&63]) || !isA(to,infoClass) ||
            member<Object>(from,0x9c)!=controllerWorld || member<Object>(to,0x9c)!=world)
            return 0;
        Object game=member<Object>(from,0x62c);
        if (!game || game!=member<Object>(to,0x62c) ||
            !contains(*objects,game,hints->levels[hash(game)&63]) || !isA(game,gameClass))
            return 0;
    }
    // Streaming may transfer the same pawn between levels. Pending transfer
    // suppresses this tick only; valid ownership survives the next registration.
    return contains(member<Array>(world, 0x30), pawn, hints->actors[h & 4095]) ? 1 : 0;
}
