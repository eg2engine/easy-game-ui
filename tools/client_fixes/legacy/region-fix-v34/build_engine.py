from pathlib import Path
import json,hashlib
from common import Patch, WORK
from render.renderfix import apply as update_render
from cancel.cancel import apply as update_cleanup
from scan.scan import apply as update_scans
from scan.full_clear import apply as update_full_clear
from lighting import apply as update_lights
from render.pending_core import apply as update_pending_core
def build():
 p=Patch()
 for fn in (update_render,update_cleanup,update_scans,update_full_clear,update_lights,update_pending_core):fn(p)
 output=WORK/'build/Engine.dll'
 output.parent.mkdir(parents=True,exist_ok=True)
 binary=p.finish()
 output.write_bytes(binary)
 print('Engine.dll',len(binary),hashlib.sha256(binary).hexdigest())
if __name__=='__main__':build()
