"""Is reel ke backgrounds - har scene ki apni asli jagah, ujli aur chatak.
Kram: Gemini image model (sabse sundar) -> Pollinations FLUX (neeche ka watermark kaatkar) -> asli post-office photo.
python bg_fetch.py OUT_DIR PHOTO_DIR   (env: GEMINI_API_KEY, GEMINI_API_KEY2..4)"""
import base64, io, json, os, shutil, sys, time, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image

VERSION = "v5-gemini-chatak"
STYLE = ("Photorealistic, vibrant and cheerful colours, bright natural sunlight, crisp and clean, premium cinematic look, "
         "realistic India. Eye-level camera at standing height. Leave empty, flat ground in the lower third of the frame "
         "where two people could stand. Gentle background depth. Absolutely no people, no text, no letters, no signboards, "
         "no logos, no watermark. Vertical 9:16.")
SCENES = {
    "bo_counter": "Inside a clean, bright, freshly painted rural India Post branch post office: wooden service counter, "
                  "red letter box, neatly stacked parcels and mail bags, sunlight streaming through windows, polished tiled floor.",
    "office":     "A bright India Post sorting room: wooden pigeon-hole shelves full of letters, jute mail bags with the India Post "
                  "red colour, big sunny window, clean floor in front.",
    "village":    "A small red-brick India Post rural branch post office beside a smooth village road, green mustard fields, "
                  "red letter box at the gate, blue sky, sunny morning, clean road surface in front.",
    "repair":     "A clean, colourful roadside scooter and motorcycle service shop in an Indian small town, a red scooter on a "
                  "service stand, tools neatly hung on the wall, sunny day, clean concrete floor in front.",
    "petrol":     "A clean, modern small petrol pump in rural India under a white canopy, two fuel dispensers, bright sunny day, "
                  "clean concrete forecourt in front.",
    "desk":       "A bright India Post office room: wooden desk with an open attendance register, ink pad, rubber stamp and neat "
                  "papers, large sunny window, clean tiled floor in front.",
    "verandah":   "The bright verandah of an Indian village post office with red arches, red letter box, parcels, warm sunny day, "
                  "clean stone floor in front.",
    "sunset":     "A pleasant Indian village lane in warm golden late-afternoon sunlight, small red post office in the distance, "
                  "green trees, clean lane in front.",
}
PHOTO = {"bo_counter": "location1", "office": "location3", "verandah": "location4", "village": "location0",
         "repair": "location4", "petrol": "location0", "desk": "location2", "sunset": "location0"}
MODELS = [m for m in os.getenv("GEMINI_IMAGE_MODELS", "gemini-2.5-flash-image,gemini-2.0-flash-preview-image-generation").split(",") if m]
dead = set()

def gemini(prompt):
    keys = [os.getenv(k) for k in ("GEMINI_API_KEY", "GEMINI_API_KEY2", "GEMINI_API_KEY3", "GEMINI_API_KEY4") if os.getenv(k)]
    for model in MODELS:
        for key in keys:
            if (model, key) in dead: continue
            mods = ["IMAGE"] if "2.5" in model else ["TEXT", "IMAGE"]
            cfg = {"responseModalities": mods}
            if "2.5" in model: cfg["imageConfig"] = {"aspectRatio": "9:16"}
            body = json.dumps({"contents": [{"parts": [{"text": prompt}]}], "generationConfig": cfg}).encode()
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                                         data=body, headers={"Content-Type": "application/json"})
            try:
                data = json.loads(urllib.request.urlopen(req, timeout=150).read())
                for part in data["candidates"][0]["content"]["parts"]:
                    if "inlineData" in part:
                        im = Image.open(io.BytesIO(base64.b64decode(part["inlineData"]["data"]))).convert("RGB")
                        if im.width >= 500: return im, model
                print("  Gemini ne tasveer nahi di", model)
            except Exception as e:  # noqa: BLE001
                print("  Gemini", model, repr(e)[:90]); dead.add((model, key))
    return None, None

def pollinations(prompt, seed):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) +
           f"?width=768&height=1365&nologo=true&model=flux&seed={seed}")
    for attempt in range(2):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=150).read()
            im = Image.open(io.BytesIO(data)).convert("RGB")
            if im.width >= 600 and im.height >= 1000:
                return im.crop((0, 0, im.width, int(im.height * .93)))
        except Exception as e:  # noqa: BLE001
            print("  FLUX", repr(e)[:90])
        time.sleep(15)
    return None

def to_vertical(im):
    w, h = im.size; tw = int(h * 9 / 16)
    if w > tw: im = im.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
    return im.resize((720, 1280), Image.LANCZOS)

def main():
    out, src = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    ver = out / "version.txt"
    if not ver.exists() or ver.read_text().strip() != VERSION:
        for f in list(out.glob("bg_*.jpg")) + list(out.glob("*.gen")): f.unlink()
        ver.write_text(VERSION)
    for i, (k, p) in enumerate(SCENES.items()):
        dst = out / f"bg_{k}.jpg"
        if (out / f"{k}.gen").exists() and dst.exists():
            print("cache", k); continue
        im, how = gemini(p + " " + STYLE)
        if im is None:
            im = pollinations(p + " " + STYLE, 9100 + i); how = "flux" if im is not None else None
        if im is not None:
            to_vertical(im).save(dst, quality=92); (out / f"{k}.gen").write_text(how); print(k, "naya bana:", how)
        else:
            shutil.copyfile(src / f"{PHOTO[k]}.jpg", dst); print(k, "<- asli photo")

if __name__ == "__main__":
    main()
