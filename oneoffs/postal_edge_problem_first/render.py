"""Problem-first reel with a real excerpt from Postal Edge's Clause 3 lesson."""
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
ROOMS = ("next_q", "question", "demo", "question", "demo", "next_a")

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


def title(im, line, y=380):
    base.type_line(ImageDraw.Draw(im), line, 540, y, 70, CREAM, 852)


def status(im, label, value, x, y, width, color):
    base.panel(im, (x, y, x + width, y + 191), CREAM)
    d = ImageDraw.Draw(im)
    base.type_line(d, label, x + width / 2, y + 73, 40, INK, width - 48)
    base.type_line(d, value, x + width / 2, y + 142, 54, color, width - 48)


def letter(d, x, y, w=394):
    h = round(w * .51)
    base.box(d, (x, y, x + w, y + h), "#ffefda", 22, "#a46645", 4)
    d.line((x + 16, y + 18, x + w / 2, y + h * .72, x + w - 16, y + 18),
           fill="#af7d5e", width=6, joint="curve")
    d.rounded_rectangle((x + w - 70, y + 26, x + w - 35, y + 64), 6, fill=RED)


def draw_scene(im, scene, t, p, photos):
    if scene == "hook":
        title(im, "चिट्ठी आज पहुँचेगी?")
        x = 343 + round(100 * (1 - base.ease(t / .58)))
        y = 660 + round(24 * math.sin(t * 2.3) * (1 - .6 * p))
        base.panel(im, (128, 467, 952, 963), "#f9e5cb")
        d = ImageDraw.Draw(im)
        base.type_line(d, "रविवार • डाकघर खुला", 540, 588, 55, RED, 750)
        letter(d, x, y)
    elif scene in ("reply", "result"):
        title(im, "काउंटर और डिलीवरी")
        status(im, "काउंटर", "खुला", 126, 523, 394, "#385b45")
        status(im, "डिलीवरी", "बंद" if scene == "result" else "क्या होगी?", 560, 523, 394, RED)
        if scene == "result":
            d = ImageDraw.Draw(im)
            base.box(d, (174, 802, 906, 914), "#f3dfc8", 20)
            base.type_line(d, "पुराना PO Guide • क्लॉज़ 3", 540, 871, 42, RED, 686)
    elif scene == "proof":
        title(im, "रविवार का नियम")
        base.panel(im, (104, 454, 976, 1037), "#212e36")
        closed = p >= .62
        moment = min(1, (p - .62) / .38) if closed else p / .62
        shot = photos[int(closed)]
        photo = shot[min(len(shot) - 1, round(moment * (len(shot) - 1)))]
        im.alpha_composite(photo, ((W - photo.width) // 2, 474))
        base.type_line(ImageDraw.Draw(im), "डिलीवरी बंद" if closed else "सीमित समय के लिए खुला",
                       540, 914, 46, "#fff1d9", 744)
        d = ImageDraw.Draw(im)
        base.box(d, (127, 942, 953, 1020), "#f2dec3", 14)
        base.type_line(d, "पुराना PO Guide • क्लॉज़ 3", 540, 995, 41, RED, 774)
    elif scene == "brand":
        title(im, "Postal Edge क्या है?")
        labels = ("चित्रों से समझो", "नोट्स से दोहराओ", "पुराने सवाल लगाओ")
        for i, label in enumerate(labels):
            if p < (0, .43, .68)[i]:
                break
            y = 488 + i * 134
            base.panel(im, (179, y, 901, y + 116), CREAM)
            base.type_line(ImageDraw.Draw(im), label, 540, y + 77, 49, RED, 655)
    else:
        title(im, "पूरी क्लास देखो")
        base.panel(im, (144, 510, 936, 845), CREAM)
        d = ImageDraw.Draw(im)
        base.type_line(d, "रात्रि डाकघर", 540, 612, 58, RED, 720)
        base.type_line(d, "फ्री डेमो", 540, 700, 43, INK, 720)
        base.type_line(d, "postaledge.in", 540, 785, 53, RED, 720)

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


def render(takes, out, lesson, cues_path):
    out.mkdir(parents=True, exist_ok=True)
    cues = json.loads(cues_path.read_text())
    shots = (
        (cues["s3"]["t"] + 3.45, 1.68),
        (cues["s4"]["t"] + 4.50, 1.75),
    )
    photos = []
    for i, (start, seconds) in enumerate(shots):
        folder = out / f"lesson-{i}"
        folder.mkdir(exist_ok=True)
        base.run("ffmpeg", "-y", "-v", "error", "-ss", str(start), "-i", str(lesson),
                 "-t", str(seconds), "-vf", "fps=18,crop=iw:floor(ih*0.84/2)*2:0:0,scale=828:-2",
                 str(folder / "%03d.jpg"))
        shot = [Image.open(path).convert("RGBA") for path in sorted(folder.glob("*.jpg"))]
        assert len(shot) >= 20, "Missing source footage from the Night Post Office demo"
        photos.append(shot)
    print("DEMO_ORIGINAL_EXCERPTS", shots, flush=True)
    timings, narration = audio_track(takes, out)
    mouths = base.measure_mouth(narration[::3], FPS, len(narration) / RATE)
    cmd = ("ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
           "-r", str(FPS), "-i", "pipe:0", "-i", str(out / "dialogue.wav"), "-vf", "fps=30",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
           "-threads", "4", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
           str(out / "Postal_Edge_Problem_First.mp4"))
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
                im = base.moving_room(ROOMS[i], t, duration)
                draw_scene(im, scene, t, p, photos)
                if scene in ("brand", "close"):
                    base.brand(im, "Postal Edge")
                characters(im, t, mouths[min(pos, len(mouths) - 1)], role, start, end, scene == "proof")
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
