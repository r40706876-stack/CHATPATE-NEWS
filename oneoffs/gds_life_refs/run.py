"""GDS की ज़िंदगी · भाग 1 — असली जैसे गोलू और अम्मा की रेफ़रेंस शीट (14 Dec 2026).

हर key × हर image model आज़माता है (गोलू की ब्रांड इमेज रेफ़रेंस में जाती है ताकि पहचान बनी रहे).
कोई न चले तो Pollinations FLUX (बिना key, बिना रेफ़रेंस). report.json में लिखा जाता है कि कौन-सा चला.
"""
import base64, json, os, time, urllib.parse
import requests

OUT = "out"
os.makedirs(OUT, exist_ok=True)
KEYS = [k.strip() for k in os.getenv("KEYS", "").split(",") if k.strip()]
MODELS = [m.strip() for m in os.getenv("IMAGE_MODELS",
          "gemini-3-pro-image-preview,gemini-2.5-flash-image,gemini-2.5-flash-image-preview,"
          "gemini-2.0-flash-preview-image-generation").split(",") if m.strip()]
REF = base64.b64encode(open("golu_ref.png", "rb").read()).decode()

LOOK = ("Photorealistic cinematic film still, vertical 9:16, shot on 35mm lens, shallow depth of field, "
        "natural bright daylight, realistic skin texture and pores, realistic fabric, subtle film grain, "
        "warm Indian colour grade, no text, no watermark, no logo text, not a cartoon, not 3D render.")
GOLU = ("The same young man as in the reference cartoon, turned into a REAL Indian man aged about 27: "
        "round friendly face, short spiky black hair standing up, thin round black-rimmed glasses, warm brown eyes, "
        "light-brown skin, clean-shaven, slim build. He is a Gramin Dak Sevak (rural postman of India Post): "
        "plain khaki half-sleeve uniform shirt, khaki trousers, worn black sandals, a faded red cloth mail bag "
        "across his chest. Keep his face identical in every image.")
AMMA = ("A real elderly Indian village woman about 75 years old, deep wrinkles, thin silver hair in a bun, "
        "simple faded cotton saree with the pallu over her head, small nose stud, kind tired eyes.")

SHOTS = [  # (file, uses_ref, prompt)
    ("golu_01_front", 1, f"{GOLU} Front-facing waist-up portrait, neutral calm face, standing on the verandah of a small rural branch post office with a red letter box. {LOOK}"),
    ("golu_02_threequarter", 1, f"{GOLU} Three-quarter view, waist-up, looking slightly off camera, village lane behind. {LOOK}"),
    ("golu_03_cycle_rain", 1, f"{GOLU} Side view riding an old black bicycle through heavy daytime monsoon rain on a muddy village road, soaked, water dripping from his hair and glasses, hugging the mail bag wrapped in clear plastic to his chest to keep the letters dry, rain streaks, splashes from the wheel. {LOOK}"),
    ("golu_e1_tired", 1, f"{GOLU} Close-up, exhausted: heavy half-closed eyelids, shoulders dropped, sweat on forehead, evening light. {LOOK}"),
    ("golu_e2_forced_smile", 1, f"{GOLU} Close-up, polite forced smile: lips smiling but sad eyes that do not smile. {LOOK}"),
    ("golu_e3_smile_fading", 1, f"{GOLU} Close-up, the moment a smile fades away, mouth relaxing, eyes lowering, quiet hurt. {LOOK}"),
    ("golu_e4_moist_eyes", 1, f"{GOLU} Extreme close-up, eyes glistening with held-back tears, no tears falling, jaw tight, trying not to cry. {LOOK}"),
    ("golu_e5_looking_away", 1, f"{GOLU} Close-up, avoiding eye contact, gaze down and to the side, head slightly bowed, embarrassed and hurt. {LOOK}"),
    ("golu_e6_lips_pressed", 1, f"{GOLU} Close-up, lips pressed together, swallowing his words, at a family dinner, a steel plate with roti in soft focus. {LOOK}"),
    ("golu_e7_deep_breath", 1, f"{GOLU} Medium close-up, taking a deep breath, chest raised, eyes closed, sitting alone on a verandah step at dusk, mud on his sandals. {LOOK}"),
    ("golu_e8_relief", 1, f"{GOLU} Medium close-up, small hopeful smile, eyes lifting up, soft warm golden light, a hand of an older man resting on his shoulder. {LOOK}"),
    ("amma_01_portrait", 0, f"{AMMA} Waist-up portrait sitting at the doorway of her mud-and-brick village house, warm morning light. {LOOK}"),
    ("amma_02_hands_money", 1, f"Close-up of the wrinkled trembling hands of an elderly Indian village woman receiving a few Indian rupee notes counted into her palm by the hand of a young postman in a khaki sleeve. {LOOK}"),
]


def gemini(prompt, use_ref, path):
    parts = [{"text": prompt}]
    if use_ref:
        parts.insert(0, {"inline_data": {"mime_type": "image/png", "data": REF}})
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}}
    errs = []
    for model in MODELS:
        for i, key in enumerate(KEYS):
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  params={"key": key}, json=body, timeout=180)
                if r.status_code != 200:
                    errs.append(f"{model}/key{i+1}:{r.status_code}")
                    continue
                for c in r.json().get("candidates", []):
                    for p in c.get("content", {}).get("parts", []):
                        d = p.get("inlineData") or p.get("inline_data")
                        if d:
                            open(path, "wb").write(base64.b64decode(d["data"]))
                            return f"gemini:{model}/key{i+1}"
                errs.append(f"{model}/key{i+1}:no-image")
            except Exception as e:  # noqa: BLE001
                errs.append(f"{model}/key{i+1}:{repr(e)[:60]}")
    return "FAIL " + "; ".join(errs[:12])


def flux(prompt, path, seed):
    url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:1800]) +
           f"?width=864&height=1536&nologo=true&model=flux&seed={seed}")
    for _ in range(3):
        try:
            r = requests.get(url, timeout=240)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                open(path, "wb").write(r.content)
                return "pollinations:flux"
        except Exception:  # noqa: BLE001
            pass
        time.sleep(8)
    return "FAIL flux"


report = {}
for n, (name, use_ref, prompt) in enumerate(SHOTS):
    path = f"{OUT}/{name}.png"
    how = gemini(prompt, use_ref, path) if KEYS else "FAIL no keys"
    if how.startswith("FAIL"):
        report[name + "_gemini_errors"] = how
        how = flux(prompt, path, 4100 + n * 7)
    report[name] = how
    print(name, "->", how[:200], flush=True)
    time.sleep(4)
json.dump(report, open(f"{OUT}/report.json", "w"), ensure_ascii=False, indent=1)
