"""Is reel ke backgrounds: Claude ke banaye premium illustrated scenes (bgart/), Golu-Bhaiya ke 2D style se mel khaate.
(Gemini image free quota me band hai, muft FLUX ab paisa maangta hai - isliye apne banaye.)
python bg_fetch.py OUT_DIR [ignored]"""
import shutil, sys
from pathlib import Path
ART = Path(__file__).resolve().parent / "bgart"
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for f in out.glob("bg_*.jpg"): f.unlink()
for f in sorted(ART.glob("bg_*.jpg")):
    shutil.copyfile(f, out / f.name); print(f.name)
