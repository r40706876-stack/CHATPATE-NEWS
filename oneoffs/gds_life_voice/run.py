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
LOCK = json.load(open("locked_voices.json", encoding="utf-8"))
NEW = {
    "amma": {"provider": "gemini", "model": "gemini-3.8-flash-tts", "voice": "Gacrux",
             "direction": "Elderly Hindi village grandmother, about 75. Warm and loving, a little soft with age but clear. "
                          "Blessing a young postman as if he were her own grandson. Natural, never theatrical."},
    "chacha": {"provider": "gemini", "model": "gemini-3.8-flash-tts", "voice": "Algenib",
               "direction": "Hindi village uncle, about 65, deep heavy voice. Jovial and teasing at a family dinner, "
                            "chuckling while he speaks. Natural, not a cartoon."},
}
SAD = " This time he is tired and hurt, speaking softly to himself, slow and quiet, with a heavy heart. No cheerfulness."

LINES = [  # (id, who, text)
    ("g1", "golu", "बारिश में खुद भीग गया… पर किसी की चिट्ठी भीगने नहीं दी।"),
    ("a1", "amma", "जीते रहो बेटा!"),
    ("g2", "golu", "अम्मा की पेंशन मैं घर तक पहुँचाता हूँ… मेरी अपनी कोई पेंशन नहीं।"),
    ("g3", "golu", "कागज़ पर चार-पाँच घंटे की ड्यूटी… और हिसाब रात नौ बजे तक।"),
    ("c1", "chacha", "अरे, सरकारी नौकरी है, मज़े हैं!"),
    ("g4", "golu", "लोग कहते हैं, सरकारी नौकरी है… और सरकार कहती है, तुम हमारे कर्मचारी ही नहीं।"),
    ("g5", "golu", "साल भर छुट्टी बचाई… उसके पैसे भी नहीं।"),
    ("b1", "bhaiya", "गोलू, पूरा गाँव तुझसे चलता है। ये वीडियो सेव कर, और हर उस GDS को भेज जिसने ये सब झेला है।"),
    ("b2", "bhaiya", "कमेंट में लिखो, तुम्हारा सबसे बड़ा दुख क्या है।"),
]


def tts(text, cfg, style):
    prompt = (f"इस अंदाज़ में बोलो — {style}. नीचे लिखे शब्द हूबहू, उसी क्रम में बोलो — कोई शब्द जोड़ना, छोड़ना या "
              f"बदलना नहीं:\n{text}")
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": cfg["voice"]}}}}}
    errs = []
    for i, key in enumerate(KEYS):
        for attempt in range(2):
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['model']}:generateContent",
                                  params={"key": key}, json=body, timeout=180)
                if r.status_code == 200:
                    for p in r.json()["candidates"][0]["content"]["parts"]:
                        d = p.get("inlineData") or p.get("inline_data")
                        if d:
                            return np.frombuffer(base64.b64decode(d["data"]), "<i2").astype(np.float32) / 32768, f"key{i+1}"
                errs.append(f"key{i+1}:{r.status_code}:{r.text[:80]}")
                if r.status_code == 429:
                    break
            except Exception as e:  # noqa: BLE001
                errs.append(f"key{i+1}:{repr(e)[:60]}")
            time.sleep(3)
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


report = {"locked_used": LOCK, "new_voices_pending_approval": NEW, "lines": {}}
jobs = []
for lid, who, text in LINES:
    if who in ("golu", "bhaiya"):
        cfg = LOCK[who]
        jobs.append((f"{lid}_A", who, text, cfg, cfg["direction"]))
        if who == "golu":
            jobs.append((f"{lid}_B", who, text, cfg, cfg["direction"] + SAD))
    else:
        jobs.append((lid, who, text, NEW[who], NEW[who]["direction"]))
fail = 0
for name, who, text, cfg, style in jobs:
    try:
        a, k = tts(text, cfg, style)
        a = trim(a)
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
