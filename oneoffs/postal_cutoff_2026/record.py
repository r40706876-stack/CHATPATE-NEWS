"""Record every line of dialogue.json in the approved Golu / Dakia Bhaiya Gemini voices.
Usage (cwd = postal-wala-core checkout): python record.py <two_voices/render.py> <golu|bhaiya>"""
import importlib.util
import json
from pathlib import Path
import sys

source = Path(sys.argv[1])
role = sys.argv[2]
spec = importlib.util.spec_from_file_location("postal_approved_voice", source)
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)
rows = json.loads((Path(__file__).resolve().parent / "dialogue.json").read_text())
voice.OUT = Path("/tmp/postal-cutoff-voice")
voice.OUT.mkdir(exist_ok=True)
voice.DIALOGUE = [(who, line) for who, _, line in rows]
locked = {"bhaiya": "hi-in-concierge-10", "golu": "hi-in-assistant-10"}
assert voice.VOICES[role][0] == locked[role]
voice_id, style = voice.VOICES[role]
voice.VOICES[role] = (voice_id, style + " Speak briskly and naturally, with firm conversational emphasis. Read only the words supplied, with no fillers or added words. Say the English name Postal Edge clearly.")
voice.voice_parts(role)
for i, (who, _, _) in enumerate(rows):
    if who == role:
        assert (voice.OUT / f"voice{i}.wav").stat().st_size > 10000, i
