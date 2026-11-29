"""Five-second Postal Edge EP 01 motion preview."""
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from postal_edge_lip_shapes import measure_mouth
from postal_edge_puppet import puppet

W, H, FPS, SR = 1080, 1920, 30, 48000
OUT = Path.cwd() / "promotion-hook-out"
FONT = Path("/usr/share/fonts/truetype/noto")
DIALOGUE = (
    ("bhaiya", "सिर्फ़ एक दिन की कमी… और प्रमोशन एक साल लेट?"),
    ("golu", "वो कैसे भैया?"),
)
RED, RED_DARK, INK, PAPER, GOLD = "#a52438", "#681a2b", "#301e23", "#fff6e9", "#f3c15c"

def unit(x):
    return max(0., min(1., x))

def ease(x):
    return 1-(1-unit(x))**3

def pulse(t, start, width):
    return math.sin(math.pi*unit((t-start)/width)) if start < t < start+width else 0.

def font(size, hindi=False, bold=True):
    from functools import lru_cache
    return cached_font(size, hindi, bold)

from functools import lru_cache

@lru_cache(maxsize=64)
def cached_font(size, hindi, bold):
    family = "NotoSansDevanagari" if hindi else "NotoSans"
    return ImageFont.truetype(str(FONT/f"{family}-{'Bold' if bold else 'Regular'}.ttf"),size)

def label(draw, text, xy, size, color=INK, hindi=False, bold=True):
    draw.text(xy,text,font=font(size,hindi,bold),fill=color,anchor="ms")

def load_voices(script):
    spec=importlib.util.spec_from_file_location("postal_approved_voice",script)
    voice=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(voice)
    voice.OUT=OUT
    voice.DIALOGUE=DIALOGUE
    brand=json.loads(Path(__file__).with_name("voices.json").read_text())
    for role, _ in DIALOGUE:
        cfg=brand["character_voices"][role]
        expected=(cfg["voice"],cfg["direction"])
        assert voice.VOICES[role]==expected, f"Locked voice definition mismatch: {role}"
    for role, _ in DIALOGUE:
        voice.voice_parts(role)

def speech(index):
    path=OUT/f"voice{index}.wav"
    cmd=["ffmpeg","-v","error","-i",str(path),"-ac","1","-ar",str(SR),"-f","f32le","-"]
    audio=np.frombuffer(subprocess.check_output(cmd),dtype="<f4")
    indices=np.flatnonzero(np.abs(audio)>.009)
    if not indices.size:
        raise ValueError("Missing locked dialogue")
    a=max(0,int(indices[0])-.018*SR)
    b=min(len(audio),int(indices[-1])+.025*SR)
    return audio[int(a):int(b)]

def shorten(audio, factor):
    if factor<=1.002:
        return audio
    return np.frombuffer(subprocess.check_output(
        ["ffmpeg","-v","error","-f","f32le","-ar",str(SR),"-ac","1","-i","-",
         "-af",f"atempo={factor:.6f}","-f","f32le","-"],input=audio.tobytes()),dtype="<f4")

def soundtrack(voice_script):
    load_voices(voice_script)
    a,b=(speech(i) for i in range(2))
    limits=(3.49,1.13)
    factors=[max(1,len(line)/SR/cap) for line,cap in zip((a,b),limits)]
    if max(factors)>1.30:
        raise ValueError(f"Locked voice take too long to fit naturally: {factors}")
    a,b=[shorten(line,f) for line,f in zip((a,b),factors)]
    start=.10
    first_end=start+len(a)/SR
    second=max(3.55,first_end+.105)
    positions=(start,second)
    assert second+len(b)/SR<4.96
    raw=np.zeros(5*SR,dtype=np.float32)
    for begin,line in zip(positions,(a,b)):
        i=round(begin*SR)
        level=min(.81/max(.001,np.max(np.abs(line))),.13/max(.001,np.sqrt(np.mean(line**2))))
        raw[i:i+len(line)]=line*level
    # Match the impact to the break between the setup and the second half of Bhaiya's line.
    window=.035
    env=[np.sqrt(np.mean(a[int(SR*t):int(SR*(t+window))]**2)) for t in np.arange(.94,1.62,.035) if int(SR*(t+window))<len(a)]
    impact=start+.94+.035*int(np.argmin(env)) if env else 1.16
    mouth=measure_mouth(raw[::3],FPS,5.)
    mix=raw.copy()
    for at, freq, gain, span in ((impact,58,.11,.32),(.17,173,.017,.10),(second,124,.024,.13)):
        t=np.arange(round(span*SR))/SR
        tone=np.sin(2*np.pi*(freq*t-18*t*t))*np.exp(-15*t)*np.minimum(1,t/.012)*gain
        n=round(at*SR)
        mix[n:n+len(tone)]+=tone
    with wave.open(str(OUT/"mix.wav"),"wb") as target:
        target.setparams((1,2,SR,0,"NONE","not compressed"))
        target.writeframes((np.clip(mix,-.98,.98)*32767).astype("<i2").tobytes())
    return mouth,positions,impact,first_end,second+len(b)/SR

