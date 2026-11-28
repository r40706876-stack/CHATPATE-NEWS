"""Use the approved Postal Edge voices and the project's existing TTS engine."""
import json
import os
from pathlib import Path
import sys
import wave

import numpy as np

root = Path.cwd() / "core"
project = Path(__file__).resolve().parent
output = Path("/tmp/postal-human-touch/audio")
sys.path[:0] = [str(root), str(root / "deep")]
os.chdir(root)
import deep_demo as deep

voices = json.loads((root / "brand_config.json").read_text())["character_voices"]
rows = json.loads((project / "lines.json").read_text())
keys = [value for number in range(1, 5) if (value := os.getenv(f"K{number}", "").strip())]
if not keys:
    raise RuntimeError("No configured Gemini key slots")

if voices['bhaiya']['voice'] != 'hi-in-concierge-10' or voices['golu']['voice'] != 'hi-in-assistant-10':
    raise RuntimeError('Configured character voice changed')
directions = {
    "golu": "Speak naturally to the postman as an earnest student. A quick, relatable observation with a small emphasis on आधा समय. No whining or squealing.",
    "reassuring": "Respond naturally to Golu as a confident, friendly mentor. Crisp pacing. Pronounce पोस्टल एज clearly.",
    "explaining": "Use an easy conversational rhythm. Give small separate stresses to the three benefits without sounding like an advertisement. Clear everyday Hindi.",
    "inviting": "A helpful suggestion with a direct friendly tone. Pause lightly after देखो. Do not over-emphasize the brand.",
    "tease": "Build anticipation with a natural question. Clearly enunciate every letter of जी डी एस and एम टी एस, then end with warm confidence.",
}
report = []
for index, role, caption, spoken, style in rows:
    voice = voices[role]
    direction = voice["direction"] + " " + directions[style] + " Say only the supplied dialogue."
    deep.M.GEMINI_TTS_VOICE, deep.M.GEMINI_TTS_STYLE = voice["voice"], direction
    offset = index % len(keys)
    for key in keys[offset:] + keys[:offset]:
        deep.M.GEMINI_API_KEY = key
        try:
            audio = deep.M._gemini_tts_once([spoken], voice=voice["voice"])
            clip, = deep.cut_lines(audio, [(str(index), spoken)])
            if not .55 < len(clip) / deep.M.SR < 14:
                raise ValueError("Unexpected speech duration")
            break
        except Exception as error:
            print(f"Retry line {index}: {type(error).__name__}", flush=True)
    else:
        raise RuntimeError(f"No approved take for dialogue {index}")
    path = output / f"line{index}.wav"
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, deep.M.SR, 0, "NONE", "not compressed"))
        stream.writeframes((np.clip(clip, -1, 1)*32767).astype("<i2").tobytes())
    report.append({"line": index, "voice": voice["voice"], "seconds": len(clip)/deep.M.SR})
    print(report[-1], flush=True)
(output / "voice_timings.json").write_text(json.dumps(report, indent=2))
