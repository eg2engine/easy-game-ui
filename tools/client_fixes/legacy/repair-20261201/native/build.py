"""Build the four resource-ownership DLLs against the explicitly pinned EGClient inputs."""
import hashlib
import json
import os
import shutil
from pathlib import Path
import sys

import pefile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TOOLS = HERE.parents[1] / "common"
INPUT = ROOT / "原始凯旋原版客户端/EGClient/Bin"
OUTPUT = HERE / "output"

sys.path[:0] = [str(TOOLS / name) for name in ("ClientIssueNative", "ClientIssueAudioNet")]
sys.path.insert(0, str(HERE.parent / "audio/source"))
import dns

import render



PINS = {
    "WinDrv.dll": "aa3eaaa15f07e901dbe0122bbdc76d88ce3ca5119c60340b6a0f76de4436aa78",
    "D3D9Drv.dll": "68ad92fd70514628f365cb98d6c316b765ac88b6724917f5ad7ec9b04a0e98a3",
    "D3DDrv.dll": "d2f8a7e5e6f1bb9b2f4d52065ac6ca1e3675cb17085c1cfed6a86fb9d86c4045",
    "IpDrv.dll": "26637107091f0639d6f28b83fddafa5163d74eaeb0bd90e5c15093f399864a08",
}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def report(name, data):
    (OUTPUT / "Reports" / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")

def build_desktop(name):
    raw = (INPUT / name).read_bytes()
    image = render.PatchImage(name, raw, PINS[name])
    caps = render.desktop(image)
    for site, original, relocs in render.CAPS[name]:
        image.hook(site, original, caps, call=True, displaced_imports=[site + off for off in relocs])
    if name == "D3DDrv.dll":
        gamma = render.desktop(image, gamma=True)
        image.hook(0xf61b, "ff154405061050ff154805061050ff15dc030610", gamma, call=True,
                   displaced_imports=(0xf61d, 0xf624, 0xf62b))
    binary, changes = image.finish()
    original_build = pefile.PE(data=raw)
    patched_build = pefile.PE(data=binary)
    if name == "D3D9Drv.dll":
        def v32_section(pe):
            return next(s for s in pe.sections if s.Name.startswith(b".bugfix")).get_data()
        assert v32_section(original_build) == v32_section(patched_build)
    (OUTPUT / "Bin" / name).write_bytes(binary)
    return changes

def build_network():
    path = INPUT / "IpDrv.dll"
    raw = path.read_bytes()
    assert digest(raw) == PINS[path.name] == dns.IPDRV_HASH
    compiler = shutil.which("cl.exe")
    if not compiler:
        raise RuntimeError("Open the x86 MSVC developer command prompt")
    cl = Path(compiler)
    link = cl.with_name("link.exe")
    assert digest(cl.read_bytes()) == "64189b6c0a95f1a7933aafcde9a6a156691ee2bab36f3e02dd1bc7950af2816a"
    assert digest(link.read_bytes()) == "cac5c5e8f4154434a63a7c083ec9856dd65fa5870b539bf8cb3c37321959e457"
    os.chdir(HERE)
    binary, _ = dns.network_dns(raw, TOOLS / "ClientIssueAudioNet/dns_registry.cpp", cl, link)
    assert digest(binary) == "2e689e5b827ab9123a42741164277540f7ee8664fa8ceed3379ec05c771e7b52"
    assert pefile.PE(data=binary).verify_checksum()
    (OUTPUT / "Bin" / path.name).write_bytes(binary)


def main():
    (OUTPUT / "Bin").mkdir(exist_ok=True, parents=True)
    (OUTPUT / "Reports").mkdir(exist_ok=True, parents=True)
    changes = {name: build_desktop(name) for name in render.CAPS}
    report("render.json", changes)
    build_network()
    files = [{ "name": name, "input": hash_in, "output": digest((OUTPUT / "Bin" / name).read_bytes())}
             for name, hash_in in PINS.items()]
    report("files.json", files)
    print(json.dumps(files, indent=2))

if __name__ == "__main__":
    main()
