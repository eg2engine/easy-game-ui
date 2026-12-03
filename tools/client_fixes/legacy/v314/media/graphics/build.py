"""Pin V3.13, preserve native resource owners, discard failed uploads and redraw after rebind."""
from pathlib import Path
import hashlib, json, struct, sys
import capstone, pefile

work=Path(__file__).resolve().parent
root=work.parents[3]
from patch_image import PatchImage, align
source=next((root/'更新文件').glob('V3.13-*/Bin/D3D9Drv.dll'))
im=PatchImage(source.name,source.read_bytes(),'dfcf4c3a8afc1da7f86f7e52c2c0ee4de6cb505f25ba002145ad016a6e04faa5')
data_rva=im.rva+0x1000
data=bytearray()
def put(blob, alignment=1):
    data.extend(bytes(-len(data)%alignment));offset=len(data);data.extend(blob)
    return data_rva+offset
names=[put(b'\0\0'+n+b'\0',2) for n in (b'EDR_ResourceFailed',b'EDR_FrameUsable')]
dll=put(b'EGDisplayRecovery.dll\0')
intab=put(struct.pack('<III',*names,0),4)
iat=put(struct.pack('<III',*names,0),4)
dd=im.pe.OPTIONAL_HEADER.DATA_DIRECTORY[1]
original=im.pe.get_data(dd.VirtualAddress,dd.Size)
desc=bytearray()
for i in range(0,len(original),20):
    row=original[i:i+20]
    if not any(row):break
    desc.extend(row)
desc.extend(struct.pack('<IIIII',intab,0,0,dll,iat)+bytes(20))
descriptors=put(desc,4)
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
relocs={e.rva for block in im.pe.DIRECTORY_ENTRY_BASERELOC for e in block.entries if e.type}
def hook(site,name,asm):
    # Exact V3.13 input SHA pinned above. Record the actual displaced instruction bytes.
    used=0
    for ins in md.disasm(im.pe.get_data(site,20),site):
        used+=ins.size
        if used>=5:break
    before=im.pe.get_data(site,used)
    pc=im.emit(name,asm)
    im.hook(site,before.hex(),pc,displaced_imports=[r for r in relocs if site<=r<site+used])
base=im.emit('base',lambda pc:f'call localpc; localpc: pop eax; sub eax,{pc+5}; ret')
def call_helper(arg,slot):
    return f'push ecx;push edx;push {arg};call {base};call dword ptr [eax+{iat+4*slot}];add esp,4;pop edx;pop ecx;'
def gate(site,name,prologue,nargs,blocked_value=0,renderer='dword ptr [ecx+4]'):
    hook(site,name,call_helper(renderer,1)+f'test eax,eax;jnz go;mov eax,{blocked_value};ret {nargs};go:{prologue};jmp {site+5}')
for site,label,args,val in ((0x16bf0,'vertex_streams',12,0),(0x16ef0,'dynamic_stream',8,0),
                           (0x17590,'draw_primitive',20,0),(0x151f0,'set_render_target',4,0),
                           (0x1c8a0,'dynamic_vertices',4,0)):
    gate(site,'gate_'+label,'push ebp;mov ebp,esp;push -1',args,val)
gate(0xff40,'gate_present','push ebp;mov ebp,esp;push -1',4,0,'ecx')
gate(0x1d7b0,'gate_texture_cache','push ebp;lea ebp,[esp-0x74]',4,1)
fail=call_helper('dword ptr [ecx+4]',0)
# Each failure target precedes construction of the old error-display FString.
# Leave the wrapper alive until native renderer Exit releases the cache on a later frame.
texture_exit='mov ecx,[ebp-12];pop edi;pop esi;mov fs:[0],ecx;pop ebx;add ebp,0x74;mov esp,ebp;pop ebp;mov eax,1;ret 4'
gmalloc=im.imports[b'?GMalloc@@3PAVFMalloc@@A']
free_tmp=f'mov edx,[ebp+0x60];test edx,edx;jz no_temp;push edx;call {base};mov ecx,[eax+{gmalloc}];mov ecx,[ecx];mov eax,[ecx];call dword ptr [eax+8];no_temp:'
for site,label,freetmp,clear in (
    (0x1db94,'composite_create',False,0x2c),(0x1dc3e,'composite_lock',False,0),
    (0x1de84,'composite_subrect_lock',False,0),(0x1dfc4,'cube_create',False,0x30),
    (0x1e066,'cube_face_lock',False,0),(0x1e4c3,'texture_mips_create',True,0x2c),
    (0x1e53e,'texture_mip_lock',True,0),(0x1e1e0,'rendertarget_surface',False,0x24)):
    hook(site,label,(free_tmp if freetmp else '')+'mov ecx,[ebp+0x44];'
         +(f'mov dword ptr [ecx+{clear}],0;' if clear else '')+fail+texture_exit)