def backdrop(path):
    src=ImageOps.fit(Image.open(path).convert("RGB"),(W,H),centering=(.5,.47)).filter(ImageFilter.GaussianBlur(5))
    px=np.asarray(src,dtype=np.float32)
    y=np.linspace(0,1,H)[:,None]
    x=np.linspace(-1,1,W)[None,:]
    w=(.12+.22*np.exp(-((y-.41)/.40)**2))[:,:,None]
    px=px*(1-w)+np.array([255,228,189])*w
    shade=(.18*x**2+.26*np.maximum(0,(y-.53)/.47))[:,:,None]
    px=px*(1-shade)+np.array([77,35,32])*shade
    return Image.fromarray(np.uint8(np.clip(px,0,255)),"RGB").convert("RGBA")

def box(draw,xy,fill,r=26,stroke=None,w=2):
    draw.rounded_rectangle(xy,radius=r,fill=fill,outline=stroke,width=w)

@lru_cache(maxsize=4)
def datecard(day,highlight):
    im=Image.new("RGBA",(400,328))
    d=ImageDraw.Draw(im)
    box(d,(6,15,394,324),"#ded0bc",32)
    box(d,(5,7,395,311),PAPER,32,GOLD if highlight else "#e9d3b8",4)
    box(d,(8,10,392,94),RED if highlight else RED_DARK,28)
    d.rectangle((8,67,392,99),fill=RED if highlight else RED_DARK)
    label(d,"जनवरी",(200,76),46,"#fff8ec",True)
    label(d,str(day),(200,224),145,RED if highlight else INK)
    label(d,"2024",(200,278),49,INK)
    for x in (69,332):
        box(d,(x-8,0,x+8,31),"#ecba71",6)
    return im

def paste_card(picture,day,x,y,scale,tilt,hot):
    base=datecard(day,hot)
    card=base.resize((round(base.width*scale),round(base.height*scale)),Image.Resampling.LANCZOS)
    card=card.rotate(tilt,Image.Resampling.BICUBIC,expand=True)
    at=(round(x-card.width/2),round(y-card.height/2))
    sh=Image.new("RGBA",card.size,"#4c2320")
    sh.putalpha(card.getchannel("A").point(lambda n: int(n*.39)).filter(ImageFilter.GaussianBlur(15)))
    picture.alpha_composite(sh,(at[0]+9,at[1]+19))
    picture.alpha_composite(card,at)

