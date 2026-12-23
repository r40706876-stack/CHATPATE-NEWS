"""8वाँ वेतन आयोग और GDS reel (Postal Edge, Golu + Dakia Bhaiya).
python build.py --core CORE --out OUT --bgdir BGDIR [--voices DIR] [--clip C16.mp4 --clip-start 36.5] [--peek 0,1,..] [--chrome PATH]"""
import argparse, json, math, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
from common import (RATE, PFPS, timeline, fake_mouth, synth, mix, render, S, E, Dd, wt)

HERE = Path(__file__).resolve().parent
FOOT_Y = 742            # dono ke pair screen par (subtitle 752 se shuru)
GX, BX = 160, 352       # Golu / Bhaiya ka beech; Bhaiya ka daayan kinara < 470 (Instagram icons 485 se)
GW, BW = 220, 232

CLIP_LEN, END_LEN = 11.7, 2.0   # Clause 32 ki asli class (ट्रिक) + aakhri card

def plan(lines, total):
    s = lambda k: S(lines, k); e = lambda k: E(lines, k); d = lambda k: Dd(lines, k)
    w = lambda lid, nd, n=0, f=.5: wt(lines, lid, nd, n, f)
    clipT = e("course") + .2
    ev = dict(
        news=0.05, freeze=0.85, hook=s("hook"), khabar=w("hook", "ख़बर", 0, .4), nahi=w("hook", "नहीं", 0, .85),
        ghar=s("ghar"), badhegi=w("ghar", "बढ़ेगी।", 0, .9),
        aayog=s("aayog"), pakke=w("aayog", "पक्के", 0, .35), alag=w("aayog", "अलग", 0, .75), gds=w("aayog", "GDS", 0, .55),
        pichli=s("pichli"), y2016=w("pichli", "2016", 0, .35), y2018=w("pichli", "2018", 0, .65), dhai=w("pichli", "ढाई", 0, .85),
        isbaar=s("isbaar"), committee=s("committee"), banitak=w("committee", "बनी", 0, .7),
        faisla=s("faisla"), intzaar=w("faisla", "इंतज़ार", 0, .3), mts=w("faisla", "MTS-पोस्टमैन", 0, .55), seedhe=w("faisla", "सीधे", 0, .75),
        cta=s("cta"), ready=w("cta", "READY…", 0, .3), dm=w("cta", "DM", 0, .9),
        course=s("course"), clipT=clipT, endT=clipT + CLIP_LEN, cross=clipT + 3.5, sahi=clipT + 4.3, trick=clipT + 6.4,
    )
    bgs = [[0, "ghar", "cut"], [s("aayog") - .05, "dak_bhawan", "slide"], [s("pichli") - .05, "track", "slide"],
           [s("isbaar") - .05, "committee", "slide"], [s("faisla") - .05, "study", "slide"], [s("cta") - .05, "verandah", "slide"]]
    fy = lambda sc: max(470, FOOT_Y - 268 / sc)
    # चौड़े शॉट (1.0–1.06): बैकग्राउंड हमेशा साफ़ दिखे
    cam = [[0, 270, fy(1.0), 1.0, 0], [ev["freeze"], 270, fy(1.0), 1.0, 0], [ev["freeze"] + .1, 270, fy(1.05), 1.05, 0, "whip"],
           [e("hook"), 270, fy(1.05), 1.05, 0], [s("ghar") + .3, 268, fy(1.03), 1.03, 0],
           [s("aayog") + .4, 270, fy(1.0), 1.0, 0, "whip"], [e("aayog"), 270, fy(1.02), 1.02, 0],
           [s("pichli") + .4, 270, fy(1.0), 1.0, 0, "whip"], [ev["dhai"], 270, fy(1.02), 1.02, 0], [ev["dhai"] + .15, 270, fy(1.06), 1.06, 0, "whip"],
           [s("isbaar") + .4, 270, fy(1.0), 1.0, 0, "whip"], [ev["banitak"], 270, fy(1.02), 1.02, 0], [ev["banitak"] + .15, 270, fy(1.06), 1.06, 0, "whip"],
           [s("faisla") + .4, 270, fy(1.0), 1.0, 0, "whip"], [e("faisla"), 270, fy(1.03), 1.03, 0],
           [s("cta") + .3, 270, fy(1.0), 1.0, 0, "whip"], [total, 270, fy(1.0), 1.0, 0]]
    shakes = [[ev["freeze"], 7, .35], [ev["dhai"], 5, .3], [ev["banitak"], 6, .35]]
    W1, W2 = s("pichli"), s("faisla")
    gk = [[0, GX, 1]]; bk = [[0, 760, 1], [ev["freeze"] + .05, 760, 1], [ev["hook"] + .55, BX, 1]]   # भैया फ़्रीज़ के बाद अंदर आते हैं
    for W in (W1, W2):
        gk += [[W - .12, GX, 1], [W + .22, -160, 1], [W + .3, -160, 1], [W + 1.0, GX, 1]]
        bk += [[W - .12, BX, 1], [W + .22, 720, 1], [W + .3, -60, 1], [W + 1.15, BX, 1]]
    gk += [[ev["course"] - .3, GX, 1], [ev["course"] - .1, GX, 0]]
    bk += [[ev["course"] - .3, BX, 1], [ev["course"] - .1, BX, 0]]
    sfx = [["news", ev["news"]], ["scratch", ev["freeze"]], ["slam", ev["freeze"] + .02], ["swoosh", ev["hook"] + .1],
           ["hop", ev["badhegi"]], ["whoosh", s("aayog") - .05], ["stamp", ev["alag"]],
           ["whoosh", s("pichli") - .05], ["pop", ev["y2016"]], ["pop", ev["y2018"]], ["slam", ev["dhai"]],
           ["whoosh", s("isbaar") - .05], ["tick", ev["committee"]], ["tick", ev["committee"] + .5], ["tick", ev["committee"] + 1.0], ["slam", ev["banitak"]],
           ["whoosh", s("faisla") - .05], ["page", ev["intzaar"]], ["shimmer", ev["seedhe"]], ["ding", ev["seedhe"] + .1],
           ["whoosh", s("cta") - .05], ["pop", ev["ready"]], ["send", ev["dm"]],
           ["whoosh", ev["course"] - .1], ["pop", ev["clipT"] - .05], ["coin", ev["endT"]]]
    return dict(ev=ev, bgs=bgs, cam=cam, shakes=shakes, gk=gk, bk=bk, sfx=sfx)

