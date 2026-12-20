"""GDS की ज़िंदगी भाग 1 — आवाज़ें (14 Dec 2026).
गोलू/भैया: postal-wala-core brand_config.json की लॉक आवाज़ (locked_voices.json में उसकी कॉपी) — model, voice, direction हूबहू.
गोलू की हर line दो बार: A = लॉक direction हूबहू; B = वही voice/model + एक दुख वाली line (मालिक तय करेंगे).
अम्मा/चाचा: नई आवाज़ें (Bakra News वाली दादी/चाचा की voice) — मालिक की हाँ के बाद ही लॉक होंगी.
हर line अलग take → कोई काट-छाँट नहीं, कोई नई चुप्पी नहीं (VOICE_RULES). सिर्फ़ शुरू/अंत की खाली आवाज़ हटती है.
"""
import base64, json, os, time, wave
import numpy as np
import requests

OUT = "out"; os.makedirs(OUT, exist_ok=True)
SR = 24000
KEYS = [k.strip() for k in os.getenv("KEYS", "").split(",") if k.strip()]
KEYS = KEYS[2:] + KEYS[:2]   # आज ज़्यादा चली keys बाद में
LOCK = json.load(open("locked_voices.json", encoding="utf-8"))
NEW = {
    "kaka_e": {"provider": "gemini", "model": "gemini-3.8-flash-tts", "voice": "Enceladus",
               "direction": "Elderly Hindi village postman, about 65, retiring today after 40 years. Old, tired, a little breathy voice, "
                            "throat heavy with emotion but holding back tears. Speaks slowly with small pauses. Dignified, never theatrical."},
    "kaka_c": {"provider": "gemini", "model": "gemini-3.8-flash-tts", "voice": "Charon",
               "direction": "Elderly Hindi village postman, about 65, retiring today after 40 years. Old, tired voice, "
                            "throat heavy with emotion but holding back tears. Speaks slowly with small pauses. Dignified, never theatrical."},
    "amma": {"provider": "gemini", "model": "gemini-3.8-flash-tts", "voice": "Gacrux",
             "direction": "Elderly Hindi village grandmother, about 75. Warm and loving, a little soft with age but clear. "
                          "Blessing a young postman as if he were her own grandson. Natural, never theatrical."},
    "chacha": {"provider": "gemini", "model": "gemini-3.8-flash-tts", "voice": "Algenib",
               "direction": "Hindi village uncle, about 65, deep heavy voice. Jovial and teasing at a family dinner, "
                            "chuckling while he speaks. Natural, not a cartoon."},
}
SAD = (" IMPORTANT: same young boy, same HIGH and light pitch as always — a teenage boy's voice, never a man's. "
       "Do not lower or deepen the voice at all. Say it gently and quietly, a little slowly, with a soft sad feeling, as if to himself.")

LINES = []
BATCHES = [  # v11: भाग 2 (रिटायरमेंट) — गोलू की उदास लाइनें एक ही take में; रामदीन काका की दो आवाज़ें (एक चुनकर लॉक होगी)
    ("p2_golu_sad", "golu", SAD,
     [("p2g1", "आज काका ने BO का चार्ज मुझे सौंप दिया… चालीस साल, बस एक दस्तख़त में ख़त्म।"),
      ("p2g2", "पूरी ज़िंदगी का हिसाब… बस इतना?"),
      ("p2g3", "चालीस साल बाद… क्या मेरी विदाई भी ऐसी ही होगी?")]),
    ("p2_kaka_e", "kaka_e", "", [("p2k1e", "चालीस साल GDS रहा… आज विदाई है… और सरकारी पेंशन? कोई नहीं।"), ("p2k2e", "बेटा, शिकायत नहीं है… बस इतना चाहता हूँ, कोई याद रखे।")]),
    ("p2_kaka_c", "kaka_c", "", [("p2k1c", "चालीस साल GDS रहा… आज विदाई है… और सरकारी पेंशन? कोई नहीं।"), ("p2k2c", "बेटा, शिकायत नहीं है… बस इतना चाहता हूँ, कोई याद रखे।")]),
]


def _find_audio(o):
    if isinstance(o, dict):
        d = o.get("inlineData") or o.get("inline_data")
        if isinstance(d, dict) and d.get("data"):
            return d["data"]
        if isinstance(o.get("data"), str) and len(o["data"]) > 1000:
            return o["data"]
        for v in o.values():
            g = _find_audio(v)
            if g:
                return g
    elif isinstance(o, list):
        for v in o:
            g = _find_audio(v)
            if g:
                return g
    return None


