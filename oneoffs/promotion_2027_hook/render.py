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
from hook_puppet import puppet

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
    photo=ImageOps.fit(Image.open(path).convert("RGB"),(W,H),centering=(.53,.48))
    px=np.asarray(photo.filter(ImageFilter.GaussianBlur(5)),dtype=np.float32)
    x=np.linspace(-1,1,W,dtype=np.float32)[None,:]
    y=np.linspace(-1,1,H,dtype=np.float32)[:,None]
    luminance=px[:,:,0]*.25+px[:,:,1]*.61+px[:,:,2]*.14
    px=.70*px+.30*luminance[:,:,None]
    lamplight=np.exp(-((x+.45)*1.7)**2-((y+.35)*1.7)**2)[:,:,None]
    falloff=(.15*x*x+.10*y*y+.19*np.maximum(0,(-y-.28)/.72))[:,:,None]
    px=px*(1-falloff)+np.array([42,22,17])*falloff
    px=px+(np.array([20,13,4])*lamplight)
    return Image.fromarray(np.clip(px,0,255).astype(np.uint8)).convert("RGBA")

def box(draw,xy,fill,r=26,stroke=None,w=2):
    draw.rounded_rectangle(xy,radius=r,fill=fill,outline=stroke,width=w)

@lru_cache(maxsize=1)
def calendar_base():
    art=Image.new("RGBA",(874,488))
    d=ImageDraw.Draw(art)
    box(d,(20,31,853,476),"#b89070",34)
    for y in (464,468,472):
        d.line((68,y,804,y),fill="#e2c1a3",width=1)
    box(d,(18,13,855,464),"#fcf3e6",34,"#d4ab83",2)
    box(d,(18,13,855,131),"#681e2a",34)
    d.rectangle((18,99,855,131),fill="#681e2a")
    d.line((18,132,855,132),fill="#dfab70",width=3)
    d.line((437,176,437,421),fill="#d7bfaa",width=2)
    for x in (99,775):
        d.ellipse((x-16,37,x+16,66),fill="#431922")
        d.arc((x-10,0,x+10,55),0,285,fill="#e2bd87",width=9)
    left="MTS 2027"
    right="जॉइनिंग कब हुई?"
    en,hi=font(42),font(45,True)
    a,b=d.textlength(left,font=en),d.textlength(right,font=hi)
    x=437-(a+18+b)/2
    d.text((round(x),94),left,font=en,fill="#fff4e3",anchor="ls")
    d.text((round(x+a+18),94),right,font=hi,fill="#fff4e3",anchor="ls")
    return art

OPENING_HIT=.63

def opening_energy(t):
    elapsed=t-OPENING_HIT
    return math.exp(-elapsed*8.4) if elapsed>=0 else 0.

FLIP_START=.33

def flip_projection(art,points,size):
    # Pillow samples target pixels back into the four corners of the original leaf.
    rows=[]
    answers=[]
    width,height=art.size
    for (x,y),(u,v) in zip(points,((0,0),(width,0),(width,height),(0,height))):
        rows.extend(([x,y,1,0,0,0,-x*u,-y*u],[0,0,0,x,y,1,-x*v,-y*v]))
        answers.extend((u,v))
    coeffs=np.linalg.solve(np.asarray(rows,dtype=float),answers)
    return art.transform(size,Image.Transform.PERSPECTIVE,tuple(coeffs),Image.Resampling.BICUBIC)

@lru_cache(maxsize=2)
def flip_leaf(day):
    panel=Image.new("RGBA",(352,233))
    d=ImageDraw.Draw(panel)
    box(d,(0,0,351,232),"#f9edde",17,"#e6cdb4",2)
    label(d,day,(176,159),172,"#392821")
    label(d,"जनवरी",(176,209),50,"#392821",True)
    return panel

def rolling_day(art,t,focus,jolt):
    d=ImageDraw.Draw(art)
    if t>=OPENING_HIT:
        selected=focus>.40
        ink="#fff3df" if selected else "#392821"
        label(d,"2",(644,311),172+round(18*jolt),ink)
        label(d,"जनवरी",(644,369),50,ink,True)
        label(d,"2024",(644,407 if selected else 421),42,"#f6d6a6" if selected else "#69473c")
        return
    if t<=FLIP_START:
        label(d,"1",(644,311),172,"#392821")
        label(d,"जनवरी",(644,369),50,"#392821",True)
        label(d,"2024",(644,421),42,"#69473c")
        return

    p=(t-FLIP_START)/(OPENING_HIT-FLIP_START)
    p=p*p*(3-2*p)
    incoming=p>=.5
    theta=math.pi*(p-1 if incoming else p)
    breadth=abs(math.cos(theta))
    tilt=math.sin(theta)
    leaf_h=max(3,233*breadth)
    middle=271
    top,bottom=middle-leaf_h/2,middle+leaf_h/2
    edge_top=12*tilt
    x0,x1=468,820
    points=((x0+edge_top,top),(x1-edge_top,top),(x1+edge_top,bottom),(x0-edge_top,bottom))
    alpha=pulse(t,FLIP_START,OPENING_HIT-FLIP_START)
    shade=Image.new("RGBA",art.size)
    box(ImageDraw.Draw(shade),(484,round(middle-leaf_h*.37)+17,811,round(middle+leaf_h*.37)+23),
        (88,42,25,round(104*alpha)),16)
    art.alpha_composite(shade.filter(ImageFilter.GaussianBlur(10)))
    art.alpha_composite(flip_projection(flip_leaf("2" if incoming else "1"),points,art.size))
    d=ImageDraw.Draw(art)
    d.line((480,middle,809,middle),fill=(147,106,77,round(158*alpha)),width=2)
    label(d,"2024",(644,421),42,"#69473c")