def interp(keys, t):
    if t <= keys[0][0]: return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0]); u = u * u * (3 - 2 * u)
            return [a[i] + (b[i] - a[i]) * u for i in (1, 2)]
    return keys[-1][1:]

def direction(lines, P, t):
    ev = P["ev"]; cur = lines[0]["id"]
    for l in lines:
        if t >= l["t"] - .05: cur = l["id"]
    gm, gg, gs, gf = "happy", "open", .6, .55
    bm, bg, bs, bf = "happy", "open", .6, -.55
    air = 0.0
    if t < ev["freeze"]:   # ख़बर देखकर ख़ुशी से उछलता गोलू
        gm, gg, gs = "happy", "raise", 1.0
        u = (t - .3) / .9; air = math.sin(math.pi * u) if 0 <= u <= 1 else 0
    elif cur == "hook":
        gm, gg, gs = "surprise", ("raise" if t < ev["hook"] + .2 else "open"), .8
        bm, bg, bs = "concern", "stop", .9
    elif cur == "ghar":
        gm, gg, gs = "sad", "headhold", .9; bm, bg = "concern", "open"
    elif cur == "aayog":
        gm, gg = "concern", "chin"; bm, bg, bs = "concern", ("right" if t < ev["alag"] else "open"), .9
    elif cur == "pichli":
        gm, gg = ("think", "chin") if t < ev["dhai"] else ("sad", "headhold")
        bm, bg, bs = "concern", "right", .9
    elif cur == "isbaar":
        gm, gg, gs = "concern", "open", 1.0; bm, bg = "concern", "chin"
    elif cur == "committee":
        gm, gg = ("concern", "open") if t < ev["banitak"] else ("surprise", "headhold")
        bm, bg, bs = "concern", "left", .9
    elif cur == "faisla":
        gm, gg = ("think", "chin") if t < ev["seedhe"] else ("happy", "thumbs")
        bm, bg, bs = ("concern", "open", .85) if t < ev["mts"] else ("happy", "pointup", 1.0)
    elif cur == "cta":
        gm, gg, gs = "happy", ("pointup" if t < ev["dm"] else "thumbs"), .95; bm, bg, bs = "happy", "welcome", .85
    elif cur == "course":
        bm, bg, bs = "happy", "pointup", .95
    return (gm, gg, gs, gf, air), (bm, bg, bs, bf, 0.0)

