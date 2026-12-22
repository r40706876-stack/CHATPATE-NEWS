"""dialogue.json ki lines ko approved Golu / Dakia Bhaiya Gemini awaaz me record karo.
Pichhli run ki cache me wahi line (wahi shabd) mili to dobara Gemini call nahi.
Usage (cwd = postal-wala-core checkout): python record.py <two_voices/render.py> <golu|bhaiya> <out_dir> [cache_dir]"""
import importlib.util
import json
from pathlib import Path
import shutil
import sys

source, role, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
cache = Path(sys.argv[4]) if len(sys.argv) > 4 else None
spec = importlib.util.spec_from_file_location("postal_approved_voice", source)
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)
rows = json.loads((Path(__file__).resolve().parent / "dialogue.json").read_text(encoding="utf-8"))
voice.OUT = out
out.mkdir(parents=True, exist_ok=True)
old = json.loads((cache / "lines.json").read_text(encoding="utf-8")) if cache and (cache / "lines.json").exists() else []
plan = []
for i, (who, _, line, _, _, *_x) in enumerate(rows):
    hit = None
    if who == role:
        for j, r in enumerate(old):
            if r[0] == who and r[2] == line and (cache / f"voice{j}.wav").exists():
                hit = j
                break
    if hit is not None:
        shutil.copyfile(cache / f"voice{hit}.wav", out / f"voice{i}.wav")
        print("reuse", i, role, "cache", hit, flush=True)
        plan.append(("reuse", line))
    else:
        plan.append((who, line))
voice.DIALOGUE = plan
locked = {"bhaiya": "hi-in-concierge-10", "golu": "hi-in-assistant-10"}
assert voice.VOICES[role][0] == locked[role], "locked voice badli hui hai - ruko"
voice_id, style = voice.VOICES[role]
voice.VOICES[role] = (voice_id, style + " Speak briskly and naturally, with firm conversational emphasis. Read only the words supplied, with no fillers or added words. Say the English name Postal Edge clearly.")
if any(w == role for w, _ in plan):
    voice.voice_parts(role)
for i, r in enumerate(rows):
    if r[0] == role:
        assert (out / f"voice{i}.wav").stat().st_size > 10000, i
shutil.copyfile(Path(__file__).resolve().parent / "dialogue.json", out / "lines.json")
