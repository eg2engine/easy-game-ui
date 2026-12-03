import json

from project import SRC, WORK, unwrap, wrap
from transform import build, code, parsed

source = SRC / "Bin/SephirothUI.spg"
raw = source.read_bytes()
assert wrap(unwrap(raw)[1]) == raw
output, report = build(raw)
folder = WORK / "output/Bin"
folder.mkdir(parents=True, exist_ok=True)
(folder / source.name).write_bytes(output)
(WORK / "ui-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
print(json.dumps(report["preservation"], ensure_ascii=False))
