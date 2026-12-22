"""GDS -> Inspector seedhi reel (Postal Edge, Golu + Dakia Bhaiya).
python build.py --core CORE_DIR --out OUT_DIR [--voices DIR] [--clip CLIP.mp4] [--peek 0,1.5,...] [--chrome PATH]
Bina --voices: andaaze ke samay + nakli munh (sirf demo). --voices: voice{i}.wav (dialogue.json kram me)."""
import argparse, json, math, os, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RATE = 48000
PFPS = 15
GAP = 0.10

def load_wav(p):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(p), "-af", "loudnorm=I=-16:TP=-1.5:LRA=7",
                                   "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"])
    a = np.frombuffer(raw, dtype="<f4").copy()
    nz = np.where(np.abs(a) > 0.01)[0]                       # aage-peeche ki chuppi kaato
    if len(nz):
        a = a[max(0, nz[0] - 600): nz[-1] + 2400]
    return a

def timeline(rows, voices):
    lines, t, audio = [], 0.06, []
    for i, row in enumerate(rows):
        who, lid, _, sub, est = row[:5]
        t += row[5] if len(row) > 5 else 0   # line se pehle khaali samay (jaise hook ki news-dhun)
        if voices:
            a = load_wav(Path(voices) / f"voice{i}.wav")
            d = len(a) / RATE
        else:
            a, d = None, est
        lines.append({"who": who, "id": lid, "t": round(t, 3), "d": round(d, 3), "sub": sub, "words": word_times(sub, a, d)})
        audio.append((t, a))
        t += d + GAP
    total = t - GAP + 0.30
    return lines, total, audio

import re
KEY = ("ABPM", "BPM", "TRCA", "होल्ड", "नहीं", "फ़ायदा", "किलोमीटर", "महीने", "98", "पेट्रोल", "DL", "RC", "बीमा", "रजिस्टर", "सेव", "भेजो", "आदेश", "टारगेट", "फ़ॉलो", "चित्रों", "postaledge.in", "रुक")

def word_times(sub, a, d):
    """Har shabd ka shuru-samay: sirf bolne wale (awaaz wale) samay par akshar-lambai se baanto.
    Chup wale hisse apne aap chhoot jaate hain, isliye vaakya ke beech ka thehraav sahi jagah aata hai."""
    words = sub.replace("‘", "").replace("’", "").split()
    wt = [max(1, len(re.sub(r"[^\w\u0900-\u097F]", "", w))) * (3 if re.search(r"\d", w) else 1) + (2 if re.search(r"[…,!।?]$", w) else 0) for w in words]
    tot = float(sum(wt))
    if a is None:
        voiced = np.arange(0, d, .01)
    else:
        hop = int(RATE * .01); n = len(a) // hop
        env = np.sqrt(np.convolve((a[: n * hop].reshape(n, hop) ** 2).mean(1), np.ones(5) / 5, "same"))
        on = env > max(np.percentile(env, 95) * .10, 1e-4)
        voiced = np.nonzero(on)[0] * .01
        if len(voiced) < 10: voiced = np.arange(0, d, .01)
    out, acc = [], 0.0
    for w, k in zip(words, wt):
        i = min(len(voiced) - 1, int(len(voiced) * acc / tot))
        out.append({"t": round(float(voiced[i]), 3), "x": w, "k": any(x in w for x in KEY)})
        acc += k
    return out

def fake_mouth(lines, total):
    rng = np.random.default_rng(7)
    n = math.ceil(total * PFPS)
    rows = []
    for f in range(n):
        tt = f / PFPS
        cur = None
        for l in lines:
            if l["t"] <= tt < l["t"] + l["d"] - .05:
                cur = l
        if cur is None or rng.random() < .16:
            rows.append((28, 1.1, 0, 0))
        else:
            front, f1, rnd = rng.random(), rng.random(), rng.random() * .6
            rows.append((25 + 15 * front - 8 * rnd, 2 + (9 + 13 * f1) * (.5 + .5 * rng.random()), .24 + .65 * front, rnd))
    return np.array(rows)

def S(lines, lid): return next(l for l in lines if l["id"] == lid)["t"]
def E(lines, lid):
    l = next(l for l in lines if l["id"] == lid); return l["t"] + l["d"]
def Dd(lines, lid): return next(l for l in lines if l["id"] == lid)["d"]

GROUND = 680
CW = 98
COLS = [52, 150, 248, 346, 444]
TOPS = [600, 545, 490, 435, 360]
LADX = COLS[0]
PW = 160

