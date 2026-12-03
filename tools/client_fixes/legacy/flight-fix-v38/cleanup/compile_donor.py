from pathlib import Path
import shutil, subprocess
here = Path(__file__).resolve().parent
sdk = here / "sdk"
bin_dir = sdk / "Bin"
previous = here.parents[1] / "V3/sdk/Bin"
if not bin_dir.exists():
    shutil.copytree(previous, bin_dir)
classes = sdk / "FlightDepartureDonor/Classes"
classes.mkdir(parents=True,exist_ok=True)
shutil.copyfile(here/"FlightDepartureDonor.uc",classes/"FlightDepartureDonor.uc")
raw=(previous/"Compile.ini").read_bytes()
encoding="utf-16" if raw[:2] in (b"\xff\xfe",b"\xfe\xff") else "latin1"
ini=raw.decode(encoding).replace("EditPackages=V3Patch","EditPackages=FlightDepartureDonor")
assert "EditPackages=FlightDepartureDonor" in ini
(bin_dir/"FlightCompile.ini").write_bytes(ini.encode(encoding))
(bin_dir/"FlightDepartureDonor.u").unlink(missing_ok=True)
proc=subprocess.run([str(bin_dir/"UCC.exe"),"Editor.MakeCommandlet","ini=FlightCompile.ini","-unattended"],cwd=bin_dir,capture_output=True,timeout=65)
print(proc.returncode,proc.stdout.decode(errors="replace")[-1800:])
log=(bin_dir/"UCC.log").read_bytes()
(here/"compile.log").write_bytes(log)
assert proc.returncode==0 and (bin_dir/"FlightDepartureDonor.u").is_file(),log[-1050:]
