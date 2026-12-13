"""GDS->MTS chhoot (relaxation) reel (Postal Edge, Golu + Dakia Bhaiya).
python build.py --core CORE --out OUT --bgdir BGDIR [--voices DIR] [--clip C16.mp4 --clip-start 36.5] [--peek 0,1,..] [--chrome PATH]"""
import argparse, json, math, shutil, subprocess, sys, wave
from pathlib import Path
import numpy as np
from common import (RATE, PFPS, timeline, fake_mouth, synth, mix, render, S, E, Dd, wt)

HERE = Path(__file__).resolve().parent
FOOT_Y = 742            # dono ke pair screen par (subtitle 752 se shuru)
GX, BX = 160, 352       # Golu / Bhaiya ka beech; Bhaiya ka daayan kinara < 470 (Instagram icons 485 se)
GW, BW = 220, 232

def plan(lines, total):
    s = lambda k: S(lines, k); e = lambda k: E(lines, k); d = lambda k: Dd(lines, k)
    w = lambda lid, nd, n=0, f=.5: wt(lines, lid, nd, n, f)
    ev = dict(
        quiz=s("quiz"), y2=w("quiz", "सवाल!", 0, .35), mts=w("quiz", "MTS", 0, .7), haana=w("quiz", "हाँ", 0, .88),
        na=s("na"), niyam=w("na", "नियम", 0, .4),
        galat=s("galat"), y2024=w("galat", "2024", 0, .15), chhoot=w("galat", "छूट", 0, .45), baithe=w("galat", "बैठे", 0, .9),
        are=s("are"),
        pakka=s("pakka"), y2026=w("pakka", "2026", 0, .2), postman=w("pakka", "Postman", 0, .3), dhyan=w("pakka", "ध्यान", 0, .55),
        aadesh=w("pakka", "आदेश", 0, .7), d30=w("pakka", "30", 0, .85),
        kaise=s("kaise"), kaisew=w("kaise", "कैसे", 0, .6),
        josh=s("josh"), vac=w("josh", "vacancy", 0, .2), ummeed=w("josh", "उम्मीद", 0, .4), poore=w("josh", "पूरे", 0, .55),
        intzar=w("josh", "इंतज़ार", 0, .72), aaj=w("josh", "आज", 0, .92),
        cta=s("cta"), comment=w("cta", "कमेंट", 0, .25), taiyar=w("cta", "तैयार", 0, .45), sev=w("cta", "सेव", 0, .6), bhejo=w("cta", "भेजो", 0, .95),
        course=s("course"),
        guide=w("course", "गाइड", 0, .1), pari=w("course", "परिभाषा", 0, .3), niyam2=w("course", "चित्रों", 0, .45),
        chitro=w("course", "चित्रों", 0, .45), site=w("course", "postaledge.in", 0, .85), demo=w("course", "डेमो", 0, .7),
    )
    ev["niyam"] = ev["niyam2"]  # course list ke liye (scene.html V.niyam)
    ev["na_word"] = w("na", "ना!", 0, .05)
    bgs = [[0, "quiz", "cut"], [max(ev["y2024"], ev["galat"] + 1.3) - .2, "dak_bhawan", "slide"], [s("pakka") - .05, "exam_hall", "slide"],
           [s("kaise") - .05, "study", "slide"], [s("josh") - .05, "track", "slide"], [s("cta") - .05, "verandah", "slide"]]
    fy = lambda sc: max(470, FOOT_Y - 268 / sc)
    bface = (BX - 5, FOOT_Y - 222); gface = (GX + 20, FOOT_Y - 215)
    cam = [[0, bface[0], bface[1] + 20, 2.1, 0], [ev["y2"], bface[0] - 10, bface[1] + 40, 1.9, 0],
           [ev["mts"] + .1, 270, fy(1.0), 1.0, 0, "whip"], [s("na") - .05, 268, fy(1.02), 1.02, 0],
           [s("na") + .12, gface[0] + 30, fy(1.4), 1.4, -1.2, "whip"], [e("na"), gface[0] + 30, fy(1.45), 1.45, 0],
           [ev["galat"] + .1, 270, fy(1.0), 1.0, 0, "whip"], [ev["galat"] + 1.0, 270, fy(1.02), 1.02, 0],
           [ev["galat"] + 1.5, 270, fy(1.0), 1.0, 0, "whip"], [ev["baithe"], 268, fy(1.06), 1.06, 0],
           [s("are") + .1, gface[0] + 30, fy(1.3), 1.3, 0, "whip"], [e("are"), gface[0] + 30, fy(1.3), 1.3, 0],
           [s("pakka") + .4, 270, fy(1.0), 1.0, 0, "whip"], [ev["dhyan"], 272, fy(1.04), 1.04, 0], [ev["d30"] + .1, 268, fy(1.12), 1.12, 0, "whip"],
           [e("pakka"), 268, fy(1.1), 1.1, 0], [s("kaise") + .3, gface[0] + 40, fy(1.25), 1.25, 0, "whip"], [e("kaise"), gface[0] + 40, fy(1.28), 1.28, 0],
           [s("josh") + .4, 270, fy(1.0), 1.0, 0, "whip"], [ev["intzar"], 270, fy(1.04), 1.04, 0], [ev["aaj"] + .1, 272, fy(1.12), 1.12, 0, "whip"],
           [e("josh"), 272, fy(1.1), 1.1, 0], [s("cta") + .3, 270, fy(1.0), 1.0, 0, "whip"], [total, 270, fy(1.02), 1.02, 0]]
    shakes = [[ev["galat"] + .02, 7, .35], [ev["d30"], 5, .3], [ev["kaisew"] - .2, 6, .35], [ev["aaj"], 5, .3]]
    W1, W2 = s("pakka"), s("josh")
    gk = [[0, GX, 1]]; bk = [[0, BX, 1]]
    for W in (W1, W2):
        gk += [[W - .12, GX, 1], [W + .22, -160, 1], [W + .3, -160, 1], [W + 1.0, GX, 1]]
        bk += [[W - .12, BX, 1], [W + .22, 720, 1], [W + .3, -60, 1], [W + 1.15, BX, 1]]
    gk += [[ev["course"] - .3, GX, 1], [ev["course"] - .1, GX, 0]]
    bk += [[ev["course"] - .3, BX, 1], [ev["course"] - .1, BX, 0]]
    sfx = [["ding", ev["quiz"] + .05], ["tick", ev["y2"]], ["tick", ev["y2"] + .5], ["tick", ev["y2"] + 1.0], ["tick", ev["mts"]], ["pop", ev["haana"]], ["pop", ev["haana"] + .35],
           ["buzz", ev["na_word"]], ["clank", ev["galat"] + .02], ["shimmer", ev["galat"] + .35],
           ["whoosh", max(ev["y2024"], ev["galat"] + 1.3) - .2], ["stamp", ev["chhoot"]], ["pop", ev["baithe"]], ["hop", ev["are"] + .1],
           ["whoosh", s("pakka") - .05], ["pop", ev["y2026"]], ["page", ev["aadesh"]], ["slam", ev["d30"]],
           ["whoosh", s("kaise") - .05]] + [["hop", ev["kaisew"] - .25 + k * .12] for k in range(4)] + [
           ["whoosh", s("josh") - .05], ["tick", ev["ummeed"]], ["swoosh", ev["intzar"]], ["shimmer", ev["aaj"]], ["ding", ev["aaj"] + .1],
           ["whoosh", s("cta") - .05], ["pop", ev["comment"]], ["send", ev["taiyar"]], ["pop", ev["sev"]], ["swoosh", ev["bhejo"]],
           ["whoosh", ev["course"] - .1], ["pop", ev["guide"]], ["pop", ev["pari"]], ["pop", ev["chitro"]], ["coin", ev["site"]], ["pop", ev["demo"]]]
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
    if cur == "quiz":
        gm, gg, gs = "think", "chin", .85
        bm, bg, bs = "happy", ("pointleft" if t > ev["y2"] else "raise"), .9
    elif cur == "na":
        gm, gg, gs = "happy", "raise", .95; bm, bg = "think", "chin"
    elif cur == "galat":
        gm, gg = ("surprise", "headhold") if t < ev["y2024"] + .4 else ("surprise", "open")
        bm, bg, bs = ("happy", "stop", .95) if t < ev["y2024"] else ("happy", "right", .85)
    elif cur == "are":
        gm, gg, gs = "surprise", "raise", 1.0
        u = (t - ev["are"]) / .55
        air = math.sin(math.pi * u) if 0 <= u <= 1 else 0
    elif cur == "pakka":
        gm, gg = ("think", "chin") if t < ev["d30"] else ("surprise", "headhold")
        bm, bg, bs = ("concern", "stop", .85) if t < ev["y2026"] else (("happy", "pointup", .85) if t < ev["dhyan"] else ("concern", "right", .95))
    elif cur == "kaise":
        gm, gg, gs = "surprise", "headhold", 1.0; bm, bg = "concern", "open"
    elif cur == "josh":
        gm, gg = ("think", "chin") if t < ev["poore"] else ("happy", "thumbs")
        bm, bg, bs = ("happy", "pointup", .95) if t < ev["intzar"] else ("happy", "raise", 1.0)
    elif cur == "cta":
        gm, gg, gs = "happy", ("pointup" if t < ev["sev"] else "thumbs"), .95; bm, bg, bs = "happy", "welcome", .85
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
    ap.add_argument("--peek"); ap.add_argument("--chrome"); ap.add_argument("--name", default="MTS_Chhoot_Taiyari_Aaj_Se.mp4")
    a = ap.parse_args()
    core, out = Path(a.core).resolve(), Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    rows = json.loads((HERE / "dialogue.json").read_text(encoding="utf-8"))
    lines, total, audio = timeline(rows, a.voices)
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
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.clip_start), "-t", "8", "-i", a.clip, "-vf", "fps=15,scale=-2:820",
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
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.clip_start), "-t", "8", "-i", a.clip, "-vn", "-ac", "1",
                              "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True).stdout
        if raw: clip_audio = (P["ev"]["course"] - .05, np.frombuffer(raw, dtype="<f4") * .14)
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