def wt(lines, lid, needle, nth=0, default_frac=.5):
    l = next(l for l in lines if l["id"] == lid); hits = [w["t"] for w in l["words"] if needle in w["x"]]
    return l["t"] + (hits[nth] if len(hits) > nth else l["d"] * default_frac)

def plan(lines, total):
    s = lambda k: S(lines, k); e = lambda k: E(lines, k); d = lambda k: Dd(lines, k)
    slam = min(s("hook") + d("hook") * .46, 1.55)
    lock_in = wt(lines, "pa", "बड़ी", 0, .74) - .15
    lock_open = e("pa") + .25
    G0 = [COLS[0], TOPS[0]]
    jumps = [
        dict(t0=s("mts") + .35, t1=s("mts") + .85, frm=G0, to=[COLS[1], TOPS[1]], h=70),
        dict(t0=s("postman") + .02, t1=s("postman") + .36, frm=[COLS[1], TOPS[1]], to=G0, h=30),
        dict(t0=s("postman") + .44, t1=s("postman") + 1.04, frm=G0, to=[COLS[2], TOPS[2]], h=90),
        dict(t0=s("pa") - .02, t1=s("pa") + .36, frm=[COLS[2], TOPS[2]], to=G0, h=30),
        dict(t0=s("pa") + .42, t1=s("pa") + 1.08, frm=G0, to=[COLS[3], TOPS[3]], h=110),
        dict(t0=lock_open + .12, t1=lock_open + .6, frm=[COLS[3], TOPS[3]], to=[COLS[4], TOPS[4]], h=60),
    ]
    for j in jumps:
        j["from"] = j.pop("frm")
    st_in = wt(lines, "postman", "ड्राफ्ट", 0, .55)
    fy = TOPS[0] - 160      # Golu ke chehre ka beech (world)
    cy = lambda sc: 680 - 150 / sc          # zameen screen par 630 se upar (subtitle 648 se)
    cam = [
        [0, COLS[0] + 8, fy, 2.85, 0],
        [slam - .02, COLS[0] + 8, fy + 4, 3.1, 0],
        [slam + .26, 262, cy(.95), 0.95, 0, "whip"],
        [slam + .62, 150, 540, 1.3, -1, "whip"],
        [e("hook") - .2, 390, 420, 1.38, 1.2],
        [s("mts") + .2, 262, cy(.95), 0.95, 0, "whip"],
        [s("mts") + .95, 240, cy(1.08), 1.08, 0],
        [s("postman") + .45, 252, cy(1.06), 1.06, 0],
        [st_in + .05, 275, cy(1.12), 1.12, -1.2, "whip"],
        [e("postman"), 268, cy(1.08), 1.08, 0],
        [s("pa") + .6, 290, cy(1.06), 1.06, 0],
        [lock_in + .12, 335, 405, 1.35, 1.5, "whip"],
        [lock_open + .1, 340, 405, 1.36, 0],
        [lock_open + .7, 300, cy(.94), 0.94, 0, "whip"],
        [e("ip"), 300, cy(.95), 0.95, 0],
        [e("ip2"), 296, cy(.96), 0.96, 0],
        [s("save") + .35, 262, cy(.93), 0.93, 0, "whip"],
        [e("save"), 262, cy(.95), 0.95, 0],
        [s("me") + .35, 400, 235, 1.45, 0, "whip"],
        [e("me"), 400, 232, 1.5, 0],
        [s("comment") + .4, 262, cy(.93), 0.93, 0, "whip"],
        [total, 262, cy(.96), 0.96, 0],
    ]
    shakes = [[slam, 10, .5], [st_in, 5, .25], [lock_in + .28, 6, .3], [lock_open + .62, 4, .3], [s("save") + .1, 2, .2]]
    sfx = [["whoosh", slam - .34], ["slam", slam], ["whoosh", slam + .45]]
    hk = [slam + .7 + i * ((e("hook") - .45 - slam - .7) / 3) for i in range(4)]
    sfx += [["tick", x] for x in hk[:3]] + [["shimmer", hk[3]], ["whoosh", s("mts") - .05]]
    sfx += [["pop", s("mts") + .25], ["hop", s("mts") + .35], ["land", s("mts") + .9],
            ["tick", s("mts") + d("mts") * .52], ["tick", s("mts") + d("mts") * .78]]
    sfx += [["hop", s("postman") + .42], ["land", s("postman") + 1.02], ["stamp", st_in], ["pop", s("postman") + .25],
            ["scratch", s("postman") + d("postman") * .7], ["ding", s("postman") + d("postman") * .7 + .18]]
    sfx += [["hop", s("pa") + .4], ["land", s("pa") + 1.02], ["chain", lock_in - .05], ["clank", lock_in + .28],
            ["unlock", lock_open], ["hop", lock_open + .12], ["shimmer", lock_open + .55], ["ding", lock_open + .62]]
    sfx += [["tick", s("pa") + d("pa") * x] for x in (.08, .36, .55)] + [["pop", s("ip2") + .2], ["pop", s("mts") + .6]]
    sfx += [["whoosh", s("save") + .02], ["pop", s("save") + .1]] + [["tick", s("save") + .35 + i * .16] for i in range(6)] + [["swoosh", s("save") + d("save") * .62]]
    msg_len = 18
    for k in range(msg_len):
        sfx.append(["type", s("me") + .1 + k * (d("me") * .75 / msg_len)])
    sfx += [["send", s("me") + d("me") * .95]]
    for i in range(4):
        sfx.append(["pop", s("comment") + .35 + i * .14])
    sfx += [["whoosh", s("course") - .1], ["pop", s("course") + .6], ["ding", s("course") + d("course") * .55]]
    ev = dict(mts3=wt(lines, "mts", "3"), pad=wt(lines, "mts", "पढ़ाई", 0, .55), umr=wt(lines, "mts", "उम्र", 0, .8),
              pm3=wt(lines, "postman", "3", 0, .8), pa0=wt(lines, "pa", "5", 0, .2), pa1=wt(lines, "pa", "MTS", 0, .45), pa2=wt(lines, "pa", "Postman", 0, .6),
              ip8=wt(lines, "ip2", "8", 0, .3), lst=wt(lines, "save", "लिस्ट", 0, .25), bhejo=wt(lines, "save", "भेजो", 0, .9))
    return dict(ev=ev, hk=hk, slam=slam, jumps=jumps, cam=cam, shakes=shakes, sfx=sfx, lock_in=lock_in, lock_open=lock_open)

