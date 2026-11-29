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
    src=ImageOps.fit(Image.open(path).convert("RGB"),(W,H),centering=(.51,.49))
    src=src.filter(ImageFilter.GaussianBlur(2.2))
    px=np.asarray(src,dtype=np.float32)
    y=np.linspace(0,1,H)[:,None]
    x=np.linspace(-1,1,W)[None,:]
    warm=(.08+.28*np.maximum(0,(y-.55)/.45))[:,:,None]
    px=px*(1-warm)+np.array([255,232,201])*warm
    shade=(.16*x**2+.14*np.maximum(0,(.50-y)/.50))[:,:,None]
    return Image.fromarray(np.uint8(np.clip(px*(1-shade)+np.array([101,48,39])*shade,0,255))).convert("RGBA")

def box(draw,xy,fill,r=26,stroke=None,w=2):
    draw.rounded_rectangle(xy,radius=r,fill=fill,outline=stroke,width=w)

def shadowed(im,bounds,fill,r=24,opacity=88):
    x,y,right,bottom=bounds
    shadow=Image.new("RGBA",(right-x+56,bottom-y+56))
    box(ImageDraw.Draw(shadow),(19,18,right-x+19,bottom-y+18),(53,26,29,opacity),r)
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)),(x-16,y-8))
    box(ImageDraw.Draw(im),bounds,fill,r)

NAVY="#24324b"

@lru_cache(maxsize=4)
def datecard(day,active):
    im=Image.new("RGBA",(440,388))
    d=ImageDraw.Draw(im)
    box(d,(13,25,430,379),"#c4a68c",31)
    box(d,(12,16,429,367),PAPER,31,"#e4c395",4)
    box(d,(14,17,427,111),RED if active else RED_DARK,29)
    d.rectangle((14,79,427,111),fill=RED if active else RED_DARK)
    label(d,"जनवरी",(220,83),52,"#fff8ec",True)
    label(d,str(day),(220,254),164,RED if active else NAVY)
    label(d,"2024",(220,327),59,INK)
    for x in (91,348):
        d.ellipse((x-18,46,x+18,79),fill="#69172a")
        d.arc((x-11,2,x+11,70),1,290,fill="#c8a56e",width=11)
        d.arc((x-12,1,x+7,65),-40,192,fill="#ffe4a4",width=5)
    return im

