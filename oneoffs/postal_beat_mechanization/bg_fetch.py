"""Is reel ke scene-backgrounds: Pollinations (muft FLUX, bina key). Na bane to purani post-office photo.
python bg_fetch.py OUT_DIR FALLBACK_DIR"""
import shutil, sys, time, urllib.parse, urllib.request
from pathlib import Path

VERSION = "v2-ujla-asli"
STYLE = ("photorealistic photo, bright natural daylight, cheerful clean and well lit, realistic Indian location, "
         "eye-level camera at standing height, clear flat floor visible in the lower third where people could stand, "
         "soft background blur, high detail, vertical 9:16, no people, no text, no letters, no logos, no watermark")
BG = {
    "bo_counter": "inside a clean bright rural India Post branch post office, wooden service counter, red letter box, "
                  "parcels and mail bags on shelves, sunlight through windows, tiled floor in front of counter",
    "office":     "bright Indian government post office back office room, neat stacks of files on a desk, white walls, "
                  "big window with daylight, ceiling fan, clean tiled floor",
    "village":    "Indian village road through green mustard fields, small red rural post office building at roadside, "
                  "bright sunny morning, blue sky, smooth road surface in foreground",
    "repair":     "clean bright roadside two-wheeler service shop in an Indian small town, scooter on stand, tools on wall, "
                  "daylight, concrete floor in foreground",
    "petrol":     "clean modern small petrol pump in rural India, fuel dispensers under a white canopy, bright daylight, "
                  "clean concrete forecourt in foreground",
    "desk":       "bright Indian post office office room with a wooden desk, register, ink stamp and documents on the desk, "
                  "large window daylight, clean floor in foreground",
    "verandah":   "bright verandah of an Indian village post office with arches, red letter box, parcels, warm sunny day, "
                  "clean stone floor in foreground",
    "sunset":     "Indian village lane in pleasant late afternoon golden sunlight, small post office in the distance, "
                  "warm bright light, clean road in foreground",
}
FALLBACK = {"bo_counter": "location1", "office": "location2", "village": "location4", "repair": "location3",
            "petrol": "location5", "desk": "location1", "verandah": "location4", "sunset": "location0"}

def fetch(prompt, out, seed):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt + ", " + STYLE) +
           f"?width=720&height=1280&nologo=true&model=flux&seed={seed}")
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=150).read()
            if len(data) > 30000 and data[:3] == b"\xff\xd8\xff":
                out.write_bytes(data); return True
            print("  chhota/galat jawab", len(data))
        except Exception as e:  # noqa: BLE001
            print("  error", repr(e)[:100])
        time.sleep(4 + attempt * 6)
    return False

def main():
    out, fb = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    ver = out / "version.txt"
    if not ver.exists() or ver.read_text().strip() != VERSION:      # purane (andhere) backgrounds hatao
        for f in out.glob("bg_*.jpg"): f.unlink()
        ver.write_text(VERSION)
    for i, (k, p) in enumerate(BG.items()):
        dst = out / f"bg_{k}.jpg"
        if dst.exists() and dst.stat().st_size > 30000:
            print("cache", k); continue
        ok = fetch(p, dst, 4100 + i)
        if not ok:
            shutil.copyfile(fb / f"{FALLBACK[k]}.jpg", dst)
        print(k, "ban gaya" if ok else "fallback photo")

if __name__ == "__main__":
    main()
