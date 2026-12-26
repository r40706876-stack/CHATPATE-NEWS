"""Thumbnail ke liye chitra (Pollinations FLUX, muft, bina Gemini). prompts json -> out/*.jpg"""
import json, sys, time, urllib.parse, urllib.request, os
P = json.load(open(sys.argv[1], encoding="utf-8")); O = sys.argv[2]; os.makedirs(O, exist_ok=True)
for n, x in P.items():
    for sd in x["seeds"]:
        u = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(x["p"]) + f"?width={x['w']}&height={x['h']}&nologo=true&model=flux&seed={sd}"
        for k in range(4):
            try:
                b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=150).read()
                assert len(b) > 15000
                open(f"{O}/{n}_{sd}.jpg", "wb").write(b); print("ok", n, sd, len(b)); break
            except Exception as e: print("X", n, sd, repr(e)[:120]); time.sleep(12)
        time.sleep(4)

# ek-ek chitra Gemini image model se bhi aazmao (free quota ho to)
import sys as _s; _s.path.insert(0, "."); from pathlib import Path
os.environ.setdefault("GEMINI_IMAGE_MODELS", "gemini-2.5-flash-image,gemini-3.1-flash-image-preview")
import scene_images as SI
for n, x in P.items(): print("gemini", n, SI._gemini(x["p"] + (". Wide 16:9 frame" if x["w"] > x["h"] else ". Square frame"), Path(f"{O}/g_{n}.png")))