def paste_card(im,day,x,y,scale,tilt,active):
    art=datecard(day,active)
    art=art.resize((round(art.width*scale),round(art.height*scale)),Image.Resampling.LANCZOS).rotate(tilt,Image.Resampling.BICUBIC,expand=True)
    at=(round(x-art.width/2),round(y-art.height/2))
    shade=Image.new("RGBA",art.size,"#5b3029")
    shade.putalpha(art.getchannel("A").point(lambda a:a*2//5).filter(ImageFilter.GaussianBlur(13)))
    im.alpha_composite(shade,(at[0]+12,at[1]+23))
    im.alpha_composite(art,at)

def stamp(im,t,impact):
    age=t-impact
    arrival=ease(age/.23)
    art=Image.new("RGBA",(441,100))
    d=ImageDraw.Draw(art)
    box(d,(5,5,436,95),GOLD,18,"#af572c",4)
    box(d,(14,13,427,87),"#fff2cf",12,"#c97c3c",3)
    label(d,"सिर्फ़ 1 दिन का फर्क",(220,71),53,RED_DARK,True)
    art=art.rotate(-8+23*(1-arrival),Image.Resampling.BICUBIC,expand=True)
    art.putalpha(art.getchannel("A").point(lambda a:round(a*arrival)))
    im.alpha_composite(art,(round(513-art.width/2),round(785-art.height/2-45*(1-arrival))))

def cast(im,golu,t,mouth,positions,first_end,second_end,impact):
    start,second=positions
    entry=ease((t-(second-.37))/.38)
    if golu and entry==0:
        return
    hit=pulse(t,impact,.48)
    question=pulse(t,second,.55)
    speaking=(second<=t<second_end) if golu else (start<=t<first_end)
    width=400 if golu else round(486-49*entry)
    baseline=1612-8*hit-(17*question if golu else 0)
    x=(-108+entry*407) if golu else 523+183*entry
    art_h=round(width*520/340)
    shade=Image.new("RGBA",(295,54))
    ImageDraw.Draw(shade).ellipse((15,9,279,42),fill=(71,45,36,133))
    im.alpha_composite(shade.filter(ImageFilter.GaussianBlur(10)),(round(x-147),round(baseline-36)))
    gaze=(.65 if golu else (-.59 if entry>.5 else -.13))
    action=("raise" if speaking else "chin") if golu else ("pointup" if t>=impact and t<second-.25 else "open")
    mood=("surprise" if t<second+.40 else "think") if golu else ("surprise" if impact<=t<impact+.37 else "think" if impact+.37<=t<second else "rest")
    art=puppet(golu,t,(1-entry)*.63 if golu else 0,gaze,mouth if speaking else None,mood,
               (.69+.25*max(hit,question),action),gaze,.17*question,.24+.27*hit)
    art=art.resize((width,art_h),Image.Resampling.LANCZOS)
    im.alpha_composite(art,(round(x-width/2),round(baseline-art_h)))

def quote(im,t,impact,second):
    if t<impact:
        parts=("सिर्फ़ ","एक दिन"," की कमी…")
        speaker="डाकिया भैया"
    elif t<second:
        parts=("और प्रमोशन ","एक साल"," लेट?")
        speaker="डाकिया भैया"
    else:
        parts=("वो ","कैसे"," भैया?")
        speaker="गोलू"
    shadowed(im,(124,1431,925,1544),PAPER,21,85)
    d=ImageDraw.Draw(im)
    box(d,(438,1413,610,1462),NAVY if t>=second else RED,16)
    label(d,speaker,(524,1448),29,PAPER,True)
    f=font(52,True)
    widths=[d.textlength(p,font=f) for p in parts]
    x=524-sum(widths)/2
    for i,(p,w) in enumerate(zip(parts,widths)):
        if i==1:
            box(d,(round(x)-3,1481,round(x+w)+3,1526),GOLD,7)
        d.text((round(x),1516),p,font=f,fill=INK,anchor="ls")
        x+=w

@lru_cache(maxsize=1)
def tension_overlay():
    x=np.linspace(-1,1,W,dtype=np.float32)[None,:]
    y=np.linspace(-1,1,H,dtype=np.float32)[:,None]
    radius=np.sqrt((x*.90)**2+((y+.16)*.83)**2)
    opacity=np.clip((radius-.35)*170,0,138).astype(np.uint8)
    layer=Image.new("RGBA",(W,H),(83,22,29))
    layer.putalpha(Image.fromarray(opacity))
    return layer

def warning_light(im,t,impact,release):
    tension=(.32*ease(t/.87)+.49*pulse(t,impact-.10,.53))*(1-ease((t-release+.52)/.42))
    if tension<.004:
        return
    shadow=tension_overlay().copy()
    shadow.putalpha(shadow.getchannel("A").point([round(tension*i) for i in range(256)]))
    im.alpha_composite(shadow)

def turning_page(im,x,y,t,impact):
    span=.24
    p=(t-impact+.17)/span
    if not 0 < p < 1:
        return
    # A loose sheet hinges upward. The underlying year stays visible.
    width=379
    swing=math.sin(math.pi*p)
    height=round(139*swing)
    layer=Image.new("RGBA",(width+72,190))
    d=ImageDraw.Draw(layer)
    turn=round(39*p)
    opacity=round(213*swing)
    d.polygon(((19,149),(width+19,149),(width+turn,149-height),(turn+37,149-height)),
              fill=(255,238,200,opacity))
    d.line(((turn+37,149-height),(width+turn,149-height)),fill=(255,222,159,round(238*swing)),width=4)
    for i in range(4):
        left=24+i*13
        yy=147-i*34
        d.line((left,yy,left-13,yy+26),fill=(255,196,111,round((105-13*i)*swing)),width=3)
    im.alpha_composite(layer,(round(x-width/2-15),round(y-175)))

def strike_lines(im,x,y,t,impact):
    k=(t-impact)/.34
    if not 0<=k<1:
        return
    art=Image.new("RGBA",(560,470))
    d=ImageDraw.Draw(art)
    fade=(1-k)**1.4
    for n in range(11):
        theta=n*math.tau/11+.23
        start=165+47*k
        end=start+15+22*fade
        x0=280+math.cos(theta)*start
        y0=222+math.sin(theta)*start*.84
        x1=280+math.cos(theta)*end
        y1=222+math.sin(theta)*end*.84
        d.line((x0,y0,x1,y1),fill=(255,200,108,round(201*fade)),width=round(2+3*fade))
    im.alpha_composite(art,(round(x-280),round(y-222)))

def effect_mix(speech,impact,second):
    mix=speech.copy()*.92
    rng=np.random.default_rng(17)
    def add(start,shape):
        i=round(start*SR)
        stop=min(i+len(shape),len(mix))
        mix[i:stop]+=shape[:stop-i]
    for tick in (.32,.71,1.09):
        t=np.arange(round(.044*SR))/SR
        shape=(np.sin(t*math.tau*1007)*.020 + rng.uniform(-.007,.007,len(t)))*np.exp(-t*112)*np.minimum(t/.003,1)
        add(tick,shape)
    t=np.arange(round(.34*SR))/SR
    bell=np.sin(math.tau*(73*t-42*t*t))*.070*np.exp(-t*12)*np.minimum(t/.009,1)
    add(impact,bell)
    t=np.arange(round(.22*SR))/SR
    noise=rng.normal(0,1,len(t))
    rustle=np.convolve(noise,[.4,.3,.17,.09,.04],mode="same")
    add(impact-.19,.032*rustle*np.sin(math.pi*t/.22)**1.8)
    t=np.arange(round(.13*SR))/SR
    add(second-.08,.015*np.sin(math.tau*(205*t+110*t*t))*np.sin(math.pi*t/.13)**2)
    peak=np.max(np.abs(mix))
    return mix*min(1,.94/max(peak,.01))

def frame(background,t,mouth,positions,impact,first_end,second_end):
    _,second=positions
    zoom=1+.048*ease(t/.83)+.045*pulse(t,impact-.028,.29)
    source=(round(W*(1-1/zoom)/2),round(H*(1-1/zoom)*.41))
    im=background.crop((source[0],source[1],source[0]+round(W/zoom),source[1]+round(H/zoom))).resize((W,H),Image.Resampling.BICUBIC)
    warning_light(im,t,impact,second)
    d=ImageDraw.Draw(im)
    shadowed(im,(72,125,1000,196),PAPER,21,66)
    d=ImageDraw.Draw(im)
    label(d,"POSTAL EDGE",(223,174),32,RED_DARK)
    label(d,"postaledge.in",(841,174),32,INK)
    box(d,(313,227,766,300),NAVY,28)
    label(d,"GDS",(391,275),37,PAPER)
    d.line((445,257,490,257),fill=GOLD,width=4)
    d.polygon(((482,248),(496,257),(482,266)),fill=GOLD)
    label(d,"MTS • 2027",(616,275),37,GOLD)
    motion=pulse(t,.27,.48)
    kick=pulse(t,impact,.48)
    split=ease((t-.06)/.31)
    closing=ease((t-second+.25)/.46)
    paste_card(im,1,343-33*split-11*closing,528+11*motion-37*closing,.93-.06*closing,7-5*split+2*motion,False)
    j=t-impact
    shake=12*math.sin(j*59)*math.exp(-j*16) if 0<=j<.26 else 0
    right=728+32*split+11*closing+shake
    height=532-21*motion-37*closing-34*kick
    paste_card(im,2,right,height,.93-.06*closing+.065*kick,-7+5*split-5*motion+shake*.28,t>=impact)
    strike_lines(im,right,height,t,impact)
    turning_page(im,right,height,t,impact)
    if impact<t<second:
        stamp(im,t,impact)
    if closing>.39:
        shadowed(im,(272,715,805,793),PAPER,22,60)
        label(ImageDraw.Draw(im),"सर्विस कब तक गिनेगी?",(539,772),49,RED_DARK,True)
    cast(im,False,t,mouth,positions,first_end,second_end,impact)
    cast(im,True,t,mouth,positions,first_end,second_end,impact)
    quote(im,t,impact,second)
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
    target=OUT/"Postal_Edge_EP01_Hook_Impact.mp4"
    cmd=["ffmpeg","-nostdin","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
         "-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-i",str(OUT/"mix.wav"),
         "-map","0:v","-map","1:a","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p",
         "-c:a","aac","-b:a","160k","-movflags","+faststart","-t","5",str(target)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ffmpeg:
        for i in range(5*FPS):
            im=frame(bg,i/FPS,mouth[i],positions,impact,first_end,second_end)
            if i in (0,round(impact*FPS)-2,round(impact*FPS)+4,78,round(positions[1]*FPS)+8,148):
                im.resize((324,576),Image.Resampling.LANCZOS).save(OUT/f"qc-{i:03d}.jpg",quality=92)
            ffmpeg.stdin.write(im.tobytes())
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Hook encode failed")
    (OUT/"timing.json").write_text(json.dumps({"speech_starts":positions,"impact":impact,"bhaiya_end":first_end,"golu_end":second_end}))
if __name__=="__main__":
    main()