def calendar(im,t,impact,second):
    cue=ease((t-OPENING_HIT)/.10)
    jolt=opening_energy(t)
    hold=1-ease((t-second+.22)/.42)
    lift=pulse(t,impact,.31)
    art=calendar_base().copy()
    d=ImageDraw.Draw(art)
    focus=cue*hold
    if focus>.05:
        accent=(round(252-134*focus),round(243-210*focus),round(230-182*focus))
        box(d,(454,150,823,436),accent,18)
        h=416
        d.line((494,h,787,h),fill="#e3b177",width=2)
    label(d,"1",(227,311),172,"#392821")
    label(d,"जनवरी",(227,369),50,"#392821",True)
    label(d,"2024",(227,421),42,"#69473c")
    rolling_day(art,t,focus,jolt)
    scale=1+.078*jolt+.016*lift-.08*(1-hold)
    art=art.resize((round(art.width*scale),round(art.height*scale)),Image.Resampling.LANCZOS)
    art=art.rotate(-1.55*(1-ease(t/.30))+2.2*jolt*math.cos((t-OPENING_HIT)*32)+.44*lift,resample=Image.Resampling.BICUBIC,expand=True)
    y=545-35*jolt-15*lift-30*(1-hold)
    xy=(round(540-art.width/2),round(y-art.height/2))
    shade=Image.new("RGBA",art.size,(42,17,14))
    shade.putalpha(art.getchannel("A").point(lambda a:int(a*.45)).filter(ImageFilter.GaussianBlur(17)))
    d=ImageDraw.Draw(im)
    rope_left=round(540-art.width*.38)
    rope_right=round(540+art.width*.38)
    for x in (rope_left,rope_right):
        d.line((x,177,x,xy[1]+35),fill="#503328",width=8)
        d.line((x-1,177,x-1,xy[1]+35),fill="#d4ad81",width=3)
    im.alpha_composite(shade,(xy[0]+9,xy[1]+25))
    im.alpha_composite(art,xy)

def cast(im,golu,t,mouth,positions,first_end,second_end,impact):
    start,second=positions
    entry=ease((t-second+.63)/.48)
    if golu and entry==0:
        return
    date_reaction=ease((t-OPENING_HIT+.02)/.14)*(1-ease((t-OPENING_HIT-.53)/.30))
    ask=pulse(t,second,.51)
    speaking=(second<=t<second_end) if golu else (start<=t<first_end)
    width=382 if golu else round(481-51*entry)
    x=-75+370*entry if golu else 526+191*entry
    foot=1494-(14*ask if golu else 8*date_reaction)
    height=round(width*520/340)
    shadow=Image.new("RGBA",(362,75))
    ImageDraw.Draw(shadow).ellipse((25,15,335,57),fill=(66,37,32,152))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)),(round(x-181),round(foot-54)))
    turn=ease((t-second+.18)/.16)
    if golu:
        glance=.54+.32*turn
        gaze_up=(1-turn)*.89
        gesture="raise" if speaking else "chin"
        mood="surprise" if t<second+.29 else "think"
        arm=.56+.17*ask
    else:
        glance=(-.52 if entry>.53 else -.09)+.66*date_reaction
        gaze_up=.85*date_reaction
        gesture="pointup" if date_reaction>.13 else "open"
        mood="surprise" if date_reaction>.60 else "rest"
        arm=.50+.39*date_reaction
    sprite=puppet(golu,t,.51*(1-entry) if golu else 0,glance,mouth if speaking else None,mood,
                  (arm,gesture),glance,.13*ask if golu else 0,.14+.21*date_reaction,gaze_up=gaze_up)
    sprite=sprite.resize((width,height),Image.Resampling.LANCZOS)
    im.alpha_composite(sprite,(round(x-width/2),round(foot-height)))

