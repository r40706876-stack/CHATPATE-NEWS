"""Postal Edge reel: GDS se MTS 2026 - Bihar aur Rajasthan ka asli cutoff (~30 sec).

Usage: python body.py <voice_dir_with_voiceN.wav> <out_dir>
Numbers come from the official India Post result PDFs (Bihar 22.11.2026, Rajasthan 21.09.2026),
read and cross-checked on the PDF pages. PwBD selections are not counted as the last selection.
"""
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "promotion_2027_hook"))
from render import backdrop, box, font, label  # noqa: E402  (approved Postal Edge look)
from hook_puppet import puppet  # noqa: E402
from postal_edge_lip_shapes import measure_mouth  # noqa: E402

ASSETS = HERE.parent / "promotion_2027_episode" / "assets"
W, H, FPS, RATE = 1080, 1920, 24, 48000
CREAM, RED, INK, PALE = "#fff4e6", "#772838", "#342721", "#f1dfcb"
ROWS = json.loads((HERE / "dialogue.json").read_text())
TARGET = 30.0

CAPTIONS = (
    ("रुको GDS साथियो!", "MTS का रिज़ल्ट आ गया!"),
    ("100 में 100?!", "मैं तो 60 सोच रहा था!"),
    ("बिहार में UR का आखिरी चयन", "94 पर रुका।"),
    ("OBC 92, SC 84,", "ST 82"),
    ("और राजस्थान में?",),
    ("वहाँ टॉप 82,", "और आखिरी चयन 80 पर।"),
    ("मतलब हर एक नंबर कीमती है।", "अपना लेवल Postal Edge के", "फ्री मॉक में जाँचो।"),
    ("अपने राज्य का कटऑफ चाहिए?", "कमेंट में राज्य का नाम लिखो,", "अगली वीडियो उसी पर।"),
)

# Official 2026 GDS -> MTS selections (Paper-I, out of 100): (category, highest, last selected)
BIHAR = (("UR", 100, 94), ("OBC", 94, 92), ("EWS", 94, 94), ("SC", 94, 84), ("ST", 92, 82))
RAJASTHAN = (("UR", 82, 80), ("OBC", 80, 80), ("EWS", 80, 80), ("SC", 80, 80), ("ST", 80, 78))
STATES = {
    "bihar": ("बिहार", BIHAR, "स्रोत: बिहार सर्कल का आधिकारिक रिज़ल्ट · 22.11.2026"),
    "raj": ("राजस्थान", RAJASTHAN, "स्रोत: राजस्थान सर्कल का आधिकारिक रिज़ल्ट · 21.09.2026"),
}
CHIPS = ("UP", "MP", "झारखंड", "छत्तीसगढ़", "हरियाणा", "गुजरात", "महाराष्ट्र", "बंगाल")


def run(*args, **kw):
    return subprocess.run(args, check=True, **kw)


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def type_line(d, text, x, y, size, color=INK, limit=845, bold=True):
    parts = re.findall(r"[ऀ-ॿ]+|[^ऀ-ॿ]+", text)
    fonts = [font(size, bool(re.match("[ऀ-ॿ]", p)), bold) for p in parts]
    width = sum(d.textlength(p, font=f) for p, f in zip(parts, fonts))
    if width > limit and size > 19:
        return type_line(d, text, x, y, size - 2, color, limit, bold)
    x -= width / 2
    for p, f in zip(parts, fonts):
        d.text((round(x), y), p, font=f, fill=color, anchor="ls")
        x += d.textlength(p, font=f)


def panel(im, b, fill=CREAM):
    x, y, e, f = map(round, b)
    sh = Image.new("RGBA", (e - x + 58, f - y + 58))
    box(ImageDraw.Draw(sh), (23, 18, e - x + 23, f - y + 18), (58, 27, 23, 145), 28)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(13)), (x - 16, y - 8))
    box(ImageDraw.Draw(im), (x, y, e, f), fill, 27, "#dbc4a7", 2)