def golu_air(jumps, t):
    for j in jumps:
        if j["t0"] <= t <= j["t1"]:
            return math.sin(math.pi * (t - j["t0"]) / (j["t1"] - j["t0"]))
    return 0.0

def direction(lines, P, t):
    """(golu: mood, gesture, strength, facing, gaze) and same for bhaiya."""
    cur = lines[0]["id"]
    for l in lines:
        if t >= l["t"] - .05:
            cur = l["id"]
    s = lambda k: S(lines, k)
    gm, gg, gs, gf, gz = "happy", "open", .6, .68, .68
    if cur == "hook":
        if t < P["slam"] + .05:
            gm, gg, gs, gf, gz = "sad", "headhold", .95, .15, .1
        else:
            gm, gg, gs, gf, gz = "surprise", "open", .85, .3, .2
    elif cur == "mts":
        gm, gg = ("surprise", "hop") if t < s("mts") + 1.0 else ("happy", "open")
    elif cur == "postman":
        gm, gg = "happy", "hop" if golu_air(P["jumps"], t) else "open"
    elif cur == "pa":
        if t >= P["lock_in"] + .2:
            gm, gg, gs = "surprise", "headhold", .9
        else:
            gm, gg = "happy", "hop" if golu_air(P["jumps"], t) else "open"
    elif cur == "ip":
        gm, gg, gs = "happy", "pointup" if t < P["lock_open"] + .8 else "raise", .95
    elif cur == "ip2":
        gm, gg, gs = "happy", "thumbs", .9
    elif cur == "save":
        gm, gg = "happy", "thumbs"
    elif cur == "me":
        gm, gg, gs = "think", "raise", .95
    elif cur == "comment":
        gm, gg = "happy", "open"
    elif cur == "course":
        gm, gg, gs = "happy", "thumbs", .9
    bm, bg, bs = "happy", "open", .6
    if cur == "mts": bg, bs = "left", .9
    elif cur == "postman": bg, bs = "pointleft", .95
    elif cur == "pa": bm, bg, bs = ("concern", "stop", .9) if t >= P["lock_in"] else ("happy", "left", .8)
    elif cur == "ip": bm, bg = "happy", "thumbs"
    elif cur == "ip2": bm, bg, bs = "happy", "pointup", .9
    elif cur == "save": bg, bs = "welcome", .85
    elif cur == "me": bg, bs = "open", .5
    elif cur == "comment": bg, bs = "pointup", .9
    elif cur == "course": bg, bs = "pointup", .95
    return (gm, gg, gs, gf, gz), (bm, bg, bs, -.63, -.6), cur

