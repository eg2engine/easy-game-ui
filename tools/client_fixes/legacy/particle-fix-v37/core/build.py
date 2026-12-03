"""Bounded, collision-checked particle names in the pinned client's allocation path."""
from pathlib import Path
import hashlib
import json
import struct
import sys
import pefile

WORK=Path(__file__).resolve().parent
ROOT=WORK.parents[2]
SOURCE=ROOT/'原始凯旋原版客户端/EGClient/Bin/Core.dll'
PIN='33907a003d897a088213c3bab4ac247a48370801ba94ca2880658ed016800c2d'
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'common'))
from ClientIssueNative.render import PatchImage

def build():
    raw=SOURCE.read_bytes()
    im=PatchImage('Core.dll',raw,PIN)
    states=im.rva+0x1000
    def text(name,value):
        im.code+=bytes(-len(im.code)%16)
        rva=im.rva+len(im.code)
        im.code+=value.encode('utf-16-le')+bytes(2)
        im.entries[name]=rva
        return rva
    sprite=text('sprite_name','SpriteEmitter')
    mesh=text('mesh_name','MeshEmitter')
    material=text('material_name','ParticleMaterial')
    emitter=text('owner_name','Emitter')
    engine=text('package_name','Engine')
    fmt=text('number_format','%s%i')
    base=im.emit('module_base',lambda pc:f'call anchor;anchor:pop eax;sub eax,{pc+5};ret')
    # ECX is a UClass and EDX its expected name. These helpers only compare
    # existing name entries and never create a name or resolve a module.
    match=im.emit('engine_class',f'''
        push esi;push edi;mov edi,ecx;mov esi,edx
        test edi,edi;jz no
        mov eax,[edi+0x24];mov ecx,[ebx+0x1ae93c]
        mov eax,[ecx+eax*4];add eax,12
        push esi;push eax;call 0x2b730;add esp,8;test eax,eax;jnz no
        mov eax,[edi+0x1c];test eax,eax;jz no
        mov eax,[eax+0x24];mov ecx,[ebx+0x1ae93c]
        mov eax,[ecx+eax*4];add eax,12
        lea edx,[ebx+{engine}];push edx;push eax;call 0x2b730;add esp,8
        test eax,eax;jnz no
        mov eax,1;jmp done
        no:xor eax,eax
        done:pop edi;pop esi;ret
    ''')
    bounded=im.emit('bounded_particle_name',f'''
        push ebp;mov ebp,esp;sub esp,0x94
        push ebx;push esi;push edi
        call {base};mov ebx,eax
        mov edi,[ebp+16];mov esi,[ebp+12]
        mov edx,[ebp+20];mov [ebp-0x88],edx
        mov eax,[edx+4];mov [ebp-0x8c],eax;dec eax
        and eax,[edx];mov [ebp-0x84],eax
        mov dword ptr [ebp-0x90],0
        retry:
        inc dword ptr [edi+0x4a0]
        mov eax,[edi+0x24];mov ecx,[ebx+0x1ae93c]
        mov eax,[ecx+eax*4];add eax,12
        push dword ptr [ebp-0x84];push eax
        lea eax,[ebx+{fmt}];push eax;lea eax,[ebp-0x80];push eax
        call 0x2b900;add esp,16
        push 0;lea eax,[ebp-0x80];push eax;push esi;push 0
        call 0x74440;add esp,16;test eax,eax;jnz busy
        mov edx,[ebp-0x88];mov eax,[ebp-0x84];inc eax
        mov ecx,[edx+4];dec ecx;and eax,ecx;mov [edx],eax
        push 1;lea eax,[ebp-0x80];push eax;mov ecx,[ebp+8]
        call 0x68320;mov eax,[ebp+8]
        pop edi;pop esi;pop ebx;mov esp,ebp;pop ebp;ret
        busy:
        inc dword ptr [ebp-0x90]
        mov eax,[ebp-0x84];inc eax;mov ecx,[ebp-0x8c];dec ecx
        and eax,ecx;mov [ebp-0x84],eax
        mov eax,[ebp-0x90];cmp eax,[ebp-0x8c];jb retry
        mov ecx,[ebp-0x8c];cmp ecx,0x20000000;jae original
        add ecx,ecx;mov edx,[ebp-0x88]
        expand:
        mov eax,[edx+4];cmp eax,ecx;jae expanded
        lock cmpxchg dword ptr [edx+4],ecx;jnz expand
        mov eax,ecx
        expanded:
        mov ecx,[ebp-0x8c];mov [ebp-0x84],ecx;mov [ebp-0x90],ecx
        mov [ebp-0x8c],eax;jmp retry
        original:
        push edi;push esi;push dword ptr [ebp+8];call 0x82770;add esp,12
        pop edi;pop esi;pop ebx;mov esp,ebp;pop ebp;ret
    ''')
    guard=im.emit('selected_particle_name',f'''
        pushfd;pushad;sub esp,4;call {base};mov ebx,eax
        cmp dword ptr [ebx+0xfb880],0;jne original
        cmp dword ptr [ebx+0xfb8cc],0;jne original
        cmp dword ptr [ebp+0x10],0;jne original
        cmp dword ptr [ebp+0x14],0;jne original
        lea eax,[ebx+0x83669];cmp [ebp+4],eax;jne original
        mov edi,[ebp+8]
        lea eax,[ebx+{states}];mov [esp],eax
        mov ecx,edi;lea edx,[ebx+{sprite}];call {match};test eax,eax;jnz clone
        add dword ptr [esp],8
        mov ecx,edi;lea edx,[ebx+{mesh}];call {match};test eax,eax;jnz clone
        add dword ptr [esp],8
        mov ecx,edi;lea edx,[ebx+{material}];call {match};test eax,eax;jz original
        cmp dword ptr [ebp+0x18],0;jne original
        mov esi,[ebp];mov eax,edi;sub eax,0x5293b0;add eax,0x13cd5c
        cmp [esi+4],eax;jne original
        mov esi,[esi];test esi,esi;jz original
        mov eax,[esi+0x9c];cmp eax,[ebp+0x0c];jne original
        mov esi,[esi+0x28];jmp check_owner
        clone:
        mov esi,[ebp];lea eax,[ebx+0x91fa7];cmp [esi+4],eax;jne original
        mov eax,[ebp+0x18];test eax,eax;jz original
        cmp [eax+0x28],edi;jne original
        mov esi,[ebp+0x24];test esi,esi;jz original
        mov eax,[esi+0x1c];cmp eax,[ebp+0x0c];jne original
        mov esi,[esi+0x28]
        check_owner:
        test esi,esi;jz original
        mov ecx,esi;lea edx,[ebx+{emitter}];call {match};test eax,eax;jnz selected
        mov esi,[esi+0x2c];jmp check_owner
        selected:
        push dword ptr [esp]
        push dword ptr [esp+56];push dword ptr [esp+56];push dword ptr [esp+56]
        call {bounded};add esp,16;mov [esp+32],eax
        add esp,4;popad;popfd;ret
        original:add esp,4;popad;popfd;jmp 0x82770
    ''')
    im.hook(0x83041,'e82af7ffff',guard,call=True)
    output,report=im.finish()
    output=bytearray(output)
    pe=pefile.PE(data=output)
    assert pe.OPTIONAL_HEADER.SizeOfImage==states and len(im.code)<0x1000
    output[pe.sections[-1].get_file_offset():pe.sections[-1].get_file_offset()+8]=b'.ptname\0'
    header=pe.sections[-1].get_file_offset()+40
    assert header+40<=pe.OPTIONAL_HEADER.SizeOfHeaders and not any(output[header:header+40])
    data_offset=(len(output)+0x1ff)&~0x1ff
    output+=bytes(data_offset-len(output))+struct.pack('<IIIIII',0,64,0,64,0,64)+bytes(0x200-24)
    struct.pack_into('<8sIIIIIIHHI',output,header,b'.ptstate',24,states,0x200,data_offset,0,0,0,0,0xc0000040)
    struct.pack_into('<H',output,pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),len(pe.sections)+1)
    struct.pack_into('<I',output,pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfImage'),states+0x1000)
    struct.pack_into('<I',output,pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfInitializedData'),pe.OPTIONAL_HEADER.SizeOfInitializedData+0x200)
    checksum=pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum')
    struct.pack_into('<I',output,checksum,0)
    struct.pack_into('<I',output,checksum,pefile.PE(data=output).generate_checksum())
    final=pefile.PE(data=output)
    assert final.verify_checksum()
    assert [(s.name,s.ordinal,s.address) for s in final.DIRECTORY_ENTRY_EXPORT.symbols]==[(s.name,s.ordinal,s.address) for s in im.pe.DIRECTORY_ENTRY_EXPORT.symbols]
    assert [(m.dll,[(s.name,s.address) for s in m.imports]) for m in final.DIRECTORY_ENTRY_IMPORT]==[(m.dll,[(s.name,s.address) for s in m.imports]) for m in im.pe.DIRECTORY_ENTRY_IMPORT]
    assert all(not (s.Characteristics&0x80000000 and s.Characteristics&0x20000000) for s in final.sections)
    assert final.sections[-1].Characteristics==0xc0000040 and final.sections[-2].Characteristics==0x60000020
    assert final.get_data(states,24)==struct.pack('<IIIIII',0,64,0,64,0,64)
    before_fixes={(e.rva,e.type) for b in im.pe.DIRECTORY_ENTRY_BASERELOC for e in b.entries}
    after_fixes={(e.rva,e.type) for b in final.DIRECTORY_ENTRY_BASERELOC for e in b.entries}
    assert before_fixes==after_fixes
    restored=output[:len(raw)]
    for rva,length in [(0x83041,5)]:
        at=im.pe.get_offset_from_rva(rva);restored[at:at+length]=raw[at:at+length]
    header0=im.pe.sections[-1].get_file_offset()+40
    allowed=[(header0,80),(im.pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),2)]
    allowed += [(im.pe.OPTIONAL_HEADER.get_field_absolute_offset(field),4) for field in ['SizeOfCode','SizeOfImage','SizeOfInitializedData','CheckSum']]
    for at,length in allowed:restored[at:at+length]=raw[at:at+length]
    assert restored==raw
    report['after']=hashlib.sha256(output).hexdigest()
    report['strategy']='selected particle creation; per-class aligned cursor and adaptive power-of-two window; starts at 64; grows only when a complete window is occupied; original class counter increments per attempt'
    report['state_rva']=states
    report['state_bytes']=24
    report['source_sha256']=PIN
    report['engine_material_class_rva']=hex(0x5293b0)
    report['engine_material_construct_return_rva']=hex(0x13cd5c)
    target=WORK/'candidate/Core.dll'
    target.parent.mkdir(parents=True,exist_ok=True)
    pending=target.with_suffix('.pending');pending.write_bytes(output);pending.replace(target)
    (WORK/'candidate/build.json').write_text(json.dumps(report,indent=2),'utf-8')
    print(report['after'],len(output),report['entries'])

if __name__=='__main__':build()
