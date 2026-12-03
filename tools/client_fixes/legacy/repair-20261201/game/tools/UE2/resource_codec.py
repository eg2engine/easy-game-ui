"""Resource package transform for the EGClient build used by the patch tools."""
import json
from pathlib import Path

_codec_key = None


def configure(path):
    global _codec_key
    candidate = bytes.fromhex(json.loads(path.read_bytes())["key"])
    if len(candidate) != 100:
        raise ValueError("EGClient resource codec requires a 100-byte key.")
    _codec_key = candidate


def _key():
    if _codec_key is None:
        historical_path = Path(__file__).resolve().parents[4] / "V3/resource-codec.json"
        configure(historical_path)
    return _codec_key


def unwrap(raw):
    key = _key()
    plain = bytes(((value - index % 79) & 255) ^ key[index % 100]
                  for index, value in enumerate(raw))
    if not plain.startswith(bytes.fromhex("c1832a9e")):
        raise ValueError("Package signature does not match the EGClient codec.")
    return raw, plain


def wrap(plain):
    key = _key()
    return bytes(((value ^ key[index % 100]) + index % 79) & 255
                 for index, value in enumerate(plain))