def puppets(core, lines, P, mouths, total, out):
    sys.path[:0] = [str(core), str(core / "naya_niyam_reel")]
    from hires_puppet import puppet_hi
    n = math.ceil(total * PFPS)
    for who, scale in (("golu", 3), ("bhaiya", 2)):
        d = out / who; d.mkdir(parents=True, exist_ok=True)
    for f in range(n):
        t = f / PFPS
        gd, bd, cur = direction(lines, P, t)
        speaker = None
        for l in lines:
            if l["t"] <= t < l["t"] + l["d"]:
                speaker = l["who"]
        lips = mouths[min(f, len(mouths) - 1)]
        lips = tuple(float(x) for x in lips)
        air = golu_air(P["jumps"], t)
        for who, dd, scale in (("golu", gd, 3), ("bhaiya", bd, 2)):
            mood, gest, strength, facing, gaze = dd
            sp = lips if speaker == who else None
            wob = .55 + .4 * math.sin(t * 2.9 + (who == "bhaiya")) ** 2
            im = puppet_hi(scale, who == "golu", t, 0, facing, sp, mood, (max(strength * .9, wob * strength), gest),
                           gaze, air if who == "golu" else 0, .12 * math.sin(t * 2.3 + (who == "golu")))
            im.save(out / who / f"{f:04d}.png", compress_level=1)
    return n

GAIN = {"whoosh": .10, "swoosh": .08}   # pehle bahut tez tha (awaaz se ~11 dB upar) - ab awaaz se ~12 dB neeche