def tts(text, cfg, style):
    """postal-wala-core main.py _tts_bodies (3.8 मॉडल) वाला ही तरीका: शब्द अलग, अंदाज़ speech_metadata में."""
    base = "https://generativelanguage.googleapis.com/v1beta"
    model, voice = cfg["model"], cfg["voice"]
    bodies = [
        (f"{base}/models/{model}:generateContent",
         {"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": style}}]}],
          "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}}}),
        (f"{base}/interactions",
         {"model": model, "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
           "annotations": [{"type": "speech_metadata", "style": style}]}]}],
          "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": voice}]}}),
    ]
    errs = []
    for i, key in enumerate(KEYS):
        quota = False
        for url, body in bodies:
            try:
                r = requests.post(url, params={"key": key}, json=body, timeout=180)
                if r.status_code == 200:
                    d = _find_audio(r.json())
                    if d:
                        return np.frombuffer(base64.b64decode(d), "<i2").astype(np.float32) / 32768, f"key{i+1}:{url.rsplit('/', 1)[-1][:16]}"
                errs.append(f"key{i+1}:{r.status_code}:{r.text[:90]}")
                quota = quota or r.status_code == 429
            except Exception as e:  # noqa: BLE001
                errs.append(f"key{i+1}:{repr(e)[:60]}")
            time.sleep(2)
    raise RuntimeError("; ".join(errs[:6]))


def trim(a):
    idx = np.where(np.abs(a) > .012)[0]
    if not len(idx):
        return a
    return a[max(0, idx[0] - int(.06 * SR)): min(len(a), idx[-1] + int(.25 * SR))]


def save(path, a):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def split_n(a, n):
    """take को n हिस्सों में: सबसे लंबी n-1 चुप्पियों पर."""
    fr = int(.02 * SR)
    e = np.array([np.sqrt((a[i:i + fr] ** 2).mean()) for i in range(0, len(a) - fr, fr)])
    q = e < max(.008, np.percentile(e, 20) * 1.5)
    runs, k = [], 0
    while k < len(q):
        if q[k]:
            j = k
            while j < len(q) and q[j]:
                j += 1
            runs.append((j - k, k, j)); k = j
        else:
            k += 1
    head = 3; runs = [r for r in runs if r[1] > head and r[2] < len(q) - head]
    cuts = sorted(sorted(runs, reverse=True)[:n - 1], key=lambda r: r[1])
    if len(cuts) != n - 1:
        raise RuntimeError("split fail")
    pts = [0] + [((c[1] + c[2]) // 2) * fr for c in cuts] + [len(a)]
    return [a[pts[i]:pts[i + 1]] for i in range(n)], [round(c[0] * .02, 2) for c in cuts]


report = {"locked_used": LOCK, "new_voices_pending_approval": NEW, "lines": {}}
for name, who, extra, items in BATCHES:
    cfg = LOCK[who] if who in LOCK else NEW[who]
    script = " <long pause> ".join(t for _, t in items)
    try:
        a, k = tts(script, cfg, cfg["direction"] + extra)
        save(f"{OUT}/{name}_take.wav", a)
        parts, gaps = split_n(a, len(items))
        for (lid, text), p in zip(items, parts):
            p = trim(p); save(f"{OUT}/{lid}_{name}_golu.wav", p)
            report["lines"][f"{lid}_{name}"] = {"text": text, "sec": round(len(p) / SR, 2), "key": k}
        report["lines"][name + "_gaps"] = gaps
        print("ok", name, gaps, flush=True)
    except Exception as e:  # noqa: BLE001
        report["lines"][name] = {"error": str(e)[:300]}; print("FAIL", name, e, flush=True)
    time.sleep(2)
jobs = []
for lid, who, mood, text in LINES:
    cfg = LOCK[who] if who in LOCK else NEW[who]
    style = cfg["direction"] + (SAD if mood == "sad" else "") + (" Speak a little slower and softer than usual — the very same voice and pitch." if mood == "soft" else "")
    jobs.append((lid, who, text, cfg, style))
fail = 0
for name, who, text, cfg, style in jobs:
    try:
        a, k = tts(text, cfg, style)
        a = trim(a)
        words = len(text.split())
        if len(a) / SR > max(4.0, words * 0.75):
            raise RuntimeError(f"take बहुत लंबी ({len(a) / SR:.1f}s, {words} शब्द) — शायद हिदायत भी पढ़ी")
        save(f"{OUT}/{name}_{who}.wav", a)
        report["lines"][name] = {"who": who, "text": text, "voice": cfg["voice"], "model": cfg["model"], "key": k,
                                 "sec": round(len(a) / SR, 2), "style": style}
        print("ok", name, who, round(len(a) / SR, 2), flush=True)
    except Exception as e:  # noqa: BLE001
        fail += 1
        report["lines"][name] = {"who": who, "error": str(e)[:400]}
        print("FAIL", name, str(e)[:200], flush=True)
    time.sleep(2)
json.dump(report, open(f"{OUT}/report.json", "w"), ensure_ascii=False, indent=1)
print("fails", fail)