def caption(im,t,impact,second):
    if t<impact:
        text=("सिर्फ़ ","एक दिन"," की कमी…")
    elif t<second:
        text=("और प्रमोशन ","एक साल"," लेट?")
    else:
        text=("वो ","कैसे"," भैया?")
    layer=Image.new("RGBA",(W,H))
    d=ImageDraw.Draw(layer)
    box(d,(113,1518,959,1609),(45,24,21,223),27,(232,194,153,156),2)
    fontface=font(51,True)
    widths=[d.textlength(chunk,font=fontface) for chunk in text]
    x=536-sum(widths)/2
    for i,(chunk,w) in enumerate(zip(text,widths)):
        d.text((round(x),1578),chunk,font=fontface,fill="#ffd18b" if i==1 else "#fff5e9",anchor="ls")
        x+=w
    im.alpha_composite(layer)

def effect_mix(speech,impact,second):
    mix=speech.copy()*.92
    rng=np.random.default_rng(17)
    def add(start,shape):
        i=round(start*SR)
        stop=min(i+len(shape),len(mix))
        mix[i:stop]+=shape[:stop-i]
    for tick in (.28,.43):
        t=np.arange(round(.044*SR))/SR
        shape=(np.sin(t*math.tau*1007)*.020 + rng.uniform(-.007,.007,len(t)))*np.exp(-t*112)*np.minimum(t/.003,1)
        add(tick,shape)
    t=np.arange(round(.33*SR))/SR
    phase=math.tau*(72*t-53*t*t)
    attack=np.minimum(1,t/.007)
    hit=(.14*np.sin(phase)+.05*np.sin(2*phase)+.017*np.sin(3.4*phase))*np.exp(-t*15)*attack
    add(OPENING_HIT,hit)
    t=np.arange(round(.22*SR))/SR
    noise=rng.normal(0,1,len(t))
    rustle=np.convolve(noise,[.4,.3,.17,.09,.04],mode="same")
    add(OPENING_HIT-.19,.023*rustle*np.sin(math.pi*t/.22)**1.8)
    t=np.arange(round(.13*SR))/SR
    add(second-.08,.015*np.sin(math.tau*(205*t+110*t*t))*np.sin(math.pi*t/.13)**2)
    peak=np.max(np.abs(mix))
    return mix*min(1,.94/max(peak,.01))

def frame(background,t,mouth,positions,impact,first_end,second_end):
    _,second=positions
    punch=ease((t-OPENING_HIT)/.085)*(1-ease((t-OPENING_HIT-.50)/.32))
    zoom=1+.028*ease(t/.52)+.056*punch
    ox=round(W*(1-1/zoom)*.46)
    oy=round(H*(1-1/zoom)*.42)
    im=background.crop((ox,oy,ox+round(W/zoom),oy+round(H/zoom))).resize((W,H),Image.Resampling.BICUBIC)
    calendar(im,t,impact,second)
    d=ImageDraw.Draw(im)
    box(d,(104,145,976,209),"#f9eddf",14)
    label(d,"POSTAL EDGE",(259,190),31,"#722739")
    label(d,"postaledge.in",(826,189),28,"#49352b")
    if t>=second+.20:
        box(ImageDraw.Draw(im),(295,767,786,824),"#f9eddf",15)
        label(ImageDraw.Draw(im),"सर्विस कब तक गिनेगी?",(540,806),37,"#68352f",True)
    cast(im,False,t,mouth,positions,first_end,second_end,impact)
    cast(im,True,t,mouth,positions,first_end,second_end,impact)
    caption(im,t,impact,second)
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
        enhanced=effect_mix(speech,impact,positions[1])
        with wave.open(str(OUT/"mix.wav"),"wb") as track:
            track.setparams((1,2,SR,0,"NONE","not compressed"))
            track.writeframes((enhanced*32767).astype("<i2").tobytes())
    else:
        mouth,positions,impact,first_end,second_end=soundtrack(Path(sys.argv[2]))
    target=OUT/"Postal_Edge_EP01_Hook_Calendar_Flip.mp4"
    cmd=["ffmpeg","-nostdin","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
         "-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-i",str(OUT/"mix.wav"),
         "-map","0:v","-map","1:a","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
         "-c:a","aac","-b:a","160k","-movflags","+faststart","-t","4.633333",str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ffmpeg:
        for i in range(139):
            im=frame(bg,i/FPS,mouth[i],positions,impact,first_end,second_end)
            if i in (0,12,15,18,21,24,35,round(impact*FPS)+4,78,round(positions[1]*FPS)+8,148):
                im.resize((324,576),Image.Resampling.LANCZOS).save(OUT/f"qc-{i:03d}.jpg",quality=92)
            ffmpeg.stdin.write(im.tobytes())
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Hook encode failed")
    (OUT/"timing.json").write_text(json.dumps({"speech_starts":positions,"impact":impact,"bhaiya_end":first_end,"golu_end":second_end}))
if __name__=="__main__":
    main()