def synth(kind, rng):
    sr = RATE
    def env(n, a=.002, r=.1):
        t = np.arange(n) / sr; e = np.minimum(1, t / a) * np.exp(-t / r); return e
    def noise(n): return rng.standard_normal(n)
    if kind == "news":   # breaking-news dhun: teen tez sur
        out = np.zeros(int(1.1 * sr))
        for k, (f, t0) in enumerate([(587, 0), (784, .16), (1175, .32)]):
            n = int(.42 * sr); t = np.arange(n) / sr; i = int(t0 * sr)
            out[i:i + n] += (np.sin(2 * np.pi * f * t) + .4 * np.sin(4 * np.pi * f * t)) * np.exp(-t / .16)
        return .11 * out
    if kind == "scratch":   # record ruk gaya
        n = int(.42 * sr); t = np.arange(n) / sr
        f = 900 * np.exp(-t * 7) + 120
        tone = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / .2)
        return .16 * (tone + .5 * noise(n) * np.exp(-t / .08))
    if kind == "slam":
        n = int(.7 * sr); t = np.arange(n) / sr
        body = np.sin(2 * np.pi * (70 - 30 * t) * t) * np.exp(-t / .22)
        crack = noise(n) * np.exp(-t / .03) * .7
        return .24 * (body + crack)
    if kind in ("whoosh", "swoosh"):
        n = int((.38 if kind == "whoosh" else .3) * sr); t = np.arange(n) / sr
        w = noise(n); from scipy.signal import lfilter
        out = np.zeros(n); y = 0.0
        a = np.linspace(.015, .11, n) if kind == "whoosh" else np.linspace(.11, .02, n)
        for i in range(n):
            y = y + a[i] * (w[i] - y); out[i] = y
        return out * np.sin(np.pi * t / t[-1]) ** 2 * 2.2 * GAIN[kind]
    if kind == "pop":
        n = int(.09 * sr); t = np.arange(n) / sr
        return np.sin(2 * np.pi * (900 - 4000 * t) * t) * np.exp(-t / .025) * .28
    if kind == "hop":
        n = int(.18 * sr); t = np.arange(n) / sr
        return np.sin(2 * np.pi * (300 + 900 * t / .18) * t) * np.exp(-t / .07) * .35
    if kind == "land":
        n = int(.16 * sr); t = np.arange(n) / sr
        return (np.sin(2 * np.pi * 110 * t) * np.exp(-t / .05) + noise(n) * np.exp(-t / .015) * .3) * .25
    if kind == "tick":
        n = int(.12 * sr); t = np.arange(n) / sr
        return (np.sin(2 * np.pi * 1700 * t) + .5 * np.sin(2 * np.pi * 2550 * t)) * np.exp(-t / .03) * .3
    if kind == "stamp":
        n = int(.35 * sr); t = np.arange(n) / sr
        return (np.sin(2 * np.pi * 95 * t) * np.exp(-t / .08) + noise(n) * np.exp(-t / .02) * .8) * .27
    if kind == "scratch":
        n = int(.22 * sr); t = np.arange(n) / sr
        return noise(n) * (0.5 + .5 * np.sin(2 * np.pi * 38 * t)) * np.exp(-t / .1) * .09
    if kind in ("ding", "shimmer"):
        n = int((.9 if kind == "ding" else 1.1) * sr); t = np.arange(n) / sr
        fs = [1320, 1980, 2640] if kind == "ding" else [2093, 2637, 3136, 4186]
        s = sum(np.sin(2 * np.pi * f * t + k) * np.exp(-t / (.35 - .05 * k)) for k, f in enumerate(fs))
        if kind == "shimmer":
            s *= np.minimum(1, t / .08) * (0.6 + .4 * np.sin(2 * np.pi * 9 * t))
        return s * .16
    if kind == "chain":
        n = int(.35 * sr); out = np.zeros(n)
        for k in range(7):
            st = int((k * .045 + rng.random() * .01) * sr); m = int(.05 * sr); t = np.arange(m) / sr
            seg = np.sin(2 * np.pi * (2400 + 600 * rng.random()) * t) * np.exp(-t / .012)
            out[st:st + m] += seg[: max(0, min(m, n - st))]
        return out * .28
    if kind == "clank":
        n = int(.5 * sr); t = np.arange(n) / sr
        return (np.sin(2 * np.pi * 420 * t) + .6 * np.sin(2 * np.pi * 1130 * t)) * np.exp(-t / .12) * .16 + noise(n) * np.exp(-t / .01) * .08
    if kind == "unlock":
        n = int(.25 * sr); t = np.arange(n) / sr
        a = np.sin(2 * np.pi * 2900 * t) * np.exp(-t / .01)
        b = np.roll(np.sin(2 * np.pi * 2100 * t) * np.exp(-t / .015), int(.09 * sr))
        return (a + b) * .35
    if kind == "type":
        n = int(.04 * sr); t = np.arange(n) / sr
        return noise(n) * np.exp(-t / .006) * .16
    if kind == "send":
        n = int(.2 * sr); t = np.arange(n) / sr
        return np.sin(2 * np.pi * (700 + 2500 * t) * t) * np.exp(-t / .06) * .3
    if kind == "buzz":
        n = int(.32 * sr); t = np.arange(n) / sr
        return np.sign(np.sin(2 * np.pi * 150 * t)) * (np.sin(2 * np.pi * 16 * t) > 0) * .12 * np.minimum(1, (t[-1] - t) / .03)
    if kind == "coin":
        n = int(.35 * sr); t = np.arange(n) / sr
        return (np.sin(2 * np.pi * 2637 * t) + .6 * np.sin(2 * np.pi * 3520 * t)) * np.exp(-t / .09) * .09
    if kind == "page":
        n = int(.3 * sr); t = np.arange(n) / sr
        return noise(n) * np.sin(np.pi * t / t[-1]) ** 2 * .07
    raise ValueError(kind)

def mix(total, audio_lines, sfx):
    n = int(math.ceil(total * RATE))
    voice = np.zeros(n, np.float32); fx = np.zeros(n, np.float32)
    for t0, a in audio_lines:
        if a is None: continue
        i = int(t0 * RATE); voice[i:i + len(a)] += a[: max(0, n - i)]
    rng = np.random.default_rng(3)
    for kind, t0 in sfx:
        s = synth(kind, rng).astype(np.float32); i = int(max(0, t0) * RATE)
        fx[i:i + len(s)] += s[: max(0, n - i)]
    # music bed: soft pulsing pad (premium feel, ducked under voice)
    t = np.arange(n) / RATE
    chord = [110, 164.8, 220, 277.2]
    bed = sum(np.sin(2 * np.pi * f * t + k) for k, f in enumerate(chord)) * .02
    bed *= (0.7 + .3 * np.sin(2 * np.pi * 2 * t) ** 2)
    env = np.abs(voice); k = int(.08 * RATE)
    duck = np.convolve(env, np.ones(k) / k, "same")
    bed = bed / (1 + 18 * duck)
    out = voice + fx * .8 + bed
    out = out / max(1.0, np.max(np.abs(out)) / .95)
    return out.astype(np.float32)

