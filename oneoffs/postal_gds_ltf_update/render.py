"""Render the verified GDS Limited Transfer Facility update."""
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "promotion_2027_episode"))
import body as base
from render import puppet

W, H, FPS, RATE = base.W, base.H, base.FPS, base.RATE
RED, CREAM, INK = base.RED, base.CREAM, base.INK
ROWS = json.loads((HERE / "dialogue.json").read_text())


def audio_track(takes, out):
    clips = []
    timings = {}
    takes_audio = [base.compact_pauses(base.audio(takes / f"voice{i}.wav")) for i in range(len(ROWS))]
    scale = min(1.10, max(1.0, sum(len(take) / RATE for take in takes_audio) / 29.0))
    for i, raw in enumerate(takes_audio):
        speech = base.pace(raw, scale).copy()
        speech[-480:] *= np.linspace(1, 0, 480)
        lead = .028
        end = lead + len(speech) / RATE
        count = math.ceil((end + (.025 if i == len(ROWS) - 1 else .045)) * FPS)
        clip = np.zeros(count * RATE // FPS, np.float32)
        gain = min(.80 / np.max(np.abs(speech)), .103 / np.sqrt(np.mean(speech ** 2)))
        offset = round(lead * RATE)
        clip[offset:offset + len(speech)] = speech * gain
        clips.append(clip)
        timings[i] = count, lead, end

    narration = np.concatenate(clips)
    t = np.arange(len(narration)) / RATE
    phase = np.mod(t, .53)
    tones = np.array([174.61, 220., 261.63, 220., 146.83, 196., 220., 196.])
    freq = tones[(t / .53).astype(int) % len(tones)]
    volume = np.minimum(1, phase / .048) * np.exp(-phase * 7)
    fade = np.clip(np.minimum(t / .07, (len(t) / RATE - t) / .12), 0, 1)
    mix = narration + .009 * np.sin(math.tau * freq * phase) * volume * fade
    samples = np.arange(round(.20 * RATE)) / RATE
    tap = .026 * np.sin(math.tau * 294 * samples) * np.sin(math.pi * samples / .20) ** 2
    index = 0
    for i, clip in enumerate(clips):
        if i in (0, 1, 2, 4, 5):
            mix[index:index + len(tap)] += tap
        index += len(clip)
    with wave.open(str(out / "dialogue.wav"), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes((np.clip(mix, -.95, .95) * 32767).astype("<i2").tobytes())
    return timings, narration


def ribbon(im, words, y, width=786, fill="#fff0de", ink=RED, size=46):
    d = ImageDraw.Draw(im)
    base.box(d, (540 - width // 2, y, 540 + width // 2, y + 82), fill, 21)
    base.type_line(d, words, 540, y + 55, size, ink, width - 44)


def status(im, label, value, x, y, width, color, active=False):
    base.panel(im, (x, y, x + width, y + 191), color if active else CREAM)
    d = ImageDraw.Draw(im)
    base.type_line(d, label, x + width / 2, y + 69, 40, CREAM if active else INK, width - 48)
    base.type_line(d, value, x + width / 2, y + 151, 64 if active else 56,
                   CREAM if active else color, width - 48)


def letter(d, x, y, w=394):
    h = round(w * .51)
    base.box(d, (x, y, x + w, y + h), "#ffefda", 22, "#a46645", 4)
    d.line((x + 16, y + 18, x + w / 2, y + h * .72, x + w - 16, y + 18),
           fill="#af7d5e", width=6, joint="curve")
    d.rounded_rectangle((x + w - 70, y + 26, x + w - 35, y + 64), 6, fill=RED)




def headline(im, words):
    base.type_line(ImageDraw.Draw(im), words, 540, 380, 72, CREAM, 856)


def rule_pair(im, left, right, t, active=None, y=570):
    y += round(32 * (1 - base.ease(t / .35)))
    status(im, "अपने सर्किल में", left, 112, y, 408, "#395c4e", active in ("left", "both"))
    status(im, "दूसरे सर्किल में", right, 558, y, 410, RED, active in ("right", "both"))


def route(im, t, left, right, y, compact=False):
    base.panel(im, (122, y, 958, y + (192 if compact else 265)))
    d = ImageDraw.Draw(im)
    x1, x2, road_y = 309, 771, y + (81 if compact else 105)
    d.line((x1, road_y, x2, road_y), fill="#d9bd9d", width=8)
    pct = base.ease(t / .76)
    d.line((x1, road_y, x1 + (x2 - x1) * pct, road_y), fill=RED, width=9)
    for x, color in ((x1, "#536a55"), (x2, RED)):
        d.polygon(((x - 24, road_y - 12), (x + 24, road_y - 12), (x, road_y + 27)), fill=color)
        d.ellipse((x - 29, road_y - 54, x + 29, road_y + 3), fill=color)
        d.ellipse((x - 9, road_y - 36, x + 9, road_y - 18), fill=CREAM)
    base.type_line(d, left, x1, y + (151 if compact else 201), 42, INK, 308)
    base.type_line(d, right, x2, y + (151 if compact else 201), 42, INK, 312)


def draw(im, scene, t, p, order):
    if scene == "hook":
        headline(im, "दूसरे सर्किल में ट्रांसफर?")
        pop = 1 + .075 * math.sin(math.pi * min(1, t / .35))
        base.panel(im, (182, 460, 898, 729), RED)
        base.type_line(ImageDraw.Draw(im), "अब 5 साल?", 540, 637, round(117 * pop), CREAM, 658)
        route(im, max(0, t - .16), "अभी की पोस्टिंग", "जाना है यहाँ", 747, compact=True)
    elif scene == "before":
        headline(im, "1 जुलाई 2026 से पहले")
        rule_pair(im, "2 साल", "2 साल", t, "both" if p > .70 else None)
        ribbon(im, "31 दिसंबर 2028 तक", 806, width=660, size=45,
               fill=RED if .49 < p < .73 else "#fff0de", ink=CREAM if .49 < p < .73 else RED)
        if order is not None and t < 1.68:
            im.alpha_composite(order, ((W - order.width) // 2, 939))
        else:
            ribbon(im, "लगातार सेवा की न्यूनतम शर्त", 911, width=802, size=41)
    elif scene == "after":
        headline(im, "1 जुलाई 2026 से")
        ribbon(im, "इस तारीख या उसके बाद जुड़े GDS", 424, width=825, size=38)
        rule_pair(im, "2 साल", "5 साल", t, "right" if p > .78 else "left" if p > .48 else None)
        ribbon(im, "फॉर्म की आखिरी तारीख तक नौकरी गिनें", 850, width=858, size=40)
    elif scene == "pwbd":
        headline(im, "1 जनवरी 2029 से")
        rule_pair(im, "2 साल", "5 साल", t)
        ribbon(im, "PwBD · दोनों में 1 साल जारी", 851, width=842, size=43,
               fill=RED if p > .63 else "#fff0de", ink=CREAM if p > .63 else RED)
    elif scene == "wait":
        headline(im, "पहले ट्रांसफर हो चुका है?")
        if p < .39:
            route(im, t, "पिछला ट्रांसफर", "अगला ट्रांसफर", 496)
            ribbon(im, "पिछले ट्रांसफर की तारीख से गिनो", 815, width=842, size=42)
        else:
            when = max(0., t - .39 * 6)
            rule_pair(im, "1 साल", "5 साल", when, "right" if p > .76 else "left", y=520)
            ribbon(im, "पिछले ट्रांसफर के बाद लगातार सेवा", 770, width=838, size=40)
        ribbon(im, "अगले ऑनलाइन साइकल से लागू", 946, width=820, size=43)
        ribbon(im, "PwBD · दोनों में 1 साल का इंतज़ार", 1081, width=848, size=41)
    else:
        headline(im, "GDS ट्रांसफर · सेव कार्ड")
        base.panel(im, (116, 474, 964, 1274))
        d = ImageDraw.Draw(im)
        rows = (("सेवा की नई शर्त", "अपना 2 · दूसरा 5 साल"),
                ("अगले ट्रांसफर का अंतर", "अपना 1 · दूसरा 5 साल"),
                ("PwBD · बेंचमार्क दिव्यांगता", "सेवा और इंतज़ार · दोनों 1 साल"),
                ("पूरी नौकरी में कुल मौके", "पुरुष 2 बार · महिला 3 बार"))
        for i, (label, value) in enumerate(rows):
            y = 538 + 182 * i
            base.type_line(d, label, 540, y, 39, INK, 720)
            base.type_line(d, value, 540, y + 76, 51, RED, 720)
            if i < 3:
                d.line((175, y + 106, 905, y + 106), fill="#d7baa0", width=3)
        ribbon(im, "सेव करो · GDS साथी को भेजो", 1300, width=862, fill=RED, ink=CREAM, size=45)


def characters(im, scene, t, talk, role, start, end):
    speak = start <= t < end
    small = scene in ("before", "after", "pwbd", "wait")
    glance = .92 if scene in ("recall", "van", "bag") or (scene == "hook" and t > 1.1) else .31
    items = ((True, "golu", 306, 278 if small else 349), (False, "bhaiya", 759, 297 if small else 379))
    for golu, person, x, width in items:
        active = speak and person == role
        moment = base.ease(t / .28)
        if golu:
            mood = "surprise" if scene in ("recall", "van") else "think"
            gesture = "raise" if scene in ("hook", "van") else "chin"
            aim = glance
        else:
            mood = "rest"
            gesture = "pointup" if scene in ("quiz", "bag") else "open"
            aim = -.39
        cast = puppet(golu, t, 0, aim, talk if active else None, mood,
                      (.38 + .29 * moment, gesture), aim, .06 if active else 0, .13, gaze_up=.74 if scene in ("van", "bag", "recall") or (scene == "hook" and t > 1.1) else 0)
        height = round(width * 520 / 340)
        cast = cast.resize((width, height), Image.Resampling.BILINEAR)
        y = (1464 if small else 1490) - height - round(11 * moment)
        im.alpha_composite(cast, (x - width // 2, y))



def render(takes, out, pdf_image):
    out.mkdir(parents=True, exist_ok=True)
    order = None
    if pdf_image.is_file():
        with Image.open(pdf_image) as source:
            order = ImageOps.contain(source.convert("RGBA"), (696, 143), Image.Resampling.LANCZOS)
    timings, narration = audio_track(takes, out)
    mouths = base.measure_mouth(narration[::3], FPS, len(narration) / RATE)
    cmd = ("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
           "-r", str(FPS), "-i", "pipe:0", "-i", str(out / "dialogue.wav"), "-vf", "fps=30",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-threads", "4", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
           str(out / "Postal_Edge_GDS_Transfer_Polished.mp4"))
    offsets = {}
    pos = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as video:
        for i, (count, start, end) in timings.items():
            role, scene, _, captions = ROWS[i]
            offsets[scene] = round(pos / FPS, 3)
            duration = count / FPS
            print("Scene", scene, round(duration, 3), flush=True)
            for frame in range(count):
                t = frame / FPS
                p = np.clip((t - start) / (end - start), 0, 1)
                room = "cutoff" if scene in ("hook", "ask") else "demo"
                im = base.moving_room(room, t, duration)
                base.brand(im, "Postal Edge")
                draw(im, scene, t, p, order)
                if scene not in ("wait", "close"):
                    characters(im, scene, t, mouths[min(pos, len(mouths) - 1)], role, start, end)
                boundaries = np.cumsum([len(line) for line in captions])
                cue = min(len(captions) - 1, int(np.searchsorted(boundaries, p * boundaries[-1], side="right")))
                if start <= t <= end + .25:
                    base.caption(im, captions[cue])
                if frame == count * 2 // 3:
                    im.resize((180, 320), Image.Resampling.LANCZOS).convert("RGB").save(out / f"qc-{i:02d}.jpg", quality=90)
                video.stdin.write(im.convert("RGB").tobytes())
                pos += 1
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Reel encoding failed")
    (out / "chapters.json").write_text(json.dumps(offsets, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    render(*map(Path, sys.argv[1:4]))
