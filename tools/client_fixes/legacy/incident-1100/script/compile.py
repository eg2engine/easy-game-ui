from pathlib import Path
import shutil, subprocess
w=Path(__file__).resolve().parent
r=w.parents[2]; sdk=w/'sdk'; b=sdk/'Bin'
old=r/'.bug-work/flight-fix-v38/cleanup/sdk/Bin'
b.mkdir(exist_ok=True,parents=True)
for f in old.iterdir():
    if f.is_file() and not (b/f.name).exists() and f.suffix.lower() not in ('.log','.tsv'):
        if f.suffix.lower() in ('.dll','.u','.dat','.exe'): (b/f.name).hardlink_to(f)
        else:shutil.copyfile(f,b/f.name)
dest=sdk/'CorpseDonor/Classes'
dest.mkdir(parents=True,exist_ok=True)
shutil.copyfile(w/'CorpseDonor.uc',dest/'CorpseDonor.uc')
enc='utf-16' if (old/'FlightCompile.ini').read_bytes()[:2]==bytes((255,254)) else 'latin1'
cfg=(old/'FlightCompile.ini').read_text(encoding=enc).replace('EditPackages=FlightDepartureDonor','EditPackages=CorpseDonor')
(b/'CorpseCompile.ini').write_text(cfg,encoding=enc)
(b/'CorpseDonor.u').unlink(missing_ok=True)
z=subprocess.run([str(b/'UCC.exe'),'Editor.MakeCommandlet','ini=CorpseCompile.ini','-unattended'],cwd=b,capture_output=True,timeout=70)
print(z.returncode,z.stdout.decode(errors='replace')[-1500:])
log=(b/'UCC.log').read_bytes();(w/'compiler.log').write_bytes(log)
assert (b/'CorpseDonor.u').is_file() and z.returncode==0,log[-800:]