# UnlockRect is the final step of an upload. The mip conversion buffer is owned
# by this call. The composite's optional CPU copy has already been freed here.
for site,name,good_next,good_code in (
    (0x1ddc3,'composite_unlock',0x1ddc8,'mov ebx,[ebp+0x44]'),
    (0x1dedf,'composite_subrect_unlock',0x1dee4,'mov eax,[edi+0x48]'),
    (0x1e0c7,'cube_face_unlock',0x1e0cc,'mov esi,[ebp+0x6c]'),
    (0x1e7e0,'texture_mip_unlock',0x1e7e5,'inc dword ptr [ebp+0x6c]')):
    abort=('' if site!=0x1e7e0 else free_tmp)+'mov ecx,[ebp+0x44];'
    if site in (0x1ddc3,0x1dedf):
        abort+='mov dword ptr [ecx+0x4c],0;'
    hook(site,name,'call edx;test eax,eax;jns good;'+abort+fail+texture_exit+';good:'+good_code+f';jmp {good_next}')
# Both bind operations must commit together. After a partial bind, discard the
# frame and let native Exit/Init rebuild the actual surfaces and deferred state.
for site,name in ((0x15308,'color_target_bind'),(0x1535c,'depth_target_bind')):
    hook(site,name,call_helper('dword ptr [edi+4]',0)+'jmp 0x152af')
# The state commit can dispatch callbacks inside the driver. Recheck once after
# it returns, before the first primitive command is issued in each drawing pass.
hook(0x17638,'draw_after_state_commit','call 0x1aa90;'+call_helper('dword ptr [esi+4]',1)+'test eax,eax;jz 0x17a3b;jmp 0x1763d')
# Present can also reenter through Windows. The V3.9 wrapper has not pushed
# COM arguments at this point. Its existing epilogue is valid for an omitted submit.
hook(0x13443d,'check_before_present_com',call_helper('esi',1)+'test eax,eax;jnz ok;xor edi,edi;jmp 0x13446d;ok:push dword ptr [ebp+0x18];push dword ptr [ebp+0x14];jmp 0x134443')
# When reusing a render target, drop the cache owner's previous surface reference
# before GetSurfaceLevel installs the replacement. Device-held references are independent.
hook(0x1e1cc,'replace_rendertarget_surface','mov eax,[ebx+0x24];test eax,eax;jz ready;mov dword ptr [ebx+0x24],0;mov ecx,[eax];push eax;call dword ptr [ecx+8];ready:mov eax,[esi];mov ecx,[eax];lea edx,[ebx+0x24];jmp 0x1e1d3')
hook(0x1e14f,'clear_released_rendertarget','mov dword ptr [esi],0;xor edi,edi;mov [ebp+0x70],edi;jmp 0x1e154')
hook(0x1e25c,'clear_released_depthsurface','mov dword ptr [edi],0;xor esi,esi;mov [ebp+0x70],esi;jmp 0x1e261')
for site,label,limit,body,reg,success in ((0x1e154,'rendertarget_create',2,0x1e15a,'edi',0x1e1cc),
                                         (0x1e261,'depthsurface_create',4,0x1e267,'esi',0x1e2d3)):
    hook(site,label,f'cmp dword ptr [ebp+0x70],{limit};jl {body};test {reg},{reg};jns {success};mov ecx,[ebp+0x44];'+fail+'mov dword ptr [ebp+0x2c],1;jmp 0x1e2dd')
# Eviction can itself fail during a reset. Keep the bounded original creation attempts.
for site,dest in ((0x1c57f,0x1c596),(0x1c7f9,0x1c80f),(0x1e1a0,0x1e1b7),(0x1e2ab,0x1e2c1)):
    hook(site,'eviction_'+hex(site),f'jmp {dest}')
