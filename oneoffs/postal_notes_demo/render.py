"""Render the Postal Edge notes reel using the existing reel and lip-sync components."""
import json
import math
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "promotion_2027_episode"))
import body as base

W, H, FPS, RATE = base.W, base.H, base.FPS, base.RATE
RED, CREAM, INK = base.RED, base.CREAM, base.INK
ROWS = json.loads((HERE / "dialogue.json").read_text())
ROOMS = ("counter", "question", "demo", "question", "orders", "demo", "next_q", "next_a")


def audio_track(takes, out):
    timings = {}
    clips = []
    for i, row in enumerate(ROWS):
        speech = base.compact_pauses(base.audio(takes / f"voice{i}.wav"))
        speech = base.pace(speech, 1.10 if i == 0 else 1.07).copy()
        speech[-480:] *= np.linspace(1, 0, 480)
        delay = 0.018
        end = delay + len(speech) / RATE
        tail = 0.025 if i == len(ROWS) - 1 else 0.075
        count = math.ceil((end + tail) * FPS)
        clip = np.zeros(count * RATE // FPS, dtype=np.float32)
        gain = min(.80 / np.max(np.abs(speech)), .108 / np.sqrt(np.mean(speech ** 2)))
        offset = round(delay * RATE)
        clip[offset:offset + len(speech)] = speech * gain
        clips.append(clip)
        timings[i] = count, delay, end

    narration = np.concatenate(clips)
    mix = base.room_tone(narration, timings)
    with wave.open(str(out / "dialogue.wav"), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes((mix * 32767).astype("<i2").tobytes())
    return timings, narration


def heading(im, line):
    d = ImageDraw.Draw(im)
    base.type_line(d, line, 540, 383, 69, CREAM, 850)
    d.line((496, 414, 584, 414), fill="#d9ad79", width=3)


def recall(im, t, title):
    heading(im, title)
    active = min(2, int(t / .24))
    for i, word in enumerate(("HO", "SO", "BO")):
        x = 142 + i * 273
        y = 505 + round(15 * (1 - base.ease((t - i * .14) / .32)))
        hot = i == active
        base.panel(im, (x, y, x + 250, y + 275), RED if hot else CREAM)
        d = ImageDraw.Draw(im)
        base.type_line(d, word, x + 125, y + 162, 91, CREAM if hot else RED, 211)


def tag(d, word, x, y, fill):
    base.box(d, (x - 99, y - 47, x + 99, y + 47), fill, 20)
    base.type_line(d, word, x, y + 16, 48, CREAM, 174)


def tree(im, p, title="एक पेड़ से समझो"):
    heading(im, title)
    base.panel(im, (123, 461, 957, 1038))
    d = ImageDraw.Draw(im)
    stem = "#89523d"
    d.line((536, 951, 536, 653), fill=stem, width=37)
    if p >= .36:
        d.line((536, 760, 407, 638, 366, 590), fill=stem, width=24)
        d.line((536, 758, 659, 640, 708, 590), fill=stem, width=24)
    if p >= .64:
        for x, y, size in ((336, 560, 91), (434, 607, 77), (633, 611, 79), (733, 551, 92)):
            d.ellipse((x - size // 2, y - 37, x + size // 2, y + 37), fill="#758562")
    if p >= .13:
        tag(d, "HO", 670, 889, RED)
    if p >= .36:
        tag(d, "SO", 350, 738, "#65544a")
    if p >= .64:
        tag(d, "BO", 741, 520, "#41604b")


def preview(im, photo, title, y=472):
    heading(im, title)
    base.panel(im, (115, y, 965, 1096))
    im.alpha_composite(photo, ((W - photo.width) // 2, y + (1096 - y - photo.height) // 2))


def closing(im, scene, t):
    heading(im, "GDS से MTS")
    y = 500 + round(23 * (1 - base.ease(t / .25)))
    base.panel(im, (128, y, 952, y + 300))
    d = ImageDraw.Draw(im)
    base.type_line(d, "तैयारी कहाँ से शुरू करें?", 540, y + 149, 62, RED, 750)
    if scene == "loop":
        base.type_line(d, "अगले पार्ट में", 540, y + 231, 42, INK, 720)


def characters(im, t, talk, role, start, end, demo=False):
    cast_layer = Image.new("RGBA", (W, H))
    u = t + 3.7
    base.cast(cast_layer, True, u, talk if role == "golu" else None,
              (0., 3.7 + start if role == "golu" else 3.55), 0., 3.7 + end if role == "golu" else 0., 1.7)
    base.cast(cast_layer, False, u, talk if role == "bhaiya" else None,
              (3.7 + start if role == "bhaiya" else 20., 3.55), 3.7 + end if role == "bhaiya" else 0., 0., 1.7)
    cut = cast_layer.crop((0, 770, W, 1508))
    scale = .67 if demo else .79
    cut = cut.resize((round(W * scale), round(738 * scale)), Image.Resampling.BILINEAR)
    im.alpha_composite(cut, ((W - cut.width) // 2, 994 if demo else 916))


def render(takes, out, lesson, notes_path):
    out.mkdir(parents=True, exist_ok=True)
    lesson_frames = out / "lesson"
    lesson_frames.mkdir(exist_ok=True)
    base.run("ffmpeg", "-y", "-v", "error", "-ss", "37.7", "-i", str(lesson), "-t", "4.25",
             "-vf", "crop=620:490:50:218,fps=18", str(lesson_frames / "%03d.jpg"))
    photos = [Image.open(p).convert("RGBA").resize((740, 585), Image.Resampling.LANCZOS)
              for p in sorted(lesson_frames.glob("*.jpg"))]
    assert len(photos) >= 70, "The approved lesson excerpt is missing"
    with Image.open(notes_path) as source:
        notes = source.convert("RGBA").crop((91, 302, 1027, 999)).resize((738, 550), Image.Resampling.LANCZOS)

    timings, narration = audio_track(takes, out)
    mouths = base.measure_mouth(narration[::3], FPS, len(narration) / RATE)
    cmd = ("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
           "-r", str(FPS), "-i", "pipe:0", "-i", str(out / "dialogue.wav"), "-vf", "fps=30",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-threads", "4", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
           str(out / "Postal_Edge_Notes_Free_Demo_Rev2.mp4"))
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
                im = base.moving_room("cutoff" if i == 0 else ROOMS[i], t, duration)
                if scene == "hook":
                    recall(im, t, "याद करके भी भूल जाते हो?")
                elif scene == "question":
                    teaser = photos[min(len(photos) - 1, round(p * len(photos) * .40))]
                    preview(im, teaser, "तीनों में क्या फर्क है?")
                elif scene in ("lesson", "reaction"):
                    tree(im, p if scene == "lesson" else 1)
                elif scene == "notes":
                    preview(im, notes, "शॉर्ट नोट्स से दोहराओ")
                elif scene == "demo":
                    at = min(len(photos) - 1, int((.2 + .8 * p) * len(photos)))
                    preview(im, photos[at], "फ्री डेमो · postaledge.in")
                else:
                    closing(im, scene, t)
                base.brand(im, "Postal Edge")
                characters(im, t, mouths[min(pos, len(mouths) - 1)], role, start, end, i in (1, 4, 5))
                if scene == "lesson":
                    cue = min(2, int(np.searchsorted((.20, .65), p, side="right")))
                else:
                    boundaries = np.cumsum([len(line) for line in captions])
                    cue = min(len(captions) - 1, int(np.searchsorted(boundaries, p * boundaries[-1], side="right")))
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
    render(*map(Path, sys.argv[1:5]))
