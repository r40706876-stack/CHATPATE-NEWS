"""Is reel ke scene-backgrounds: Pollinations (muft FLUX, bina key). Na bane to purani post-office photo.
python bg_fetch.py OUT_DIR FALLBACK_DIR"""
import shutil, sys, time, urllib.parse, urllib.request
from pathlib import Path

STYLE = ("warm cinematic 2D illustrated background for an Indian animated explainer, soft painterly shading, "
         "gentle depth of field, vertical 9:16 composition, empty foreground floor for characters, "
         "no people, no text, no letters, no logos, no watermark")
BG = {
    "bo_counter": "inside a small rural Indian branch post office, wooden counter with red India Post letter box, "
                  "parcels and mail bags, dim tube light, slightly gloomy cold morning light",
    "office":     "Indian government divisional office room, stacks of file folders tied with red tape, old desk, "
                  "ceiling fan, wall calendar, serious mood",
    "village":    "Indian village road through green mustard fields, small red rural post office building at roadside, "
                  "bright morning sun, a scooter parked by the road",
    "repair":     "roadside two-wheeler repair shop in an Indian small town, tools, tyres, motorcycle on a stand, "
                  "warm afternoon light",
    "petrol":     "small petrol pump on an Indian rural highway, fuel dispensers, red and yellow canopy, clear sky",
    "desk":       "post office desk top view angle, open attendance register, pen, documents, ink stamp, warm lamp light",
    "verandah":   "verandah of an Indian village post office with arches, bicycle and parcels, golden hour light",
    "sunset":     "Indian village road at sunset, dust in golden light, small post office in distance, long shadows",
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
