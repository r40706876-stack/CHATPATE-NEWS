"""Beat Mechanization reel (Postal Edge, Golu + Dakia Bhaiya).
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
        slam=.62, stamps=[1.38, 1.62, 1.86], buzz=0.05, flood=2.35,
        ruk=s("order"), sub=w("order", "सब-डिवीज़न", 0, .3), div=w("order", "डिवीज़न", 1, .45), hold=w("order", "होल्ड", 0, .85),
        trca=s("trca") + .1, nahi=w("trca", "नहीं", 0, .8),
        faayda=w("money", "फ़ायदा", 0, .08), gaadi=w("money", "गाड़ी", 0, .2), km=w("money", "किलोमीटर", 0, .35),
        mahine=w("money", "महीने", 0, .5), r98=w("money", "98", 0, .62), petrol=w("money", "पेट्रोल", 0, .85),
        kharcha=w("money", "खर्चा", 0, .95),
        dl=w("docs", "DL", 0, .1), rc=w("docs", "RC", 0, .2), bima=w("docs", "बीमा", 0, .3), reg=w("docs", "रजिस्टर", 0, .55),
        bhule=w("docs", "भूले", 0, .7), gine=w("docs", "गिने", 0, .8),
        sev=w("save", "सेव", 0, .15), bhejo=w("save", "भेजो", 0, .4), aadesh=w("save", "आदेश", 1, .9),
        q1=w("qs", "पेट्रोल", 0, .25), q2=w("qs", "टारगेट", 0, .55), q3=w("qs", "BPM", 0, .8),
        nxt=s("next"), follow=w("next", "फ़ॉलो", 0, .7), course=s("course"),
    )
    # background kram: (samay, naam, transition)
    bgs = [[0, "bo_counter", "cut"], [ev["ruk"] + .45, "office", "slide"], [s("money") - .05, "village", "slide"],
           [ev["r98"] - .1, "repair", "slide"], [ev["petrol"] - .1, "petrol", "slide"], [s("docs") - .05, "desk", "slide"],
           [s("save") - .05, "verandah", "slide"], [s("qs") - .05, "sunset", "slide"]]
    # camera: [t, cx, cy, scale, rot, mode]
    face = (GX + 25, FOOT_Y - 215)
    fy = lambda sc: max(470, FOOT_Y - 268 / sc)     # pair hamesha subtitle (752) se upar
    cam = [[0, face[0], face[1] + 10, 2.25, 0], [.58, face[0], face[1] + 40, 2.35, 0], [.78, face[0] + 10, face[1] + 70, 2.0, -1.5, "whip"],
           [1.2, 265, 560, 1.15, 0, "whip"], [2.3, 262, 555, 1.2, 0], [ev["ruk"] - .02, 258, 545, 1.24, 0],
           [ev["ruk"] + .12, 268, fy(1.12), 1.12, 1.5, "whip"], [ev["ruk"] + .5, 270, fy(1.0), 1.0, 0, "whip"],
           [ev["sub"], 262, fy(1.05), 1.05, 0], [ev["hold"] + .1, 255, fy(1.12), 1.12, 0, "whip"], [e("order"), 258, fy(1.08), 1.08, 0],
           [ev["trca"] + .1, 270, fy(1.14), 1.14, -1, "whip"], [ev["nahi"] + .15, 270, fy(1.2), 1.2, 0, "whip"], [e("trca"), 270, fy(1.0), 1.0, 0, "whip"],
           [ev["km"], 270, fy(1.04), 1.04, 0], [ev["r98"] + .2, 275, fy(1.1), 1.1, 0, "whip"], [ev["petrol"] + .2, 275, fy(1.1), 1.1, 0, "whip"],
           [e("money"), 270, fy(1.0), 1.0, 0, "whip"], [ev["reg"] + .1, 270, fy(1.1), 1.1, 0, "whip"], [e("docs"), 270, fy(1.0), 1.0, 0, "whip"],
           [ev["aadesh"], 270, fy(1.04), 1.04, 0], [s("qs") + .2, GX + 70, fy(1.12), 1.12, 0, "whip"], [e("qs"), GX + 75, fy(1.15), 1.15, 0],
           [ev["nxt"] + .1, 270, fy(1.0), 1.0, 0, "whip"], [total, 270, fy(1.02), 1.02, 0]]
    shakes = [[ev["slam"], 9, .45], [ev["stamps"][0], 4, .2], [ev["stamps"][1], 4, .2], [ev["stamps"][2], 5, .25],
              [ev["ruk"] + .05, 6, .3], [ev["nahi"], 6, .3], [ev["bhule"], 4, .25]]
    # character jagah: [t, x, opacity]
    gk = [[0, GX, 1], [s("money") - .45, GX, 1], [s("money") - .05, -160, 1], [s("money") + .05, -160, 1], [s("money") + .75, GX - 10, 1],
          [s("qs") - .1, GX - 10, 1], [s("qs") + .5, GX + 20, 1], [ev["course"] - .3, GX + 20, 1], [ev["course"] - .1, GX + 20, 0]]
    bk = [[0, 720, 1], [ev["ruk"] - .02, 720, 1], [ev["ruk"] + .32, BX, 1], [s("money") - .45, BX, 1], [s("money") - .05, 720, 1], [s("money") + .05, -60, 1],
          [s("money") + .9, BX + 10, 1], [s("qs") - .1, BX + 10, 1], [s("qs") + .5, BX + 10, 1], [ev["course"] - .3, BX + 10, 1], [ev["course"] - .1, BX + 10, 0]]
    sfx = [["buzz", .02], ["buzz", .45], ["whoosh", ev["slam"] - .3], ["slam", ev["slam"]]]
    sfx += [["stamp", x] for x in ev["stamps"]] + [["type", ev["flood"] + k * .07] for k in range(8)]
    sfx += [["scratch", ev["ruk"] - .06], ["whoosh", ev["ruk"] + .4], ["tick", ev["sub"]], ["tick", ev["div"]], ["clank", ev["hold"]],
            ["pop", ev["trca"]], ["stamp", ev["nahi"]], ["shimmer", ev["faayda"]], ["whoosh", s("money") - .05], ["hop", ev["gaadi"]]]
    sfx += [["coin", ev["km"] + .25 + k * .32] for k in range(7)] + [["page", ev["mahine"]], ["whoosh", ev["r98"] - .1], ["ding", ev["r98"] + .1],
            ["whoosh", ev["petrol"] - .1], ["ding", ev["petrol"] + .1], ["shimmer", ev["kharcha"]]]
    sfx += [["whoosh", s("docs") - .05], ["tick", ev["dl"]], ["tick", ev["rc"]], ["tick", ev["bima"]], ["page", ev["reg"]],
            ["clank", ev["bhule"]], ["whoosh", s("save") - .05], ["pop", ev["sev"]], ["swoosh", ev["bhejo"]], ["send", ev["aadesh"]],
            ["whoosh", s("qs") - .05], ["pop", ev["q1"]], ["pop", ev["q2"]], ["pop", ev["q3"]], ["whoosh", ev["nxt"]], ["ding", ev["follow"]],
            ["whoosh", ev["course"] - .1], ["pop", ev["course"] + .6]]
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
    if cur == "hook":
        gm, gg, gs, gf = "sad", "headhold", .95, .1
        if t > 2.3: gm, gg = "surprise", "headhold"
    elif cur == "order":
        gm, gg, gs = ("surprise", "open", .7) if t < ev["hold"] else ("sad", "chin", .8)
        bm, bg, bs = ("concern", "stop", .95) if t < ev["ruk"] + .9 else ("happy", "left", .8)
    elif cur == "trca":
        gm, gg, gs = "surprise", "headhold", .9
        bm, bg, bs = "concern", "open", .7
    elif cur == "money":
        gm, gg = ("happy", "thumbs") if t > ev["mahine"] else ("think", "chin")
        bm, bg, bs = "happy", ("pointleft" if t < ev["r98"] else "right"), .9
    elif cur == "docs":
        gm, gg = ("surprise", "headhold") if t > ev["bhule"] else ("think", "chin")
        bm, bg, bs = ("concern", "stop", .9) if t > ev["bhule"] else ("happy", "pointup", .85)
    elif cur == "save":
        gm, gg = "happy", "thumbs"; bm, bg, bs = "happy", "welcome", .85
    elif cur == "qs":
        gm, gg, gs = "think", "raise", .95; bm, bg = "happy", "open"
    elif cur == "next":
        gm, gg = "happy", "open"; bm, bg, bs = "happy", "pointup", .9
    elif cur == "course":
        bm, bg, bs = "happy", "pointup", .95
    return (gm, gg, gs, gf), (bm, bg, bs, bf)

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
            mood, gest, st, facing = dd
            x0 = interp(keys, t - .05)[0]; x1 = interp(keys, t + .05)[0]
            walking = min(1.0, abs(x1 - x0) / 25)
            wob = .55 + .4 * math.sin(t * 2.9 + (who == "bhaiya")) ** 2
            im = puppet_hi(3, who == "golu", t, walking, facing if walking < .2 else (.7 if x1 > x0 else -.7),
                           lips if spk == who else None, mood, (max(st * .9, wob * st), gest), facing, 0,
                           .12 * math.sin(t * 2.3 + (who == "golu")))
            im.save(out / who / f"{f:04d}.png", compress_level=1)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", required=True); ap.add_argument("--out", required=True); ap.add_argument("--bgdir", required=True)
    ap.add_argument("--voices"); ap.add_argument("--clip"); ap.add_argument("--clip-start", type=float, default=36.5)
    ap.add_argument("--peek"); ap.add_argument("--chrome"); ap.add_argument("--name", default="Beat_Mechanization_ka_sach.mp4")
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
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.clip_start), "-t", "6.5", "-i", a.clip, "-vf", "fps=15,scale=-2:820",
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
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.clip_start), "-t", "6.5", "-i", a.clip, "-vn", "-ac", "1",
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
