"""Tolerate sparse actor arrays when connecting the loaded region to the world's lighting."""
import struct

def apply(p):
    # Both loaders walk Base->Actors and the destination's Actors when locating a light.
    # Their native superclass walk starts by testing EAX for null. Supply a null class
    # for an empty slot, exactly as for a non-light actor ending its superclass walk.
    helper=0x59fa00
    # Load the actor and return its class if present.
    p.emit(helper,bytes.fromhex('8b 00 85 c0 74 03 8b 40 28 c3'))
    for site in (0xe9a87,0xe9acf,0xf91f5,0xf9242):
        p.patch(site,bytes.fromhex('8b008b4028'),b'\xe8'+struct.pack('<i',helper-site-5))

    # A partially initialized terrain may own CPU vertex streams even when the
    # device was never created or has already been detached. Continue native CPU
    # destruction in that case, without dispatching FlushResource on a null device.
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    helper=0x59fa30
    code=Ks(KS_ARCH_X86,KS_MODE_32).asm(f"""
        test eax,eax
        jz without
        mov edx,[eax+0x3c]
        test edx,edx
        jz without
        mov esi,[edx]
        jmp {p.base+0x1e2faa}
    without:
        jmp {p.base+0x1e2fc7}
    """,p.base+helper,as_bytes=True)[0]
    p.emit(helper,code)
    p.patch(0x1e2fa5,bytes.fromhex("8b503c8b32"),b"\xe9"+struct.pack("<i",helper-0x1e2faa))