def brand(im):
    d = ImageDraw.Draw(im)
    box(d, (104, 143, 976, 205), "#f6ebdd", 14)
    label(d, "POSTAL EDGE", (250, 185), 31, RED)
    label(d, "postaledge.in", (826, 185), 28, "#5e4037")
    box(d, (300, 226, 780, 286), "#1f2f4f", 30)
    type_line(d, "GDS → MTS · कटऑफ 2026", 540, 268, 34, "#fff4e4", 450)


def heading(im, top, bottom=None):
    d = ImageDraw.Draw(im)
    type_line(d, top, 540, 371, 62, "#fff4e4", 865)
    if bottom:
        type_line(d, bottom, 540, 423, 32, "#ecd2ac", 862)


# ---------------- scenes ----------------
def whatsapp(im, number, alert_t, stamp_t=None, reply_t=None):
    x0, y0, x1, y1 = 110, 318, 970, 1010
    panel(im, (x0, y0, x1, y1), "#efe6d8")
    d = ImageDraw.Draw(im)
    box(d, (x0, y0, x1, y0 + 96), "#075e54", 27)
    d.rectangle((x0, y0 + 60, x1, y0 + 96), fill="#075e54")
    type_line(d, "GDS परीक्षा ग्रुप", 330, y0 + 58, 40, "#ffffff", 400)
    type_line(d, "234 सदस्य", 330, y0 + 88, 24, "#cfe9e4", 400)
    bx0, by0, bx1, by1 = x0 + 34, y0 + 122, x1 - 60, y1 - (118 if reply_t is not None else 34)
    box(d, (bx0, by0, bx1, by1), "#ffffff", 24)
    type_line(d, "~ राकेश BPM", bx0 + 120, by0 + 50, 28, "#d35400", 300)
    type_line(d, "MTS रिज़ल्ट आ गया!", (bx0 + bx1) / 2, by0 + 108, 54, INK, 700)
    box(d, ((bx0 + bx1) / 2 - 250, by0 + 132, (bx0 + bx1) / 2 + 250, by0 + 192), "#f3efe8", 12)
    box(d, ((bx0 + bx1) / 2 - 236, by0 + 142, (bx0 + bx1) / 2 - 170, by0 + 182), "#e53935", 8)
    label(d, "PDF", ((bx0 + bx1) / 2 - 203, by0 + 174), 24, "#ffffff")
    type_line(d, "MTS_Result_2026.pdf", (bx0 + bx1) / 2 + 40, by0 + 174, 28, "#444444", 380)
    type_line(d, "चयन हुआ — 100 में से", (bx0 + bx1) / 2, by0 + 250, 38, "#555555", 600)
    type_line(d, str(number), (bx0 + bx1) / 2 - 90, by0 + 395, 165, RED, 600)
    if stamp_t is not None and stamp_t >= 0:
        type_line(d, "बिहार · UR में सबसे ऊँचा अंक", (bx0 + bx1) / 2, by0 + 448, 30, "#6b4b3e", 600)
    # pulsing alert badge
    s = 1 + .08 * math.sin(alert_t * 9)
    badge = Image.new("RGBA", (260, 90))
    bd = ImageDraw.Draw(badge)
    box(bd, (4, 4, 256, 86), "#e53935", 40)
    type_line(bd, "अलर्ट!", 130, 62, 44, "#ffffff", 230)
    badge = badge.rotate(-8, resample=Image.Resampling.BICUBIC, expand=True)
    badge = badge.resize((round(badge.width * s), round(badge.height * s)), Image.Resampling.BICUBIC)
    im.alpha_composite(badge, (bx1 - badge.width + 40, by0 - 40))
    if stamp_t is not None and stamp_t >= 0:
        p = ease(stamp_t / .22)
        scale = 1.9 - .9 * p
        st = Image.new("RGBA", (330, 140))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((8, 8, 322, 132), radius=18, outline=RED, width=11, fill=(255, 250, 240, 170))
        type_line(sd, "चयन!", 165, 100, 80, RED, 300)
        st = st.rotate(-13, resample=Image.Resampling.BICUBIC, expand=True)
        st = st.resize((round(st.width * scale), round(st.height * scale)), Image.Resampling.BICUBIC)
        a = np.asarray(st).copy()
        a[:, :, 3] = (a[:, :, 3] * min(1, .25 + p)).astype(np.uint8)
        st = Image.fromarray(a)
        im.alpha_composite(st, (round(bx1 - 150 - st.width / 2), round(by0 + 330 - st.height / 2)))
        if stamp_t < .12:  # flash on impact
            fl = Image.new("RGBA", (W, H), (255, 255, 255, round(120 * (1 - stamp_t / .12))))
            im.alpha_composite(fl)
    if reply_t is not None and reply_t >= 0:
        p = ease(reply_t / .25)
        d = ImageDraw.Draw(im)
        y = round(y1 - 104 + 24 * (1 - p))
        box(d, (x1 - 360, y, x1 - 40, y + 84), "#d9fdd3", 22)
        type_line(d, "100?!", x1 - 200, y + 60, 48, INK, 300)
        type_line(d, "गोलू", x1 - 400, y + 56, 28, "#2e7d32", 120)


