"""Postal Edge reel: GDS se MTS 2026 - UP, Bihar, Rajasthan ka asli cutoff (~30 sec).

Usage: python body.py <voice_dir_with_voiceN.wav> <out_dir>
Numbers come from the official India Post result PDFs (UP 05.11.2026, Bihar 22.11.2026, Rajasthan 21.09.2026),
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
    ("रुको! UP में UR का आखिरी चयन...", "96!"),
    ("96?!", "मैं तो 60 सोच रहा था!"),
    ("UP में OBC, SC 94 पर रुके...", "और ST 56 पर।"),
    ("बिहार में टॉपर के पूरे 100!", "UR आखिरी 94।"),
    ("और राजस्थान?",),
    ("टॉप 82, आखिरी 80।",),
    ("हर राज्य का खेल अलग है।", "अपना लेवल Postal Edge के", "फ्री मॉक में जाँचो।"),
    ("आपके राज्य का कटऑफ चाहिए?", "कमेंट में राज्य का नाम लिखो।"),
)

# Official 2026 GDS -> MTS selections (Paper-I, out of 100): (category, highest, last selected)
BIHAR = (("UR", 100, 94), ("OBC", 94, 92), ("EWS", 94, 94), ("SC", 94, 84), ("ST", 92, 82))
UP = (("UR", 96, 96), ("OBC", 96, 94), ("EWS", 96, 94), ("SC", 96, 94), ("ST", 94, 56))
RAJASTHAN = (("UR", 82, 80), ("OBC", 80, 80), ("EWS", 80, 80), ("SC", 80, 80), ("ST", 80, 78))
STATES = {
    "up": ("उत्तर प्रदेश", UP, "स्रोत: UP सर्कल का आधिकारिक रिज़ल्ट · 05.11.2026"),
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
    box(d, (290, 222, 790, 284), "#1f2f4f", 30)
    type_line(d, "GDS से MTS · असली कटऑफ 2026", 540, 265, 32, "#fff4e4", 470)


def heading(im, top, bottom=None):
    d = ImageDraw.Draw(im)
    type_line(d, top, 540, 371, 62, "#fff4e4", 865)
    if bottom:
        type_line(d, bottom, 540, 423, 32, "#ecd2ac", 862)


# ---------------- scenes ----------------
def pop(t, at, length=.22):
    """0 -> 1 with a small overshoot (premium 'pop')."""
    x = max(0, min(1, (t - at) / length))
    return 1 + .18 * math.sin(math.pi * x) * (1 - x) if x < 1 else 1


def whatsapp(im, number, t, stamp_t=None, reply_t=None):
    x0, y0, x1, y1 = 100, 318, 980, 905
    panel(im, (x0, y0, x1, y1), "#efe6d8")
    d = ImageDraw.Draw(im)
    box(d, (x0, y0, x1, y0 + 92), "#075e54", 27)
    d.rectangle((x0, y0 + 60, x1, y0 + 92), fill="#075e54")
    type_line(d, "GDS परीक्षा ग्रुप", 320, y0 + 56, 40, "#ffffff", 400)
    type_line(d, "234 सदस्य · अभी", 320, y0 + 85, 23, "#cfe9e4", 400)
    bx0, by0, bx1, by1 = x0 + 30, y0 + 112, x1 - 50, y1 - (100 if reply_t is not None and reply_t >= 0 else 26)
    box(d, (bx0, by0, bx1, by1), "#ffffff", 24)
    cx = (bx0 + bx1) / 2
    type_line(d, "~ राकेश BPM", bx0 + 115, by0 + 44, 28, "#d35400", 300)
    type_line(d, "UP का MTS रिज़ल्ट देखा??", cx, by0 + 106, 52, INK, 720)
    type_line(d, "UR का आखिरी चयन — 100 में से", cx, by0 + 168, 36, "#555555", 700)
    k = pop(t, .9) if stamp_t is None else 1
    size = round(205 * k)
    type_line(d, str(number), cx - 70, by0 + 360, size, RED, 600)
    # pulsing alert badge
    s = 1 + .08 * math.sin(t * 9)
    badge = Image.new("RGBA", (260, 90))
    bd = ImageDraw.Draw(badge)
    box(bd, (4, 4, 256, 86), "#e53935", 40)
    type_line(bd, "अलर्ट!", 130, 62, 44, "#ffffff", 230)
    badge = badge.rotate(-8, resample=Image.Resampling.BICUBIC, expand=True)
    badge = badge.resize((round(badge.width * s), round(badge.height * s)), Image.Resampling.BICUBIC)
    im.alpha_composite(badge, (bx1 - badge.width + 40, by0 - 44))
    if stamp_t is not None and stamp_t >= 0:
        p = ease(stamp_t / .2)
        scale = 1.9 - .9 * p
        st = Image.new("RGBA", (360, 150))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((8, 8, 352, 142), radius=18, outline=RED, width=11, fill=(255, 250, 240, 190))
        type_line(sd, "चयन यहीं रुका!", 180, 96, 50, RED, 330)
        st = st.rotate(-12, resample=Image.Resampling.BICUBIC, expand=True)
        st = st.resize((round(st.width * scale), round(st.height * scale)), Image.Resampling.BICUBIC)
        a = np.asarray(st).copy()
        a[:, :, 3] = (a[:, :, 3] * min(1, .25 + p)).astype(np.uint8)
        im.alpha_composite(Image.fromarray(a), (round(bx1 - 190 - st.width / 2), round(by0 + 290 - st.height / 2)))
        if stamp_t < .12:
            im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, round(110 * (1 - stamp_t / .12)))))
    if reply_t is not None and reply_t >= 0:
        p = ease(reply_t / .25)
        d = ImageDraw.Draw(im)
        y = round(y1 - 90 + 20 * (1 - p))
        box(d, (x1 - 330, y, x1 - 34, y + 74), "#d9fdd3", 22)
        type_line(d, "96?! 😳".split(" ")[0], x1 - 182, y + 54, 46, INK, 280)
        type_line(d, "~ गोलू", x1 - 400, y + 50, 27, "#2e7d32", 140)


def progress(im, key):
    d = ImageDraw.Draw(im)
    names = (("up", "UP"), ("bihar", "बिहार"), ("raj", "राजस्थान"))
    x = 255
    for k, n in names:
        on = k == key
        w = 170
        box(d, (x, 296, x + w, 340), RED if on else "#f6ebdd", 22, None if on else "#cdb197", 2)
        type_line(d, n, x + w / 2, 329, 28, CREAM if on else "#6b4b3e", w - 20)
        x += w + 15


def table_card(im, key, t, appear, highlight, slide=0., top_row=None):
    name, rows, src = STATES[key]
    dx = round(W * slide)
    x0, y0, x1, y1 = 80 + dx, 360, 1000 + dx, 905
    panel(im, (x0, y0, x1, y1), "#fbecda")
    d = ImageDraw.Draw(im)
    box(d, (x0 + 22, y0 + 18, x1 - 22, y0 + 92), RED, 16)
    type_line(d, f"{name} · GDS से MTS 2026", (x0 + x1) / 2, y0 + 72, 46, CREAM, 840)
    cols = (x0 + 150, x0 + 455, x0 + 750)
    for cx, word in zip(cols, ("वर्ग", "सबसे ऊँचा", "आखिरी चयन")):
        type_line(d, word, cx, y0 + 134, 30, RED, 270)
    for i, (cat, top, last) in enumerate(rows):
        a = ease((t - .06 * i) / .2) if appear else 1
        if a <= .02:
            continue
        y = y0 + 152 + i * 70 + round(20 * (1 - a))
        on = highlight is not None and i in (highlight if isinstance(highlight, tuple) else (highlight,))
        box(d, (x0 + 36, y, x1 - 36, y + 62), "#ffffff" if on else "#f6e3cc", 14, RED if on else None, 5 if on else 2)
        type_line(d, cat, cols[0], y + 45, 38, INK, 220)
        if top_row == i:
            kt = pop(t, .05)
            box(d, (cols[1] - round(95 * kt), y + 5, cols[1] + round(95 * kt), y + 57), "#1f2f4f", 13)
            type_line(d, str(top), cols[1], y + 46, round(42 * kt), "#ffd86b", 200)
        else:
            type_line(d, str(top), cols[1], y + 45, 40, INK, 220)
        k = pop(t, .05) if on else 1
        bw = round(112 * k)
        box(d, (cols[2] - bw, y + 5, cols[2] + bw, y + 57), RED if on else "#ffe9a6", 13)
        type_line(d, str(last), cols[2], y + 46, round(42 * k), CREAM if on else RED, 220)
    type_line(d, src, (x0 + x1) / 2, y1 - 20, 23, "#7a5a48", 860)


def compare(im, t, dur):
    heading(im, "UR का आखिरी चयन", "GDS से MTS 2026 · 100 में से")
    data = (("UP", 96), ("बिहार", 94), ("राजस्थान", 80))
    panel(im, (80, 450, 1000, 905), CREAM)
    d = ImageDraw.Draw(im)
    for i, (name, val) in enumerate(data):
        a = ease((t - .1 * i) / .5)
        cx = 245 + i * 295
        base, top = 760, 760 - round(230 * val / 100 * a)
        box(d, (cx - 80, top, cx + 80, base), RED if i == 0 else "#c98c5a", 14)
        type_line(d, str(round(val * a)), cx, top - 14, 64, RED if i == 0 else INK, 220)
        type_line(d, name, cx, 806, 36, INK, 260)
    p = ease((t - dur * .45) / .3)
    if p > .03:
        y = 832 + round(14 * (1 - p))
        box(d, (200, y - 10, 880, y + 62), "#ecc48e", 36)
        type_line(d, "फ्री मॉक · postaledge.in", 540, y + 42, 42, INK, 640)


def comment_card(im, t, dur):
    heading(im, "आपके राज्य का कटऑफ?", "कमेंट करो · अगली वीडियो उसी पर")
    panel(im, (80, 450, 1000, 905), "#fbecda")
    d = ImageDraw.Draw(im)
    bob = round(8 * math.sin(t * 5))
    box(d, (450, 470 + bob, 630, 570 + bob), RED, 28)
    d.polygon(((485, 566 + bob), (485, 610 + bob), (528, 568 + bob)), fill=RED)
    for k in range(3):
        d.ellipse((493 + k * 50, 506 + bob, 521 + k * 50, 534 + bob), fill=CREAM)
    type_line(d, "कमेंट में अपना राज्य लिखो", 540, 672, 54, RED, 860)
    for i, word in enumerate(CHIPS):
        a = ease((t - .2 - .06 * i) / .2)
        if a < .03:
            continue
        cx = 250 + (i % 4) * 193
        cy = 705 + (i // 4) * 88 + round(14 * (1 - a))
        box(d, (cx - 86, cy, cx + 86, cy + 72), "#ffffff", 36, "#d9b48f", 3)
        type_line(d, word, cx, cy + 50, 32, INK, 152)
    p = ease((t - dur * .5) / .3)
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


ROOM = {"hook_a": "counter", "hook_b": "counter", "up": "study", "bihar": "notebook",
        "raj_q": "study", "raj_a": "study", "compare": "counter", "comment": "outside"}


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
    foot, width = 1505, 400
    speaking_golu = role == "golu"
    if scene == "hook_a":  # Bhaiya alone, announcing
        draw_one(im, False, t, talk, "surprise", "pointup", .66, 540, foot, 430, -.2)
        return
    gx = 285
    if scene == "hook_b":
        gx = -200 + 485 * ease(t / .3)
    gmood = "surprise" if scene in ("hook_b", "up") else ("think" if scene == "raj_q" else "rest")
    draw_one(im, True, t, talk if speaking_golu else None, gmood,
             "raise" if speaking_golu else "chin", .62 if speaking_golu else .4, gx, foot, width, .6)
    bmood = "surprise" if scene == "hook_b" else "rest"
    bges = "pointup" if (not speaking_golu and scene in ("up", "bihar", "raj_a", "compare")) else "open"
    draw_one(im, False, t, None if speaking_golu else talk, bmood, bges,
             .58 if not speaking_golu else .35, 795, foot, width, -.6)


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
HOLD = {0: .05, 1: .2, 2: .45, 3: .4, 4: .05, 5: .45, 6: .35, 7: .7}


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
            for k in range(16):
                at = begin + round((.05 + k * .1) * RATE)
                L = round(.018 * RATE)
                x = np.arange(L, dtype=np.float32) / RATE
                bed[at:at + L] += .05 * np.sin(math.tau * 2200 * x) * np.exp(-x * 260)
        if i == 1:  # stamp thud
            L = round(.28 * RATE)
            x = np.arange(L, dtype=np.float32) / RATE
            bed[begin:begin + L] += .22 * np.sin(math.tau * (95 - 120 * x) * x) * np.exp(-x * 16)
        if i in (2, 3, 4, 6, 7):  # soft whoosh on a new card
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
        roll = ease(t / max(.3, dur * .8))
        whatsapp(im, 81 + round(15 * roll), t)
    elif scene == "hook_b":
        whatsapp(im, 96, number_t, stamp_t=t, reply_t=t - .3)
    elif scene == "up":
        progress(im, "up")
        p = (t - start) / max(.1, end - start)
        table_card(im, "up", t, True, (1, 3) if p < .62 else 4)
    elif scene == "bihar":
        progress(im, "bihar")
        p = (t - start) / max(.1, end - start)
        table_card(im, "bihar", t, True, (0,) if p >= .55 else None, top_row=0 if p < .55 else None)
    elif scene == "raj_q":
        progress(im, "raj")
        s = ease(t / .35)
        table_card(im, "bihar", t, False, None, slide=-s)
        table_card(im, "raj", t, False, None, slide=1 - s)
    elif scene == "raj_a":
        progress(im, "raj")
        table_card(im, "raj", t, False, 0)
    elif scene == "compare":
        compare(im, t, dur)
    else:
        comment_card(im, t, dur)


def camera(im, scene, t):
    """Small punch-in on the big reveals (premium feel)."""
    kick = 0.
    if scene == "hook_a":
        kick = .05 * ease(t / 1.6)
    elif scene == "hook_b":
        kick = .05 + .03 * math.exp(-t * 6) * math.cos(t * 40)
    if kick <= 0:
        return im
    z = 1 + kick
    cw, ch = round(W / z), round(H / z)
    ax, ay = (W - cw) // 2, round((H - ch) * .35)
    return im.crop((ax, ay, ax + cw, ay + ch)).resize((W, H), Image.Resampling.BICUBIC)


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
                im = camera(im, scene, t)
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
