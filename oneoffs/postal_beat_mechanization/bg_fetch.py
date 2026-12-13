"""Is reel ke backgrounds: sirf asli, ujli post-office photos (AI image nahi - watermark ka khatra).
python bg_fetch.py OUT_DIR PHOTO_DIR"""
import shutil, sys
from pathlib import Path

PICK = {                       # scene -> photo (location0 = PO building, 1 = andar counter, 2 = mez, 3 = daak ke bore, 4 = baramda)
    "bo_counter": "location1", "office": "location3", "village": "location0", "repair": "location4",
    "petrol": "location4", "desk": "location2", "verandah": "location4", "sunset": "location0",
}

def main():
    out, src = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("bg_*.jpg"): f.unlink()
    for k, v in PICK.items():
        shutil.copyfile(src / f"{v}.jpg", out / f"bg_{k}.jpg"); print(k, "<-", v)

if __name__ == "__main__":
    main()