def table_card(im, key, t, appear, highlight, slide=0.):
    name, rows, src = STATES[key]
    dx = round(W * slide)
    x0, y0, x1, y1 = 90 + dx, 318, 990 + dx, 1010
    panel(im, (x0, y0, x1, y1), "#fbecda")
    d = ImageDraw.Draw(im)
    box(d, (x0 + 24, y0 + 22, x1 - 24, y0 + 108), RED, 16)
    type_line(d, f"{name} · GDS से MTS 2026", (x0 + x1) / 2, y0 + 82, 50, CREAM, 820)
    cols = (x0 + 150, x0 + 445, x0 + 730)
    for cx, word in zip(cols, ("वर्ग", "सबसे ऊँचा", "आखिरी चयन")):
        type_line(d, word, cx, y0 + 150, 32, RED, 260)
    for i, (cat, top, last) in enumerate(rows):
        a = ease((t - .07 * i) / .22) if appear else 1
        if a <= .02:
            continue
        y = y0 + 172 + i * 88 + round(24 * (1 - a))
        on = highlight == i
        fill = "#ffffff" if on else "#f6e3cc"
        box(d, (x0 + 40, y, x1 - 40, y + 76), fill, 16, RED if on else None, 5 if on else 2)
        type_line(d, cat, cols[0], y + 54, 42, INK, 220)
        type_line(d, str(top), cols[1], y + 54, 44, INK, 220)
        pulse = 1 + (.12 * math.sin(min(1, t * 2.2) * math.pi) if on else 0)
        bw = round(120 * pulse)
        box(d, (cols[2] - bw, y + 6, cols[2] + bw, y + 70), "#ffe9a6" if not on else RED, 14)
        type_line(d, str(last), cols[2], y + 56, round(46 * pulse), RED if not on else CREAM, 220)
    type_line(d, src, (x0 + x1) / 2, y1 - 22, 24, "#7a5a48", 840)


def compare(im, t, dur):
    heading(im, "UR का आखिरी चयन", "GDS से MTS 2026 · 100 में से")
    for i, (name, val, x) in enumerate((("बिहार", 94, 120), ("राजस्थान", 80, 570))):
        a = ease((t - .12 * i) / .3)
        y = 450 + round(30 * (1 - a))
        panel(im, (x, y, x + 390, y + 340), CREAM)
        d = ImageDraw.Draw(im)
        box(d, (x + 16, y + 16, x + 374, y + 96), RED, 16)
        type_line(d, name, x + 195, y + 74, 48, CREAM, 340)
        shown = round(val * ease((t - .12 * i) / .55))
        type_line(d, str(shown), x + 195, y + 260, 160, RED, 360)
        type_line(d, "अंक", x + 195, y + 318, 32, INK, 300)
    p = ease((t - dur * .42) / .3)
    if p > .03:
        y = 815 + round(24 * (1 - p))
        panel(im, (100, y, 980, y + 195), "#2f211e")
        d = ImageDraw.Draw(im)
        type_line(d, "अपना लेवल जाँचो", 540, y + 66, 46, "#f4cca1", 820)
        box(d, (230, y + 92, 850, y + 172), "#ecc48e", 40)
        type_line(d, "फ्री मॉक · postaledge.in", 540, y + 148, 44, INK, 580)


