"""Build both music ownership changes from the pinned EGClient binaries."""
from pathlib import Path
from audio import audio
from audio_music import music_hooks
import engine_current

def main():
    work = Path(__file__).resolve().parents[1]
    source = work.parents[2] / "原始凯旋原版客户端/EGClient/Bin"
    output = work / "output/Bin"
    output.mkdir(parents=True, exist_ok=True)
    engine, _ = engine_current.build((source / "Engine.dll").read_bytes())
    backend, _ = audio((source / "ALAudio.dll").read_bytes(), music_hooks())
    (output / "Engine.dll").write_bytes(engine)
    (output / "ALAudio.dll").write_bytes(backend)

if __name__ == "__main__":
    main()
