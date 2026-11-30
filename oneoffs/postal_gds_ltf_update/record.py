import importlib.util
import json
from pathlib import Path
import sys

source=Path(sys.argv[1])
role=sys.argv[2]
spec=importlib.util.spec_from_file_location("postal_approved_voice",source)
voice=importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)
root=Path(__file__).resolve().parent
voice.OUT=Path("/tmp/postal-problem-voice")
voice.OUT.mkdir(exist_ok=True)
rows=json.loads((root/"dialogue.json").read_text())
selected={int(i) for i in sys.argv[3:]} or set(range(len(rows)))
voice.DIALOGUE=tuple((who if i in selected else 'reuse', line) for i,(who, _, line, _) in enumerate(rows))
locked={"bhaiya":"hi-in-concierge-10","golu":"hi-in-assistant-10"}
assert voice.VOICES[role][0]==locked[role]
voice_id, style = voice.VOICES[role]
voice.VOICES[role] = (voice_id, style + " Speak naturally and briskly in conversational Indian Hindi. Treat the first line as a genuine quick question with a curious lift. Pause briefly between the three letter groups. Give the boy warm, natural reactions. Read only the words supplied, with no fillers, hesitations or added responses. Say the English name Postal Edge clearly, with an audible final j sound in Edge.")
voice.voice_parts(role)
assert all((voice.OUT/f"voice{i}.wav").stat().st_size>10000 for i,(who,_,_,_) in enumerate(rows) if who==role and i in selected)