def comment_card(im, t, dur):
    heading(im, "आपके राज्य का कटऑफ?", "कमेंट करो · अगली वीडियो उसी पर")
    panel(im, (90, 450, 990, 1015), "#fbecda")
    d = ImageDraw.Draw(im)
    bob = round(8 * math.sin(t * 5))
    box(d, (450, 478 + bob, 630, 584 + bob), RED, 28)
    d.polygon(((485, 580 + bob), (485, 625 + bob), (528, 582 + bob)), fill=RED)
    for k in range(3):
        d.ellipse((493 + k * 50, 517 + bob, 521 + k * 50, 545 + bob), fill=CREAM)
    type_line(d, "कमेंट में अपना राज्य लिखो", 540, 690, 56, RED, 840)
    for i, word in enumerate(CHIPS):
        a = ease((t - .25 - .07 * i) / .2)
        if a < .03:
            continue
        cx = 260 + (i % 4) * 187
        cy = 725 + (i // 4) * 92 + round(16 * (1 - a))
        box(d, (cx - 84, cy, cx + 84, cy + 74), "#ffffff", 37, "#d9b48f", 3)
        type_line(d, word, cx, cy + 52, 32, INK, 150)
    p = ease((t - dur * .55) / .3)
    if p > .03:
        box(d, (150, 920, 930, 995), "#2f211e", 20)
        type_line(d, "सेव करो · साथी को भेजो", 540, 972, 40, "#f4cca1", 740)


# ---------------- background, cast, caption ----------------
@lru_cache(maxsize=6)
def grade_scene(name):
    bg = backdrop(ASSETS / f"{name}.webp")
    bg = ImageEnhance.Color(bg).enhance(.83)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    x = np.linspace(-1, 1, W, dtype=np.float32)[None, :]
    top = (.36 * np.exp(-((y - .188) / .22) ** 2) + .09 * x * x + .08 * y)
    veil = Image.new("RGBA", (W, H), (37, 24, 26))
    veil.putalpha(Image.fromarray(np.uint8(255 * np.clip(top, 0, .70))))
    bg.alpha_composite(veil)
    return bg


ROOM = {"hook_a": "counter", "hook_b": "counter", "bihar_ur": "study", "bihar_rest": "study",
        "raj_q": "study", "raj_a": "study", "compare": "notebook", "comment": "outside"}


def moving_room(scene, t, dur):
    bg = grade_scene(ROOM[scene])
    p = ease(t / dur)
    zoom = 1.035 + .023 * p
    cw, ch = round(W / zoom), round(H / zoom)
    ax = round((W - cw) * (.33 + .27 * p))
    ay = round((H - ch) * (.56 - .10 * p))
    return bg.crop((ax, ay, ax + cw, ay + ch)).resize((W, H), Image.Resampling.BILINEAR)


def draw_one(im, golu, t, mouth, mood, gesture, arm, x, foot, width, facing):
    sprite = puppet(golu, t, 0, facing, mouth, mood, (arm, gesture), facing, 0, .14, gaze_up=0)
    height = round(width * 520 / 340)
    sprite = sprite.resize((width, height), Image.Resampling.LANCZOS)
    shadow = Image.new("RGBA", (width, 70))
    ImageDraw.Draw(shadow).ellipse((width * .1, 14, width * .9, 52), fill=(66, 37, 32, 140))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(10)), (round(x - width / 2), round(foot - 50)))
    im.alpha_composite(sprite, (round(x - width / 2), round(foot - height)))


