from pathlib import Path
import shutil, sys, subprocess, json
W=Path(__file__).resolve().parent;ROOT=W.parents[2]
src=ROOT/'.bug-work/flight-fix-v38/cleanup/sdk/Bin'
dst=W/'sdk/Bin'
dst.mkdir(parents=True,exist_ok=True)
for f in src.iterdir():
 if f.is_file() and f.suffix.lower() not in ('.u','.log','.tsv','.dmp','.bmp') and not (dst/f.name).exists():
  shutil.copyfile(f,dst/f.name)
cfg=(src/'FlightCompile.ini').read_bytes(); enc='utf-16' if cfg[:2] in (b'\xff\xfe',b'\xfe\xff') else 'latin1'
cfg=cfg.decode(enc).replace('Paths=*.u','Paths=*.u\r\nPaths='+str(src/'*.u')).replace('EditPackages=FlightDepartureDonor','EditPackages=Interface\r\nEditPackages=SephirothUI\r\nEditPackages=SpiritRepairDonor')
(dst/'SpiritCompile.ini').write_bytes(cfg.encode(enc))
sys.path.insert(0,str(ROOT/'.bug-work/repair-20261201/game/tools/UE2'))
sys.path.insert(0,str(ROOT/'.bug-work/flight-fix-v38/cleanup'))
from package import sdk,unwrap
for v,pk in [('V3.8','Sephiroth'),('V3.6','SephirothUI')]:
 plain=unwrap(next((ROOT/'更新文件').glob(v+'-*/Bin/'+pk+'.spg')).read_bytes())[1]
 (dst/(pk+'.u')).write_bytes(sdk(plain))
(dst/'SpiritRepairDonor.u').unlink(missing_ok=True)
proc=subprocess.run([str(dst/'UCC.exe'),'Editor.MakeCommandlet','ini=SpiritCompile.ini','-unattended'],cwd=dst,timeout=50,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
log=(dst/'UCC.log').read_bytes()
(W/'compile.log').write_bytes(log)
print(proc.returncode,proc.stdout.decode(errors='replace')[-1400:],log.decode('utf-16' if log.startswith(b'\xff\xfe') else 'latin1',errors='replace')[-2000:])
assert proc.returncode==0 and (dst/'SpiritRepairDonor.u').is_file()