def character(im,golu,t,mouth,focus,impact,second):
    center=286 if golu else 722
    pose=(1-ease(t/.43))*((-28) if golu else 23)
    hit=pulse(t,impact,.63)
    ask=pulse(t,second-.08,.55)
    beat=ask if golu else hit
    w=(390 if golu else 444)+round(beat*(28 if golu else 15))
    end=1320-round(18*hit) if golu else 1335
    height=round(w*520/340)
    mood=("surprise" if impact<=t<impact+.66 else "think") if golu else ("think" if t<impact else "rest")
    if golu and t>=second:
        mood="happy"
    movement=.32*hit+.35*ask
    speaking=mouth if focus else None
    action=("raise" if t>=second else "chin") if golu else ("pointup" if t<second else "open")
    gaze= .81 if golu and impact<=t<second else (.43 if golu else -.41)
    sprite=puppet(golu,t,0,gaze,speaking,mood,(.7+.30*beat,action),gaze,.26*hit if golu else 0,movement)
    sprite=sprite.resize((w,height),Image.Resampling.LANCZOS)
    at=(round(center+pose+(24*ask if golu else 0)-w/2),end-height)
    shadow=Image.new("RGBA",sprite.size,"#4c2926")
    shadow.putalpha(sprite.getchannel("A").point(lambda n:n//4).filter(ImageFilter.GaussianBlur(10)))
    im.alpha_composite(shadow,(at[0]+10,at[1]+12))
    im.alpha_composite(sprite,at)

def frame(background,t,mouth,positions,impact,first_end,second_end):
    start,second=positions
    im=background.copy()
    d=ImageDraw.Draw(im)
    box(d,(63,145,962,218),PAPER,20,"#e2c197",3)
    label(d,"POSTAL EDGE",(236,196),34,RED)
    label(d,"postaledge.in",(807,195),31,INK)
    box(d,(264,274,755,356),RED_DARK,22)
    label(d,"GDS",(357,331),39,"#fff4df")
    d.line((417,311,469,311),fill=GOLD,width=5)
    d.polygon(((456,298),(473,311),(456,324)),fill=GOLD)
    label(d,"MTS  •  2027",(613,331),39,"#fff4df")
    label(d,"जॉइनिंग की तारीख",(511,413),40,"#fff5e7",True)
    kick=pulse(t,impact,.60)
    settle=1-ease(t/.27)
    bridge=ease((t-second+.17)/.47)
    # Both cards are readable at frame one; only the impact card gets a short lift.
    paste_card(im,1,300-15*bridge,566-24*bridge+9*settle,.84-.05*bridge,2.2-2.2*ease(t/.4),False)
    paste_card(im,2,723+14*bridge,566-24*bridge-17*kick,.84-.05*bridge+.037*kick,-2.2+2.2*ease(t/.4)-2*kick,t>=impact)
    character(im,True,t,mouth,second<=t<second_end,impact,second)
    character(im,False,t,mouth,start<=t<first_end,impact,second)
    if t>=4.47:
        arrival=ease((t-4.47)/.24)
        card_y=round(702-91*arrival)
        box(d,(283,card_y,753,card_y+86),RED_DARK,20,"#f2c376",3)
        label(d,"सर्विस कब तक गिनेगी?",(518,card_y+60),42,"#fff4df",True)
    # Foreground counter crosses in front of the cast, giving the shot three layers.
    d=ImageDraw.Draw(im)
    d.rectangle((0,1267,W,1413),fill="#b17a56")
    d.polygon(((0,1267),(W,1267),(W,1309),(0,1309)),fill="#d5a583")
    d.rectangle((0,1309,W,1318),fill="#8a493b")
    d.rectangle((0,1413,W,H),fill="#592b30")
    for y in range(1413,H):
        f=(y-1413)/(H-1413)
        d.line((0,y,W,y),fill=(round(89-19*f),round(43-13*f),round(48-9*f)))
    if t<impact:
        caption="सिर्फ़ एक दिन की कमी…"
    elif t<second:
        caption="और प्रमोशन एक साल लेट?"
    else:
        caption="वो कैसे भैया?"
    box(d,(82,1444,931,1574),PAPER,27)
    d.rounded_rectangle((104,1472,118,1547),radius=6,fill=GOLD if t<second else RED)
    label(d,caption,(508,1523),53,INK,True)
    return im.convert("RGB")

def main():
    OUT.mkdir(exist_ok=True)
    bg=backdrop(Path(sys.argv[1]))
    if len(sys.argv)==5:
        timing=json.loads(Path(sys.argv[4]).read_text())
        positions=timing["speech_starts"]
        impact,first_end,second_end=(timing[k] for k in ("impact","bhaiya_end","golu_end"))
        subprocess.run(["ffmpeg","-v","error","-y","-i",sys.argv[3],"-vn","-ac","1","-ar",str(SR),str(OUT/"mix.wav")],check=True)
        with wave.open(str(OUT/"mix.wav"),"rb") as track:
            speech=np.frombuffer(track.readframes(track.getnframes()),dtype="<i2").astype(np.float32)/32768
        mouth=measure_mouth(speech[::3],FPS,5.)
    else:
        mouth,positions,impact,first_end,second_end=soundtrack(Path(sys.argv[2]))
    target=OUT/"Postal_Edge_EP01_Hook_5s.mp4"
    cmd=["ffmpeg","-nostdin","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
         "-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-i",str(OUT/"mix.wav"),
         "-map","0:v","-map","1:a","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
         "-c:a","aac","-b:a","160k","-movflags","+faststart","-t","5",str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ffmpeg:
        for i in range(5*FPS):
            im=frame(bg,i/FPS,mouth[i],positions,impact,first_end,second_end)
            if i in (0,round(impact*FPS)+6,78,round(positions[1]*FPS)+8,148):
                im.resize((324,576),Image.Resampling.LANCZOS).save(OUT/f"qc-{i:03d}.jpg",quality=92)
            ffmpeg.stdin.write(im.tobytes())
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Hook encode failed")
    (OUT/"timing.json").write_text(json.dumps({"speech_starts":positions,"impact":impact,"bhaiya_end":first_end,"golu_end":second_end}))
if __name__=="__main__":
    main()