def cast(im, scene, role, t, talk):
    foot, width = 1500, 300
    speaking_golu = role == "golu"
    if scene == "hook_a":  # Bhaiya alone, announcing
        draw_one(im, False, t, talk, "surprise", "pointup", .62, 540, foot, 330, -.2)
        return
    gx = 300
    if scene == "hook_b":
        gx = -150 + 450 * ease(t / .35)
    gmood = "surprise" if scene in ("hook_b", "bihar_ur") else ("think" if scene == "raj_q" else "rest")
    draw_one(im, True, t, talk if speaking_golu else None, gmood,
             "raise" if speaking_golu else "chin", .6 if speaking_golu else .4, gx, foot, width, .6)
    bmood = "surprise" if scene == "hook_b" else "rest"
    bges = "pointup" if (not speaking_golu and scene in ("bihar_ur", "raj_a", "compare")) else "open"
    draw_one(im, False, t, None if speaking_golu else talk, bmood, bges,
             .55 if not speaking_golu else .35, 780, foot, width, -.6)


def caption(im, role, line):
    d = ImageDraw.Draw(im)
    box(d, (88, 1518, 992, 1626), "#322421", 20, "#88684b", 2)
    who = "गोलू" if role == "golu" else "डाकिया भैया"
    box(d, (470, 1500, 610, 1536), "#a52438", 12)
    type_line(d, who, 540, 1528, 24, "#ffffff", 130)
    type_line(d, line, 540, 1600, 45, "#fff7ea", 850)


def active_caption(index, t, start, end):
    lines = CAPTIONS[index]
    bounds = np.cumsum([len(x) for x in lines]) / sum(len(x) for x in lines)
    n = np.searchsorted(bounds, max(0, (t - start) / max(.1, end - start)))
    return lines[min(n, len(lines) - 1)]


# ---------------- audio ----------------
def audio(path):
    p = run("ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-",
            stdout=subprocess.PIPE).stdout
    data = np.frombuffer(p, dtype="<f4")
    active = np.flatnonzero(np.abs(data) > .006)
    assert active.size, path
    return data[max(0, active[0] - 650):min(len(data), active[-1] + 1400)]


def pace(line, speed):
    if speed <= 1.001:
        return line
    p = run("ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-",
            "-af", f"atempo={speed:.6f}", "-f", "f32le", "-", input=line.tobytes(), stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout, dtype="<f4")


# extra seconds a scene keeps after its line so the screen can be read
HOLD = {0: .05, 1: .25, 2: .35, 3: .45, 4: .05, 5: .45, 6: .40, 7: .60}


