"""Is reel ke backgrounds.
- Jo asli post-office photos achhi hain (counter, daak ke bore wala kamra, baramda) - wahi.
- Baaki jagah (gaon ki sadak, bike repair, petrol pump, mez, shaam ki gali) - muft FLUX (Pollinations) se naya, ujla, asli-jaisa.
  Neeche ka 7% kaat dete hain taaki koi watermark na rahe. Na bane to asli photo.
python bg_fetch.py OUT_DIR PHOTO_DIR"""
import io, shutil, sys, time, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image

VERSION = "v4-custom-ujla"
STYLE = ("photorealistic photograph, bright natural daylight, cheerful, clean, realistic India, eye-level camera at standing height, "
         "empty flat ground in the lower third, shallow depth of field, high detail, no people, no text, no signboard letters, no logo")
GEN = {
    "village": "small red brick India Post rural branch post office building beside a village road, green mustard fields, "
               "red letter box near the gate, sunny morning, blue sky, clean paved road in foreground",
    "repair":  "clean bright roadside scooter and motorcycle service shop in an Indian small town, scooter on a service stand, "
               "neatly arranged tools and tyres, sunny day, concrete floor in foreground",
    "petrol":  "clean small petrol pump in rural India under a white canopy, two fuel dispensers, bright sunny day, "
               "clean concrete forecourt in foreground",
    "desk":    "bright Indian post office room, wooden desk with an open attendance register, ink pad, rubber stamp and papers, "
               "large window daylight, clean tiled floor in foreground",
    "sunset":  "pleasant Indian village lane in warm golden late-afternoon sunlight, small red post office building in the distance, "
               "trees, clean lane in foreground",
}
PHOTO = {"bo_counter": "location1", "office": "location3", "verandah": "location4",
         "village": "location0", "repair": "location4", "petrol": "location0", "desk": "location2", "sunset": "location0"}

def fetch(prompt, seed):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt + ", " + STYLE) +
           f"?width=768&height=1365&nologo=true&model=flux&seed={seed}")
    for attempt in range(4):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=180).read()
            im = Image.open(io.BytesIO(data)).convert("RGB")
            if im.width >= 600 and im.height >= 1000:
                return im.crop((0, 0, im.width, int(im.height * .93)))      # watermark wala neeche ka hissa hatao
            print("  chhoti tasveer", im.size)
        except Exception as e:  # noqa: BLE001
            print("  error", repr(e)[:110])
        time.sleep(20 + attempt * 15)                                     # muft seva: dheere-dheere maango
    return None

def main():
    out, src = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    ver = out / "version.txt"
    if not ver.exists() or ver.read_text().strip() != VERSION:
        for f in out.glob("bg_*.jpg"): f.unlink()
        for f in out.glob("*.gen"): f.unlink()
        ver.write_text(VERSION)
    for k, v in PHOTO.items():
        dst = out / f"bg_{k}.jpg"
        if k in GEN:
            if (out / f"{k}.gen").exists() and dst.exists():
                print("cache (bana hua)", k); continue
            im = fetch(GEN[k], 7300 + len(k) * 13)
            if im is not None:
                im.save(dst, quality=92); (out / f"{k}.gen").write_text("1"); print(k, "naya bana"); time.sleep(15); continue
        shutil.copyfile(src / f"{v}.jpg", dst)
        print(k, "<- asli photo", v)

if __name__ == "__main__":
    main()
