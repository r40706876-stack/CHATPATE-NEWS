"""Use the approved Postal Edge cast and real Clause 3 demo in a continuous story."""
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


def effects(narration, timings):
    result = narration.copy()
    samples = np.arange(len(result)) / RATE
    beat = .47
    phase = np.mod(samples, beat)
    notes = np.array([164.81, 220., 246.94, 220., 146.83, 196., 220., 196.])
    freq = notes[(samples / beat).astype(int) % len(notes)]
    pulse = np.minimum(1., phase / .038) * np.exp(-phase * 6.)
    bed = (.012 * np.sin(math.tau * freq * phase) + .004 * np.sin(math.tau * freq * 2 * phase)) * pulse
    bed += .0026 * np.sin(math.tau * 82.41 * samples)
    fade = np.clip(np.minimum(samples / .12, (len(result) / RATE - samples) / .12), 0, 1)
    starts = np.cumsum([0] + [count * RATE // FPS for count, _, _ in timings.values()])

    speech_levels = np.abs(narration).reshape(-1, RATE // FPS).max(axis=1)
    duck = np.repeat(np.where(speech_levels > .033, .55, .91), RATE // FPS)
    lo = starts[1] + round(timings[1][2] * .76 * RATE)
    hi = min(lo + round(.48 * RATE), len(result))
    bed[lo:hi] *= .32
    result += bed * fade * duck

    def cue(start, duration, amplitude, frequencies, falloff):
        x = np.arange(round(duration * RATE)) / RATE
        envelope = np.minimum(1, x / .012) * np.exp(-x * falloff)
        sound = amplitude * envelope * sum(np.sin(math.tau * f * x) for f in frequencies) / len(frequencies)
        at = max(0, round(start))
        length = min(len(sound), len(result) - at)
        if length > 0:
            result[at:at + length] += sound[:length]

    cue(.04 * RATE, .32, .048, (840, 1260), 12)
    cue(lo, .19, .036, (335, 467), 17)
    cue(starts[3] + .3 * RATE, .30, .030, (667, 1001), 11)
    cue(starts[4] - .20 * RATE, 1.10, .043, (56, 79, 108), 2.8)
    cue(starts[4] + .76 * RATE, .32, .025, (260, 423), 8)
    return np.clip(result, -.95, .95)


def audio_track(takes, out):
    timings = {}
    clips = []
    for i, row in enumerate(ROWS):
        speech = base.audio(takes / f"voice{i}.wav").copy()
        speech[-480:] *= np.linspace(1, 0, 480)
        floor = (4.42, 5.58, 9.08, 4.33, 5.85)[i]
        duration = len(speech) / RATE
        delay = max(.95, floor - duration - .14) if i == len(ROWS) - 1 else .085
        end = delay + duration
        count = math.ceil(max(floor, end + .12) * FPS)
        clip = np.zeros(count * RATE // FPS, dtype=np.float32)
        gain = min(.80 / np.max(np.abs(speech)), .108 / np.sqrt(np.mean(speech ** 2)))
        offset = round(delay * RATE)
        clip[offset:offset + len(speech)] = speech * gain
        clips.append(clip)
        timings[i] = count, delay, end

    narration = np.concatenate(clips)
    mix = effects(narration, timings)
    with wave.open(str(out / "dialogue.wav"), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes((mix * 32767).astype("<i2").tobytes())
    return timings, narration


@lru_cache(maxsize=2)
def artwork(name):
    with Image.open(HERE / (name + ".webp")) as im:
        plate = ImageOps.fit(im.convert("RGB"), (W, H), method=Image.Resampling.LANCZOS)
    return ImageEnhance.Brightness(plate).enhance(.84).convert("RGBA")


@lru_cache(maxsize=1)
def van_sprite():
    with Image.open(HERE / "van-sprite.webp") as im:
        sprite = im.convert("RGBA")
        return sprite.resize((544, round(sprite.height * 544 / sprite.width)), Image.Resampling.LANCZOS)


def van_arrival(t):
    bg = artwork("window").copy()
    sprite = van_sprite()
    p = min(1, t / 1.13)
    p = 1 - (1 - p) ** 2
    x = round(-455 + 717 * p)
    y = 984 - sprite.height
    win_left, win_top, win_right, win_bottom = (205, 362, 882, 1045)
    window = Image.new("RGBA", (win_right - win_left, win_bottom - win_top))
    d = ImageDraw.Draw(window)
    d.ellipse((x - win_left + 16, 968 - win_top, x - win_left + 527, 991 - win_top),
              fill=(43, 26, 22, 86))
    window.alpha_composite(sprite, (x - win_left, y - win_top))
    bg.alpha_composite(window, (win_left, win_top))
    return bg


def scene_background(scene, t, duration):
    if scene not in ("hook", "recall", "van", "bag"):
        return base.moving_room("demo" if scene == "proof" else "question", t, duration)
    still = van_arrival(t) if scene == "van" else artwork("counter")
    progress = base.ease(t / min(duration, 1.6))
    margin = round(7 + 23 * progress)
    shift = round(12 * progress)
    x = max(0, margin + shift if scene != "van" else margin - shift)
    return still.crop((x, margin, x + W - 2 * margin, H - margin)).resize((W, H), Image.Resampling.BILINEAR)


def ribbon(im, words, y, width=786, fill="#fff0de", ink=RED, size=46):
    d = ImageDraw.Draw(im)
    base.box(d, (540 - width // 2, y, 540 + width // 2, y + 82), fill, 21)
    base.type_line(d, words, 540, y + 55, size, ink, width - 44)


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
    if scene in ("hook", "recall"):
        ribbon(im, "रविवार · रात्रि डाकघर", 173, width=695, size=44)
        if (scene == "hook" and t >= 1.1) or scene == "recall":
            glow = Image.new("RGBA", (W, H))
            d = ImageDraw.Draw(glow)
            alpha = round(220 * base.ease((t - 1.1) / .45)) if scene == "hook" else 215
            d.ellipse((680, 320, 992, 777), outline=(255, 208, 127, alpha), width=8)
            im.alpha_composite(glow)
        if scene == "recall" and t >= 1.60:
            ribbon(im, "सेव करो · साथी को भेजो", 1345, width=692, fill=RED, ink=CREAM, size=36)
    elif scene == "quiz":
        if p < .38:
            ribbon(im, "रविवार · रात्रि डाकघर", 173, width=695, size=44)
            glow = Image.new("RGBA", (W, H))
            ImageDraw.Draw(glow).ellipse((680, 320, 992, 777), outline="#ffd592", width=8)
            im.alpha_composite(glow)
            return
        ribbon(im, "अभ्यास का सवाल", 239, width=645)
        base.panel(im, (118, 418, 962, 930))
        d = ImageDraw.Draw(im)
        lit = p >= .76
        if lit:
            base.box(d, (375, 510, 705, 596), "#f0c077", 16)
        base.type_line(d, "रविवार को", 540, 570, 57, RED if lit else INK, 680)
        base.type_line(d, "रात्रि डाकघर से डिलीवरी होगी?", 540, 680, 51, INK, 762)
        for x, option in ((166, "हाँ"), (560, "नहीं")):
            base.box(d, (x, 756, x + 354, 868), "#ead4bd" if x == 166 else "#f6e7d7", 22)
            base.type_line(d, option, x + 177, 831, 54, RED, 300)
        y = 934 - round(113 * base.ease((p - .38) / .26))
        d.polygon(((387, y), (394, y + 68), (410, y + 53), (426, y + 77),
                   (445, y + 67), (429, y + 45), (452, y + 45)),
                  fill="#fff4db", outline="#542719", width=5)
    elif scene == "proof":
        ribbon(im, "असली क्लास · रात्रि डाकघर", 233, width=806, size=44)
        base.panel(im, (65, 378, 1015, 1330), "#20313b")
        closed = p >= .70
        moment = min(1, (p - .70) / .30) if closed else p / .70
        shot = photos[int(closed)]
        photo = shot[min(len(shot) - 1, round(moment * (len(shot) - 1)))]
        im.alpha_composite(photo, ((W - photo.width) // 2, 438))
        ribbon(im, "डिलीवरी बंद" if closed else "काउंटर खुला · सुबह 10 से शाम 5",
               1010, width=818, size=49)
        base.type_line(ImageDraw.Draw(im), "पुराना PO Guide · क्लॉज़ 3", 540, 1227, 38, CREAM, 810)
    else:
        ribbon(im, "अगली शाम", 176, width=440, size=39)
        if p > .55:
            ribbon(im, "हाँ या नहीं? कमेंट करो", 275, width=786, fill=RED, ink=CREAM, size=45)
            base.type_line(ImageDraw.Draw(im), "Postal Edge · postaledge.in", 540, 414, 34, CREAM, 790)


def characters(im, scene, t, talk, role, start, end):
    speak = start <= t < end
    small = scene in ("proof", "quiz")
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
                 "-t", str(seconds), "-vf", "fps=18,crop=iw:floor(ih*0.84/2)*2:0:0,scale=930:-2",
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
           str(out / "Postal_Edge_Night_Counter_30s.mp4"))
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
                focus = "bag" if scene == "quiz" and p < .38 else scene
                im = scene_background(focus, t, duration)
                draw_scene(im, scene, t, p, photos)
                if scene != "proof":
                    characters(im, focus, t, mouths[min(pos, len(mouths) - 1)], role, start, end)
                if scene == "hook":
                    x = 364 + round(38 * base.ease(t / .70))
                    letter(ImageDraw.Draw(im), x, 1262 - round(18 * base.ease(t / .70)), 198)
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
    render(*map(Path, sys.argv[1:5]))