def puppets(core, lines, P, mouths, total, out):
    sys.path[:0] = [str(core), str(core / "naya_niyam_reel")]
    from hires_puppet import puppet_hi
    n = math.ceil(total * PFPS)
    for who in ("golu", "bhaiya"): (out / who).mkdir(parents=True, exist_ok=True)
    for f in range(n):
        t = f / PFPS
        gd, bd = direction(lines, P, t)
        spk = next((l["who"] for l in lines if l["t"] <= t < l["t"] + l["d"]), None)
        lips = tuple(float(x) for x in mouths[min(f, len(mouths) - 1)])
        for who, dd, keys in (("golu", gd, P["gk"]), ("bhaiya", bd, P["bk"])):
            mood, gest, st, facing, air = dd
            x0 = interp(keys, t - .05)[0]; x1 = interp(keys, t + .05)[0]
            walking = min(1.0, abs(x1 - x0) / 25)
            wob = .55 + .4 * math.sin(t * 2.9 + (who == "bhaiya")) ** 2
            im = puppet_hi(3, who == "golu", t, walking, facing if walking < .2 else (.7 if x1 > x0 else -.7),
                           lips if spk == who else None, mood, (max(st * .9, wob * st), gest), facing, air,
                           .12 * math.sin(t * 2.3 + (who == "golu")))
            im.save(out / who / f"{f:04d}.png", compress_level=1)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", required=True); ap.add_argument("--out", required=True); ap.add_argument("--bgdir", required=True)
    ap.add_argument("--voices"); ap.add_argument("--clip"); ap.add_argument("--clip-start", type=float, default=36.5)
    ap.add_argument("--peek"); ap.add_argument("--chrome"); ap.add_argument("--name", default="GDS_8va_Vetan_Aayog.mp4")
    a = ap.parse_args()
    core, out = Path(a.core).resolve(), Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    rows = json.loads((HERE / "dialogue.json").read_text(encoding="utf-8"))
    lines, total, audio = timeline(rows, a.voices)
    total = E(lines, "course") + .2 + CLIP_LEN + END_LEN
    P = plan(lines, total)
    if a.voices:
        sys.path.insert(0, str(core))
        from postal_edge_lip_shapes import measure_mouth
        full = np.zeros(int(total * RATE) + RATE, np.float32)
        for t0, wv in audio:
            i = int(t0 * RATE); full[i:i + len(wv)] += wv
        mouths = measure_mouth(full[::3], PFPS, total)
    else:
        mouths = fake_mouth(lines, total)
    if not (out / "golu" / "0000.png").exists() or a.voices:
        puppets(core, lines, P, mouths, total, out)
    for f in Path(a.bgdir).glob("bg_*.jpg"):
        shutil.copyfile(f, out / f.name)
    clip_frames = 0
    if a.clip:
        cd = out / "clip"; shutil.rmtree(cd, True); cd.mkdir()
        lead = P["ev"]["clipT"] - P["ev"]["course"]   # बोलते समय भी क्लास चलती दिखे (बिना आवाज़)
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(max(0, a.clip_start - lead)), "-t", str(CLIP_LEN + lead), "-i", a.clip,
                        "-vf", "fps=15,crop=iw*0.70:ih*0.76:iw*0.03:ih*0.19,scale=-2:660",
                        "-q:v", "3", str(cd / "%04d.jpg")], check=True)
        fs = sorted(cd.glob("*.jpg"))
        for i, f in enumerate(fs): f.rename(cd / f"{i:04d}.jpg")
        clip_frames = len(fs)
    data = dict(total=total, lines=lines, pfps=PFPS, nframes=math.ceil(total * PFPS), clipFrames=clip_frames,
                foot=FOOT_Y, gw=GW, bw=BW, **P)
    html = out / "scene.html"
    html.write_text((HERE / "scene.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, ensure_ascii=False)), encoding="utf-8")
    peek = [float(x) for x in a.peek.split(",")] if a.peek else None
    render(html, out, total, peek, a.chrome)
    if peek:
        print("PEEK done", round(total, 2)); return
    clip_audio = None
    if a.clip:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.clip_start), "-t", str(CLIP_LEN), "-i", a.clip, "-vn", "-ac", "1",
                              "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True).stdout
        if raw: clip_audio = (P["ev"]["clipT"], np.frombuffer(raw, dtype="<f4") * 1.55)
    pcm = (mix(total, audio + ([clip_audio] if clip_audio else []), P["sfx"]) * 32767).astype("<i2")
    wav = out / "mix.wav"
    with wave.open(str(wav), "wb") as wf:
        wf.setparams((1, 2, RATE, 0, "NONE", "not compressed")); wf.writeframes(pcm.tobytes())
    final = out / a.name
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-i", str(out / "frames" / "f%05d.jpg"), "-i", str(wav),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(final)], check=True)
    shutil.rmtree(out / "frames")
    (out / "timeline.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE", final, round(total, 2))

if __name__ == "__main__":
    main()
