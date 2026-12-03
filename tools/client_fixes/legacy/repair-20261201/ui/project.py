"""Adapt the release's script reader to the verified EGClient resource format."""
from pathlib import Path
import json
import sys

import numpy as np

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[2]
TOOLS = WORK.parent / 'game/tools'
SRC = ROOT / "原始凯旋原版客户端/EGClient"
sys.path[:0] = [str(TOOLS / "PlayerLatency"), str(TOOLS / "UE2"), str(TOOLS)]
import resource_codec

key = bytes.fromhex(json.loads((ROOT / ".bug-work/V3/resource-codec.json").read_bytes())["key"])
keytable = np.frombuffer(key, dtype=np.uint8)
ramp = np.arange(79, dtype=np.uint8)

def unwrap(data):
    arr = np.frombuffer(data, dtype=np.uint8)
    plain = ((arr - np.resize(ramp, len(arr))) ^ np.resize(keytable, len(arr))).tobytes()
    if not plain.startswith(b'\xc1\x83\x2a\x9e'):
        raise ValueError("Unexpected resource signature")
    return data, plain

def wrap(data):
    arr = np.frombuffer(data, dtype=np.uint8)
    return ((arr ^ np.resize(keytable, len(arr))) + np.resize(ramp, len(arr))).tobytes()

resource_codec.unwrap, resource_codec.wrap = unwrap, wrap