for site,label,clear in ((0x1c59d,'static_vb_create',True),(0x1c5f9,'static_vb_lock',False),(0x1c68d,'static_vb_unlock',False)):
    hook(site,label,'mov ecx,[ebp-0x1c];'+('mov dword ptr [ecx+0x24],0;' if clear else '')+fail+'mov ecx,[ebp-12];jmp 0x1c6da')
hook(0x1c81b,'dynamic_vb_create','mov dword ptr [esi+0x24],0;mov dword ptr [esi+0x28],0;mov ecx,esi;'+fail+'jmp 0x1c855')
dynamic_exit='mov ecx,[ebp-12];pop edi;xor eax,eax;jmp 0x1cc0b'
for site,label in ((0x1ca67,'dynamic_vb_lock'),(0x1cbc1,'dynamic_vb_unlock')):
    hook(site,label,'mov ecx,[ebp-0x28];'+fail+dynamic_exit)
# A failed inline growth or constructor must never proceed to the native Lock or its assert.
hook(0x1c908,'new_dynamic_vb_available','cmp dword ptr [edi+0x24],0;jne 0x1c922;mov ecx,edi;'+fail+dynamic_exit)
hook(0x1c957,'grown_dynamic_vb_available','cmp dword ptr [edi+0x24],0;jne yes;'+dynamic_exit+';yes:mov eax,[edi+4];mov ecx,[eax+0x32abc];jmp 0x1c960')
# If a failed call returned to a SetVertexStreams/SetDynamicStream already in flight,
# bypass the deferred binding. Subsequent draws/presents are suppressed for this frame.
hook(0x16df1,'vertex_binding_after_upload',call_helper('dword ptr [ebx+4]',1)+'test eax,eax;jnz go;mov dword ptr [ebp+8],0;jmp 0x16ea8;go:mov eax,[ebx+4];mov ecx,[eax+0x473c];jmp 0x16dfa')
hook(0x16f9e,'dynamic_binding_after_upload','mov [ebp-0x14],eax;'+call_helper('dword ptr [ebx+4]',1)+'test eax,eax;jnz go;mov ecx,[ebp-12];pop edi;pop esi;mov fs:[0],ecx;pop ebx;mov esp,ebp;pop ebp;xor eax,eax;ret 8;go:mov eax,[esi];jmp 0x16fa3')
raw,report=im.finish()
assert len(im.code)<0x1000
out=bytearray(raw);pe=pefile.PE(data=raw);opt=pe.OPTIONAL_HEADER
h=pe.sections[-1].get_file_offset();out[h:h+8]=b'.med314\0';h+=40
assert h+40<=opt.SizeOfHeaders and not any(out[h:h+40])
off=align(len(out),opt.FileAlignment);size=align(len(data),opt.FileAlignment)
out+=bytes(off-len(out))+data+bytes(size-len(data))
struct.pack_into('<8sIIIIIIHHI',out,h,b'.med_iat',len(data),data_rva,size,off,0,0,0,0,0xc0000040)
struct.pack_into('<H',out,pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),pe.FILE_HEADER.NumberOfSections+1)
for field,value in [('SizeOfImage',align(data_rva+len(data),opt.SectionAlignment)),('SizeOfInitializedData',opt.SizeOfInitializedData+size),('CheckSum',0)]:
    struct.pack_into('<I',out,opt.get_field_absolute_offset(field),value)
struct.pack_into('<II',out,opt.DATA_DIRECTORY[1].get_file_offset(),descriptors,len(desc))
struct.pack_into('<I',out,opt.get_field_absolute_offset('CheckSum'),pefile.PE(data=out).generate_checksum())
verified=pefile.PE(data=out);assert verified.verify_checksum()
assert [s.name for s in verified.DIRECTORY_ENTRY_IMPORT[-1].imports]==[b'EDR_ResourceFailed',b'EDR_FrameUsable']
report['after']=hashlib.sha256(out).hexdigest()
(work/'build.json').write_text(json.dumps(report,indent=2))
(work.parent/'candidate').mkdir(exist_ok=True)
(work.parent/'candidate/D3D9Drv.dll').write_bytes(out)
