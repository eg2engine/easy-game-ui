"""Layer a narrowly pinned D3D9 recovery bridge over the cumulative V3.8 driver."""
from pathlib import Path
import hashlib,json,struct,sys
import pefile
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'common'))
from ClientIssueNative.render import PatchImage,align

W=Path(__file__).resolve().parent;ROOT=W.parents[2]
SOURCE=next((ROOT/'更新文件').glob('V3.6-*/Bin/D3D9Drv.dll'))
PIN='6b2986ea976a7fe50c825a095f97eb2971c552c53d811420ef7a658afd150a1d'
EXPORTS=['EDR_DriverBeforeLock','EDR_DriverBeforeSetRes','EDR_DriverSetResResult','EDR_DriverFailure','EDR_DriverExit','EDR_Create9','EDR_DriverModeRetry']

def build():
 im=PatchImage('D3D9Drv.dll',SOURCE.read_bytes(),PIN)
 data_rva=im.rva+0x1000
 data=bytearray(0x40) # Reserved, no mutable per-renderer or per-thread state.
 def put(b,alignment=1):
  data.extend(bytes(-len(data)%alignment));off=len(data);data.extend(b);return data_rva+off
 def name(n):return put(bytes(2)+n.encode('ascii')+bytes(1),2)
 names=[name(x) for x in EXPORTS]
 dll=put(b'EGDisplayRecovery.dll\0')
 oft=put(struct.pack('<'+'I'*(len(names)+1),*names,0),4)
 iat=put(struct.pack('<'+'I'*(len(names)+1),*names,0),4)
 imports={n:iat+i*4 for i,n in enumerate(EXPORTS)}
 directory=im.pe.OPTIONAL_HEADER.DATA_DIRECTORY[1]
 old=im.pe.get_data(directory.VirtualAddress,directory.Size)
 descriptors=[]
 for off in range(0,len(old),20):
  row=old[off:off+20]
  if not any(row):break
  assert len(row)==20;descriptors.append(row)
 table=put(b''.join(descriptors)+struct.pack('<IIIII',oft,0,0,dll,iat)+bytes(20),4)
 base=im.emit('runtime_base',lambda pc:f'call anchor;anchor:pop eax;sub eax,{pc+5};ret')
 # Standard functions retain their exact original thiscall ABIs. Imports use
 # a PIC runtime base; their IAT/state reside in a separate writable section.
 init_original=im.emit('original_init','push ebp;mov ebp,esp;push -1;jmp 0x114d5')
 set_original=im.emit('original_setres','push ebp;lea ebp,[esp-0x5c];jmp 0x124f5')
 lock_original=im.emit('original_lock','push ebp;mov ebp,esp;push -1;jmp 0xf995')
 exit_original=im.emit('original_exit','push ebp;mov ebp,esp;push -1;jmp 0xe7a5')

 create9=im.emit('create9_factory',f'''
  push ebx;call {base};mov ebx,eax
  push dword ptr [esp+8];call dword ptr [ebx+{imports['EDR_Create9']}];add esp,4
  pop ebx;ret 4
 ''')
 im.hook(0x1155c,'e8efde0000',create9,call=True)

 init_failure=im.emit('init_deferred_failure',f'''
  push ebx;push esi;push edi;mov esi,ebx;mov edi,eax
  call {base};mov ebx,eax
  push edi;push 5;push 0;push esi
  call dword ptr [ebx+{imports['EDR_DriverFailure']}];add esp,16
  push edi;push 0;push 0;push esi
  call dword ptr [ebx+{imports['EDR_DriverSetResResult']}];add esp,16
  pop edi;pop esi;pop ebx
  mov ecx,[ebp-12];pop edi;pop esi;mov fs:[0],ecx
  pop ebx;mov esp,ebp;pop ebp;ret
 ''')
 for label,site,before,hr,relocs in [
  ('create9_missing',0x1156b,'8b0d14200810',0x8876086a,[0x1156d]),
  ('identifier_failed',0x11646,'8d75ace852d6ffff',None,[]),
  ('adapters_missing',0x11702,'8b0d14200810',0x8876086a,[0x11704]),
  ('caps_failed',0x1176d,'8b0d14200810',None,[0x1176f]),
 ]:
  stub=im.emit(label,(f'mov eax,{hr};' if hr is not None else '')+f'jmp {init_failure}')
  im.hook(site,before,stub,displaced_imports=relocs)

 set_wrapper=im.emit('setres_wrapper',f'''
  push ebp;mov ebp,esp;sub esp,4;push ebx;push esi;push edi
  mov esi,ecx;call {base};mov ebx,eax
  mov dword ptr [ebp-4],0
  push dword ptr [ebp+32];push dword ptr [ebp+28];push dword ptr [ebp+24]
  push dword ptr [ebp+20];push dword ptr [ebp+16];push dword ptr [ebp+12]
  push dword ptr [ebp+8];push esi
  call dword ptr [ebx+{imports['EDR_DriverBeforeSetRes']}];add esp,32
  test eax,eax;jz deferred
  push dword ptr [ebp+32];push dword ptr [ebp+28];push dword ptr [ebp+24]
  push dword ptr [ebp+20];push dword ptr [ebp+16];push dword ptr [ebp+12]
  push dword ptr [ebp+8];mov ecx,esi;call {set_original}
  mov edi,eax
  push dword ptr [ebp-4];push edi;push dword ptr [ebp+8];push esi
  call dword ptr [ebx+{imports['EDR_DriverSetResResult']}];add esp,16
  test edi,edi;jnz ready
  test eax,eax;jz done
  deferred:
  xor eax,eax;mov edx,[ebp+4]
  lea ecx,[ebx+0xfa17];cmp edx,ecx;je done
  lea ecx,[ebx+0xfa9c];cmp edx,ecx;je done
  mov eax,1;jmp done
  ready:mov eax,edi
  done:pop edi;pop esi;pop ebx;mov esp,ebp;pop ebp;ret 28
 ''')
 im.hook(0x124f0,'558d6c24a4',set_wrapper)

 lock_wrapper=im.emit('lock_wrapper',f'''
  push ebp;mov ebp,esp;push ebx;push esi;push edi
  mov esi,ecx;call {base};mov ebx,eax
  push dword ptr [ebp+8];push esi
  call dword ptr [ebx+{imports['EDR_DriverBeforeLock']}];add esp,8
  test eax,eax;jz skip
  cmp dword ptr [esi+0x4748],0;je skip
  push dword ptr [ebp+16];push dword ptr [ebp+12];push dword ptr [ebp+8]
  mov ecx,esi;call {lock_original};jmp done
  skip:xor eax,eax
  done:
  pop edi;pop esi;pop ebx;mov esp,ebp;pop ebp;ret 12
 ''')
 im.hook(0xf990,'558bec6aff',lock_wrapper)
 # Both original recovery calls must return NULL on failure rather than fatal.
 # The post-call pointer check also protects an accepted/deferred return.
 for label,site,before,resume in [
  ('lock_initial_setres_check',0xfa17,'85c07516',0xfa31),
  ('lock_recovery_setres_check',0xfa9c,'85c07516',0xfab6),
 ]:
  # Include the following absolute GError load (6 bytes) and neutralize its fixup.
  full=before+'a114200810'
  stub=im.emit(label,f'test eax,eax;jz 0xfb4f;cmp dword ptr [edi+0x4748],0;je 0xfb4f;jmp {resume}')
  im.hook(site,full,stub,displaced_imports=[site+5])

 def fail_stub(label,stage,hrreg,message_rva):
  return im.emit(label,f'''
   pushad;mov edi,{hrreg};call {base};mov ebx,eax
   mov edx,[ebp+0x5c];mov [edx-4],edi
   push edi;push {stage};push dword ptr [ebp+0x64];push esi
   call dword ptr [ebx+{imports['EDR_DriverFailure']}];add esp,16
   popad;push 0;push {hrreg};call {base};add eax,{message_rva};push eax
   jmp 0x12798
  ''')
 display_fail=fail_stub('display_mode_deferred',1,'eax',0x87394)
 im.hook(0x12968,'57506894730810e924feffff',display_fail,displaced_imports=[0x1296b])
 create_fail=fail_stub('create_device_deferred',2,'edi',0x87264)
 im.hook(0x12db9,'d9053c71081051d91c24ff15442208108b4d6483c404e9ccfeffff',create_fail,displaced_imports=[0x12dbb,0x12dc5])
 # DRIVERINTERNALERROR is a recreate condition; invalid configuration errors
 # retain the original fatal mode-setting error behavior.
 create_other=im.emit('create_other_error',f'''
  cmp edi,0x88760827;je {create_fail}
  push 1;push edi;call {base};add eax,0x87264;push eax;jmp 0x12798
 ''')
 im.hook(0x12cfa,'6a01576864720810e991faffff',create_other,displaced_imports=[0x12cfe])

 for label,site,before,msg,reloc in [
  ('no_fullscreen_modes',0x12791,'57526898740810',0x87498,0x12794),
  ('no_acceptable_modes',0x1285d,'576a006850740810e92effffff',0x87450,0x12861),
 ]:
  mode_fail=im.emit(label,f'''
   pushad;call {base};mov ebx,eax
   push dword ptr [ebp+0x64];push esi
   call dword ptr [ebx+{imports['EDR_DriverModeRetry']}];add esp,8
   test eax,eax;jz permanent
   mov edi,0x8876086a;mov edx,[ebp+0x5c];mov [edx-4],edi
   push edi;push 1;push dword ptr [ebp+0x64];push esi
   call dword ptr [ebx+{imports['EDR_DriverFailure']}];add esp,16
   mov dword ptr [esp+28],0
   jmp picked
   permanent:mov dword ptr [esp+28],1
   picked:popad;push eax;push 0;call {base};add eax,{msg};push eax;jmp 0x12798
  ''')
  im.hook(site,before,mode_fail,displaced_imports=[reloc])

 cooperative=im.emit('cooperative_result',f'''
  push dword ptr [esp+4];call edx;test eax,eax;jns done
  pushad;mov esi,eax;call {base};mov ecx,eax
  push esi;push 3;push ebx;push edi
  call dword ptr [ecx+{imports['EDR_DriverFailure']}];add esp,16;popad
  done:mov dword ptr [ebp-4],0;ret 4
 ''')
 im.hook(0xfa48,'ffd2c745fc00000000',cooperative,call=True)

 viewport_fail=im.emit('lock_setviewport_result',f'''
  cmp eax,esi;jge 0xfbaf
  pushad;mov esi,eax;call {base};mov ecx,eax
  push esi;push 3;push ebx;push edi
  call dword ptr [ecx+{imports['EDR_DriverFailure']}];add esp,16;popad
  mov dword ptr [edi+0x4728],0;jmp 0xfb4f
 ''')
 im.hook(0xfb45,'3bc67d6689b728470000',viewport_fail)
 scene_fail=im.emit('lock_beginscene_result',f'''
  cmp eax,esi;jge 0xfc02
  cmp eax,0x88760868;je transient
  cmp eax,0x88760869;je transient
  cmp eax,0x88760827;je transient
  lea esi,[ebp-0x50];jmp 0xfbce
  transient:pushad;mov esi,eax;call {base};mov ecx,eax
  push esi;push 3;push ebx;push edi
  call dword ptr [ecx+{imports['EDR_DriverFailure']}];add esp,16;popad
  mov dword ptr [edi+0x4728],0;jmp 0xfb4f
 ''')
 im.hook(0xfbc7,'3bc67d378d75b0',scene_fail)

 present=im.emit('present_result',f'''
  push ebp;mov ebp,esp;push ebx;push esi;push edi
  call {base};mov ebx,eax
  push dword ptr [ebp+24];push dword ptr [ebp+20]
  push dword ptr [ebp+16];push dword ptr [ebp+12];push dword ptr [ebp+8]
  mov eax,[ebp+8];mov edx,[eax];call dword ptr [edx+0x44]
  mov edi,eax;test eax,eax;jns done
  mov edx,[ebp];push edi;push 4;push dword ptr [edx+8];push esi
  call dword ptr [ebx+{imports['EDR_DriverFailure']}];add esp,16
  done:mov eax,edi;pop edi;pop esi;pop ebx;mov esp,ebp;pop ebp;ret 20
 ''')
 im.hook(0xfff9,'8b4a44ffd1',present,call=True)
 im.hook(0x1005c,'8b4244ffd0',present,call=True)
 exit_wrapper=im.emit('exit_wrapper',f'''
  push ebp;mov ebp,esp;push ebx;push esi
  mov esi,ecx;call {base};mov ebx,eax
  push esi;call dword ptr [ebx+{imports['EDR_DriverExit']}];add esp,4
  push dword ptr [ebp+8];mov ecx,esi;call {exit_original}
  pop esi;pop ebx;mov esp,ebp;pop ebp;ret 4
 ''')
 im.hook(0xe7a0,'558bec6aff',exit_wrapper)

 raw,report=im.finish();out=bytearray(raw);pe=pefile.PE(data=raw);opt=pe.OPTIONAL_HEADER
 assert len(im.code)<0x1000
 h=pe.sections[-1].get_file_offset();out[h:h+8]=b'.dr39\0\0\0'
 h+=40;assert h+40<=opt.SizeOfHeaders and not any(out[h:h+40])
 rawoff=align(len(out),opt.FileAlignment);rawsize=align(len(data),opt.FileAlignment)
 out+=bytes(rawoff-len(out))+data+bytes(rawsize-len(data))
 struct.pack_into('<8sIIIIIIHHI',out,h,b'.dr39dat',len(data),data_rva,rawsize,rawoff,0,0,0,0,0xc0000040)
 struct.pack_into('<H',out,pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),pe.FILE_HEADER.NumberOfSections+1)
 struct.pack_into('<I',out,opt.get_field_absolute_offset('SizeOfImage'),align(data_rva+len(data),opt.SectionAlignment))
 struct.pack_into('<I',out,opt.get_field_absolute_offset('SizeOfInitializedData'),opt.SizeOfInitializedData+rawsize)
 struct.pack_into('<II',out,opt.DATA_DIRECTORY[1].get_file_offset(),table,20*(len(descriptors)+2))
 struct.pack_into('<I',out,opt.get_field_absolute_offset('CheckSum'),0)
 struct.pack_into('<I',out,opt.get_field_absolute_offset('CheckSum'),pefile.PE(data=out).generate_checksum())
 result=pefile.PE(data=out);assert result.verify_checksum()
 assert [x.name.decode() for x in result.DIRECTORY_ENTRY_IMPORT[-1].imports]==EXPORTS
 report['intermediate_sha256']=report['after'];report['after']=hashlib.sha256(out).hexdigest()
 report.update(output_sha256=hashlib.sha256(out).hexdigest(),companion_imports=imports,data_rva=hex(data_rva),code_rva=hex(im.rva),protocol='protocol.h',state={'mode':'stack-local SetRes HRESULT, exact native Lock return-address detection; no shared driver state'})
 (W/'candidate').mkdir(exist_ok=True);(W/'candidate/D3D9Drv.dll').write_bytes(out);(W/'build-report.json').write_text(json.dumps(report,indent=2),'utf8')
 print(report['output_sha256'],len(out))
 return out,report
if __name__=='__main__':build()
