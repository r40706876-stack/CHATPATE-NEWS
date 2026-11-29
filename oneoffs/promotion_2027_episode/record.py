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
voice.OUT=Path("/tmp/postal-ep-voice")
voice.OUT.mkdir(exist_ok=True)
rows=json.loads((root/"dialogue.json").read_text())
selected={0,4,5,7}
voice.DIALOGUE=tuple((who if i in selected else 'reuse',line) for i,(who,_,line) in enumerate(rows))
locked={"bhaiya":"hi-in-concierge-10","golu":"hi-in-assistant-10"}
assert voice.VOICES[role][0]==locked[role]
voice.voice_parts(role)
assert all((voice.OUT/f"voice{i}.wav").stat().st_size>10000 for i,(who,_,_) in enumerate(rows) if who==role and i in selected)