def prepare(root, out):
    takes = [audio(root / f"voice{i}.wav") for i in range(len(ROWS))]
    lead = .03
    fixed = sum(lead + HOLD[i] for i in range(len(ROWS)))
    speech = sum(len(x) / RATE for x in takes)
    speed = max(1.0, min(1.15, speech / max(1, TARGET - fixed)))
    clips, timings = [], {}
    for i, take in enumerate(takes):
        line = pace(take, speed).copy()
        fade = min(len(line), round(.012 * RATE))
        line[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        count = math.ceil((lead + len(line) / RATE + HOLD[i]) * FPS)
        clip = np.zeros(round(count * RATE / FPS), dtype=np.float32)
        gain = min(.81 / max(.001, np.max(np.abs(line))), .107 / max(.001, np.sqrt(np.mean(line ** 2))))
        o = round(lead * RATE)
        clip[o:o + len(line)] = line * gain
        clips.append(clip)
        timings[i] = (count, lead, lead + len(line) / RATE)
    mix = np.concatenate(clips)
    print("speed", round(speed, 3), "duration", round(len(mix) / RATE, 2), flush=True)
    return timings, mix


def effects(mix, timings):
    bed = np.zeros(len(mix), dtype=np.float32)
    t = np.arange(len(mix), dtype=np.float32) / RATE
    fade = np.minimum(1, np.minimum(t / .5, (len(mix) / RATE - t) / .5))
    bed += (.0028 * np.sin(math.tau * 110 * t) + .0016 * np.sin(math.tau * 164.8 * t)) * fade
    begin = 0
    for i, (count, start, end) in timings.items():
        n = round(count * RATE / FPS)
        a, b = round(begin + start * RATE), round(begin + end * RATE)
        bed[a:b] *= .4
        if i == 0:  # ticks while the number rolls
            for k in range(14):
                at = begin + round((.25 + k * .1) * RATE)
                L = round(.018 * RATE)
                x = np.arange(L, dtype=np.float32) / RATE
                bed[at:at + L] += .05 * np.sin(math.tau * 2200 * x) * np.exp(-x * 260)
        if i == 1:  # stamp thud
            L = round(.28 * RATE)
            x = np.arange(L, dtype=np.float32) / RATE
            bed[begin:begin + L] += .22 * np.sin(math.tau * (95 - 120 * x) * x) * np.exp(-x * 16)
        if i in (2, 4, 6, 7):  # soft whoosh on a new card
            L = round(.3 * RATE)
            x = np.arange(L, dtype=np.float32) / RATE
            rng = np.random.default_rng(i)
            noise = np.convolve(rng.normal(0, 1, L), np.ones(9) / 9, mode="same")
            bed[begin:begin + L] += .035 * noise * np.sin(math.pi * x / .3) ** 2
        begin += n
    return np.clip(mix + bed, -.96, .96)


# ---------------- main ----------------
def draw_scene(im, scene, t, dur, start, end, number_t):
    if scene == "hook_a":
        roll = ease((t - .2) / max(.3, dur * .75))
        whatsapp(im, 40 + round(60 * (1 - (1 - roll) ** 2)), t)
    elif scene == "hook_b":
        whatsapp(im, 100, number_t, stamp_t=t, reply_t=t - .35)
    elif scene == "bihar_ur":
        table_card(im, "bihar", t, True, 0 if t > .5 else None)
    elif scene == "bihar_rest":
        p = (t - start) / max(.1, end - start)
        table_card(im, "bihar", t, False, 1 if p < .36 else (3 if p < .7 else 4))
    elif scene == "raj_q":
        s = ease(t / .35)
        table_card(im, "bihar", t, False, None, slide=-s)
        table_card(im, "raj", t, False, None, slide=1 - s)
    elif scene == "raj_a":
        table_card(im, "raj", t, False, 0)
    elif scene == "compare":
        compare(im, t, dur)
    else:
        comment_card(im, t, dur)


def main():
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    timings, mix = prepare(root, out)
    final = effects(mix, timings)
    with wave.open(str(out / "reel.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        w.writeframes((final * 32767).astype("<i2").tobytes())
    mouth = measure_mouth(mix[::3], FPS, len(mix) / RATE)
    name = out / "Postal_Edge_GDS_MTS_Cutoff_2026_Bihar_Rajasthan.mp4"
    cmd = ("ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "pipe:0", "-i", str(out / "reel.wav"), "-vf", "fps=30", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-b:a", "160k",
           "-movflags", "+faststart", str(name))
    count = 0
    elapsed = 0.
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as video:
        for index, (total, start, end) in timings.items():
            role, scene, _ = ROWS[index]
            dur = total / FPS
            print("scene", index, scene, round(dur, 2), flush=True)
            for i in range(total):
                t = i / FPS
                im = moving_room(scene, t, dur)
                brand(im)
                draw_scene(im, scene, t, dur, start, end, elapsed + t)
                talk = mouth[min(count, len(mouth) - 1)] if start <= t < end else None
                cast(im, scene, role, elapsed + t, talk)
                caption(im, role, active_caption(index, t, start, end))
                if i == total // 2 or (index == 0 and i == 0):
                    im.resize((270, 480), Image.Resampling.LANCZOS).convert("RGB").save(out / f"qc-{index:02d}-{i}.jpg", quality=90)
                video.stdin.write(im.convert("RGB").tobytes())
                count += 1
            elapsed += dur
        video.stdin.close()
        if video.wait():
            raise RuntimeError("encode failed")
    print("done", name, round(count / FPS, 2), "sec", flush=True)


if __name__ == "__main__":
    main()