def render(html, outdir, total, peek, chrome, fps=30):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        kw = {"executable_path": chrome} if chrome else {}
        b = p.chromium.launch(**kw)
        pg = b.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2)
        pg.goto("file://" + str(html))
        pg.evaluate("document.fonts.ready.then(()=>1)")
        pg.wait_for_timeout(400)
        sync = "Promise.all([...document.querySelectorAll('img')].map(i=>i.complete&&i.naturalWidth?0:i.decode().catch(()=>0)))"
        if peek:
            for t in peek:
                pg.evaluate(f"seek({t})"); pg.evaluate(sync)
                pg.screenshot(path=str(outdir / f"peek_{t:05.2f}.jpg"), type="jpeg", quality=90)
            b.close(); return
        fdir = outdir / "frames"; shutil.rmtree(fdir, True); fdir.mkdir()
        for i in range(int(total * fps)):
            pg.evaluate(f"seek({i / fps})"); pg.evaluate(sync)
            pg.screenshot(path=str(fdir / f"f{i:05d}.jpg"), type="jpeg", quality=92)
        b.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--voices"); ap.add_argument("--clip"); ap.add_argument("--clip-start", type=float, default=0)
    ap.add_argument("--peek"); ap.add_argument("--chrome"); ap.add_argument("--bgdir", required=True)
    ap.add_argument("--name", default="GDS_se_Inspector_seedhi.mp4")
    a = ap.parse_args()
    core, out = Path(a.core).resolve(), Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    rows = json.loads((HERE / "dialogue.json").read_text(encoding="utf-8"))
    lines, total, audio = timeline(rows, a.voices)
    P = plan(lines, total)
    if a.voices:
        sys.path.insert(0, str(core))
        from postal_edge_lip_shapes import measure_mouth
        full = np.zeros(int(total * RATE) + RATE, np.float32)
        for t0, w in audio:
            i = int(t0 * RATE); full[i:i + len(w)] += w
        mouths = measure_mouth(full[::3], PFPS, total)
    else:
        mouths = fake_mouth(lines, total)
    if not (out / "golu" / "0000.png").exists() or a.voices:
        puppets(core, lines, P, mouths, total, out)
    bg = Path(a.bgdir)
    shutil.copyfile(bg / "location4.jpg", out / "bg_verandah.jpg")
    shutil.copyfile(bg / "location1.jpg", out / "bg_counter.jpg")
    clip_frames = 0
    if a.clip:
        cd = out / "clip"; shutil.rmtree(cd, True); cd.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.clip_start), "-t", "6.5", "-i", a.clip, "-vf", "fps=15,scale=-2:904",
                        "-q:v", "3", str(cd / "%04d.jpg")], check=True)
        fs = sorted(cd.glob("*.jpg"))
        for i, f in enumerate(fs): f.rename(cd / f"{i:04d}.jpg")
        clip_frames = len(fs)
        shutil.copyfile(cd / "0000.jpg", out / "class_still.jpg")
    data = dict(total=total, lines=lines, slam=P["slam"], jumps=P["jumps"], cam=P["cam"], shakes=P["shakes"],
                sfx=P["sfx"], pfps=PFPS, ground=GROUND, cols=COLS, tops=TOPS, cw=CW, pw=PW, bx=472, bscale=1.08, lockOpen=P["lock_open"], lockIn=P["lock_in"], ev=P["ev"], hookPulse=P["hk"], nframes=math.ceil(total * PFPS), gdir="golu", bdir="bhaiya", clipFrames=clip_frames)
    html = out / "scene.html"
    html.write_text((HERE / "scene.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False)), encoding="utf-8")
    peek = [float(x) for x in a.peek.split(",")] if a.peek else None
    render(html, out, total, peek, a.chrome)
    if peek:
        print("PEEK done", total); return
    wav = out / "mix.wav"
    clip_audio = None
    if a.clip:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.clip_start), "-t", "6.5", "-i", a.clip, "-vn", "-ac", "1", "-ar", str(RATE),
                              "-f", "f32le", "-"], capture_output=True).stdout
        if raw:
            clip_audio = (S(lines, "course") - .05, np.frombuffer(raw, dtype="<f4") * 0.0)
    pcm = (mix(total, audio + ([clip_audio] if clip_audio else []), P["sfx"]) * 32767).astype("<i2")
    with wave.open(str(wav), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "not compressed")); w.writeframes(pcm.tobytes())
    final = out / a.name
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-i", str(out / "frames" / "f%05d.jpg"), "-i", str(wav),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(final)], check=True)
    shutil.rmtree(out / "frames")
    (out / "timeline.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", final, round(total, 2))

if __name__ == "__main__":
    main()
