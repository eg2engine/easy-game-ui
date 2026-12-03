// The game owns the original, ABI-compatible 776-byte resolver block. Only
// requests launched by the two owner APIs are registered. Other, externally
// supplied pointers are classified by address without reading the pointed data.
typedef unsigned long Word;
struct Branch {
    Word used;
    void* children[256];
};
struct Leaf {
    Word used;
    Word references[64];
};
typedef void* (__thiscall *Allocate)(void*, Word, const void*);
typedef void (__thiscall *Free)(void*, void*);
typedef void (__stdcall *LockCall)(void*);
extern "C" void __stosd(unsigned long*, unsigned long, unsigned int);
#pragma intrinsic(__stosd)

static void* makeNode(void* allocator, Word size, void* tag) {
    Allocate alloc = (Allocate)(*(void***)allocator)[0];
    void* result = alloc(allocator, size, tag);
    if (result) __stosd((Word*)result, 0, size / 4);
    return result;
}

// op=0 starts an owner+worker pair, 1 retains a copied owner, 2 releases
// either owner or worker, 3 checks registration, 4 releases a completed block
// using its historical allocator if it was supplied outside these two paths.
extern "C" int __stdcall DnsRegistry(char* base, int op, void* request) {
    if (!request) return 0;
    Word key = (Word)request;
    if (key & 3) return 0;
    Word a = key >> 24, b = (key >> 16) & 255, c = (key >> 8) & 255, d = (key >> 2) & 63;
    void* allocator = **(void***)(base + 0x1d1e8);
    Free release = (Free)(*(void***)allocator)[2];
    void* tag = base + 0x1dd70;
    char* state = base + 0x41000;
    LockCall lock = *(LockCall*)(state + 4), unlock = *(LockCall*)(state + 8);
    Branch** roots = (Branch**)(state + 0x40);
    lock(state);
    Branch* first = roots[a];
    Branch* second = first ? (Branch*)first->children[b] : 0;
    Leaf* leaf = second ? (Leaf*)second->children[c] : 0;
    int known = leaf && leaf->references[d];
    int freeRequest = 0;
    if (op == 0 && !known) {
        Branch* f = first ? first : (Branch*)makeNode(allocator, sizeof(Branch), tag);
        Branch* s = second ? second : (Branch*)makeNode(allocator, sizeof(Branch), tag);
        Leaf* l = leaf ? leaf : (Leaf*)makeNode(allocator, sizeof(Leaf), tag);
        if (f && s && l) {
            if (!first) roots[a] = f;
            if (!second) { f->children[b] = s; ++f->used; }
            if (!leaf) { s->children[c] = l; ++s->used; }
            l->references[d] = 2;
            ++l->used;
            known = 1;
        } else {
            if (!first && f) release(allocator, f);
            if (!second && s) release(allocator, s);
            if (!leaf && l) release(allocator, l);
        }
    } else if (op == 1 && known) {
        ++leaf->references[d];
    } else if (op == 2 || op == 4) {
        if (known && --leaf->references[d] == 0) {
            freeRequest = 1;
            if (--leaf->used == 0) {
                second->children[c] = 0;
                release(allocator, leaf);
                if (--second->used == 0) {
                    first->children[b] = 0;
                    release(allocator, second);
                    if (--first->used == 0) {
                        roots[a] = 0;
                        release(allocator, first);
                    }
                }
            }
        } else if (!known && op == 4) {
            freeRequest = 1;
        }
    }
    unlock(state);
    if (freeRequest) release(allocator, request);
    return known;
}
