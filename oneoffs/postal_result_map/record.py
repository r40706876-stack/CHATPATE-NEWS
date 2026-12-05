"""Record lines of dialogue.json in the approved Golu / Dakia Bhaiya Gemini voices.
Lines already recorded with the same text (from the previous run's voice cache) are reused,
so Gemini TTS is only called for new or changed lines.
Usage (cwd = postal-wala-core checkout): python record.py <two_voices/render.py> <golu|bhaiya> [cache_dir]"""
import importlib.util
import json
from pathlib import Path
import shutil
import sys

source = Path(sys.argv[1])
role = sys.argv[2]
cache = Path(sys.argv[3]) if len(sys.argv) > 3 else None
spec = importlib.util.spec_from_file_location("postal_approved_voice", source)
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)
rows = json.loads((Path(__file__).resolve().parent / "dialogue.json").read_text())
voice.OUT = Path("/tmp/postal-result-map-voice")
voice.OUT.mkdir(exist_ok=True)
old = {}
if cache and (cache / "lines.json").exists():
    old = {tuple(r[:1] + r[2:3]): r for r in json.loads((cache / "lines.json").read_text())}
plan = []
for i, (who, _, line) in enumerate(rows):
    hit = None
    if cache and who == role:
        for j, r in enumerate(json.loads((cache / "lines.json").read_text()) if old else []):
            if r[0] == who and r[2] == line and (cache / f"voice{j}.wav").exists():
                hit = j
                break
    if hit is not None:
        shutil.copyfile(cache / f"voice{hit}.wav", voice.OUT / f"voice{i}.wav")
        print("reuse", i, role, "from cache", hit, flush=True)
        plan.append(("reuse", line))
    else:
        plan.append((who, line))
voice.DIALOGUE = plan
locked = {"bhaiya": "hi-in-concierge-10", "golu": "hi-in-assistant-10"}
assert voice.VOICES[role][0] == locked[role]
voice_id, style = voice.VOICES[role]
voice.VOICES[role] = (voice_id, style + " Speak briskly and naturally, with firm conversational emphasis. Read only the words supplied, with no fillers or added words. Say the English name Postal Edge clearly.")
if any(w == role for w, _ in plan):
    voice.voice_parts(role)
for i, (who, _, _) in enumerate(rows):
    if who == role:
        assert (voice.OUT / f"voice{i}.wav").stat().st_size > 10000, i
shutil.copyfile(Path(__file__).resolve().parent / "dialogue.json", voice.OUT / "lines.json")
