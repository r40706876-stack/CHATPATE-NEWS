"""Five-second Postal Edge reel with a continuous two-character setup and original desk graphics."""
import argparse
from functools import lru_cache
import importlib.util
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from postal_edge_lip_shapes import measure_mouth
from postal_edge_puppet import puppet

source = Path(__file__).resolve().parents[1] / "postal_syllabus_hook_preview/render_syllabus.py"
spec = importlib.util.spec_from_file_location("shared_layout", source)
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
label, box = layout.label, layout.box

W, H, FPS, RATE = 720, 1280, 30, 48000
CREAM, RED, INK, GOLD, NAVY = "#fff6e8", "#a32b38", "#2d1b25", "#ffda67", "#25304c"


def ease(x):
    x = min(1, max(0, x))
    return x*x*(3-2*x)


def window(value, start, end):
    return ease((value-start)/(end-start))


def plate(path):
    source = Image.open(path).convert("RGB")
    im = ImageOps.fit(source, (W,H), method=Image.Resampling.LANCZOS, centering=(.5,.43))
    im = im.filter(ImageFilter.GaussianBlur(3))
    pixels = np.array(im,dtype=np.float32)
    y,x = np.ogrid[-1:1:H*1j,-1:1:W*1j]
    shade = 1 - .15 * (x*x + .55*y*y)
    light = np.exp(-(((x+.28)/.83)**2 + ((y+.26)/.88)**2))*.21
    pixels = pixels * shade[:,:,None] * (1-light[:,:,None])
    pixels += np.array([255,210,168])*light[:,:,None] + np.array([9,3,2])
    return Image.fromarray(np.uint8(np.clip(pixels,0,255))).convert("RGBA")


def actor(im, golu, t, center, top, width, facing, mouth, mood, gesture, strength):
    sprite = puppet(golu,t,0,facing,mouth,mood,(strength,gesture),facing,0,.10*math.sin(t*4))
    sprite = sprite.resize((round(width),round(width*520/340)),Image.Resampling.LANCZOS)
    at = (round(center-width/2),round(top))
    alpha = sprite.getchannel("A").point(lambda a:a*25//100).filter(ImageFilter.GaussianBlur(5))
    shadow = Image.new("RGBA",sprite.size,"#412124")
    shadow.putalpha(alpha)
    im.alpha_composite(shadow,(at[0]+5,at[1]+8))
    im.alpha_composite(sprite,at)


@lru_cache
def desk():
    image = Image.new("RGBA",(W,H))
    d = ImageDraw.Draw(image)
    for y in range(732,H):
        mix = min(1,(y-732)/397)
        tone = tuple(round(a*(1-mix)+b*mix) for a,b in zip((181,110,82),(116,60,51)))
        d.line((0,y,W,y),fill=tone)
    rng = np.random.default_rng(27)
    for _ in range(340):
        x = int(rng.integers(-90,700))
        y = int(rng.integers(740,H))
        w = int(rng.integers(18,156))
        color = (224,148,106,115) if rng.integers(2) else (116,55,47,127)
        d.line((x,y,x+w,y+int(rng.integers(-3,4))),fill=color)
    surface = Image.new("L",(W,H))
    ImageDraw.Draw(surface).polygon(((0,777),(720,729),(720,H),(0,H)),fill=255)
    image.putalpha(surface)
    d = ImageDraw.Draw(image)
    d.line((0,778,720,730),fill="#f0b68a",width=5)
    return image


def notebook():
    page = Image.new("RGBA",(345,226))
    d = ImageDraw.Draw(page)
    box(d,(6,24,339,218),"#593537",22)
    box(d,(8,15,337,208),"#9d434f",18)
    box(d,(14,12,330,199),"#d7bca3",14)
    box(d,(18,7,326,192),"#fff5df",12,"#e1c19d")
    d.line((172,15,172,184),fill="#b28a73",width=2)
    for x in (33,189):
        for row in range(48,173,20):
            d.line((x,row,x+121,row),fill="#dfc5a7",width=2)
    d.line((207,171,307,153),fill="#973941",width=9)
    d.polygon(((308,150),(320,150),(310,157)),fill="#5b3330")
    return page.rotate(-8,Image.Resampling.BICUBIC,expand=True)


@lru_cache
def clock():
    im = Image.new("RGBA",(119,126))
    d = ImageDraw.Draw(im)
    d.ellipse((7,12,116,121),fill="#693d39")
    d.ellipse((4,4,111,111),fill=RED)
    d.ellipse((13,13,102,102),fill="#ffe7c4")
    for i in range(12):
        angle=i*math.tau/12
        d.line((57+math.sin(angle)*33,57-math.cos(angle)*33,
                57+math.sin(angle)*39,57-math.cos(angle)*39),fill="#935748",width=2)
    return im


def time_prop(im,t,question):
    c=clock().copy()
    d=ImageDraw.Draw(c)
    speed = min(t,question)
    for a,l,ink,w in ((1.02+speed*.17,22,INK,4),(speed*6.7,34,RED,3)):
        d.line((57,57,57+l*math.sin(a),57-l*math.cos(a)),fill=ink,width=w)
    d.ellipse((53,53,61,61),fill=RED)
    im.alpha_composite(c,(577,671))


def phone(t,question):
    ph=Image.new("RGBA",(198,299))
    d=ImageDraw.Draw(ph)
    box(d,(16,12,191,295),"#6d3b3b",25)
    box(d,(4,3,184,284),"#30232b",25,"#674653")
    box(d,(13,13,175,274),"#f7e8dc",19)
    box(d,(64,23,120,29),"#8b5d5d",3)
    box(d,(19,42,170,86),RED,10)
    label(d,94,64,"नोट्स",23,CREAM)
    feed = Image.new("RGBA",(149,168))
    q = ImageDraw.Draw(feed)
    span = 49
    scroll = min(t,question)*70
    for i in range(8):
        y=round(3+i*span-scroll)
        if -47<y<168:
            box(q,(2,y,146,y+39),"#fffbf2",8)
            box(q,(9,y+7,35,y+32),("#a83243","#b97754","#8e637b")[i%3],6)
            q.line((44,y+13,130,y+13),fill="#9a6c6e",width=3)
            q.line((44,y+23,112,y+23),fill="#d4ada1",width=3)
    ph.alpha_composite(feed,(20,91))
    return ph.rotate(10,Image.Resampling.BICUBIC,expand=True)


def shadow_under(im,size,at):
    sh=Image.new("RGBA",size)
    d=ImageDraw.Draw(sh)
    d.ellipse((8,9,size[0]-8,size[1]-9),fill=(49,22,25,108))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)),at)


def gold_exposure(im,t,question):
    # A brief pool of light redirects attention from the moving screen to the empty page.
    p=window(t,question-.05,question+.33)
    if p==0:
        return
    light=Image.new("RGBA",(350,249))
    d=ImageDraw.Draw(light)
    d.ellipse((17,19,333,229),fill=(255,235,158,round(81*p)))
    im.alpha_composite(light.filter(ImageFilter.GaussianBlur(38)),(301,794))


@lru_cache
def book_pose():
    return notebook()


def caption(im,t,first,question):
    d=ImageDraw.Draw(im)
    box(d,(46,1046,674,1141),"#6d3a3b",20)
    box(d,(46,1038,674,1133),CREAM,20,"#e4b798")
    if t < first:
        label(d,360,1086,"GDS साथियों!",41,INK)
    elif t < question:
        label(d,360,1086,"पढ़ने के लिए समय तो निकालते हो…",34,INK)
    else:
        p=window(t,question,question+.28)
        hi=round(144*p)
        if hi:
            box(d,(183-hi//2,1061,183+hi//2,1108),GOLD,8)
        label(d,360,1086,"असली पढ़ाई कितनी होती है?",41,INK)


def shot(base,t,mouth,first,question):
    p=window(t,0,4.8)
    im=ImageOps.fit(base,(W,H),centering=(.51,.48),bleed=.012+.018*p)
    turn=window(t,question-.16,question+.36)
    attention=window(t,first-.05,first+.42)
    actor(im,True,t,225,246,421,.66-.58*turn,None,"think","chin",.65+.11*attention)
    pose="stop" if t<first else "left" if t<question else "pointleft"
    face=-.13-.26*attention+.27*turn
    actor(im,False,t,498-15*p,222,449,face,mouth,"concern",pose,.78)
    im.alpha_composite(desk())
    time_prop(im,t,question)
    shadow_under(im,(346,141),(328,895))
    gold_exposure(im,t,question)
    im.alpha_composite(book_pose(),(325,798))
    phone_shift=round(13*math.sin(min(t,question)*3.4))
    shadow_under(im,(224,100),(74,934))
    im.alpha_composite(phone(t,question),(81+phone_shift,701))
    # The glance and gesture carry the final beat; retain the same wide camera geometry.
    d=ImageDraw.Draw(im)
    box(d,(42,103,678,151),CREAM,12)
    label(d,137,128,"POSTAL EDGE",22,RED)
    label(d,568,128,"postaledge.in",22,INK)
    caption(im,t,first,question)
    return im.convert("RGB")


def cue(dry,low,high,fallback):
    bins = dry[:len(dry)//480*480].reshape(-1,480)
    rms=np.sqrt(np.mean(bins*bins,axis=1))
    threshold=max(.008,float(np.max(rms))*.071)
    lo,hi=round(low*100),round(high*100)
    best=None
    start=lo
    while start<hi:
        if rms[start]>=threshold:
            start+=1
            continue
        stop=start+1
        while stop<hi and rms[stop]<threshold:
            stop+=1
        if stop-start>=7 and (best is None or stop-start>best[0]):
            best=(stop-start,(start+stop)/200)
        start=stop
    return best[1] if best else fallback


def sound(voice,out):
    cmd=["ffmpeg","-v","error","-i",str(voice),"-ac","1","-ar",str(RATE),"-f","f32le","-"]
    samples=np.frombuffer(subprocess.check_output(cmd),dtype="<f4")
    if not 2.8*RATE <= len(samples) <= 4.90*RATE:
        raise RuntimeError("Unexpected duration in approved voice artifact")
    dry=np.zeros(RATE*5,dtype=np.float32)
    lead=round(.034*RATE)
    dry[lead:lead+len(samples)]=samples*min(1.18,.84/max(np.max(np.abs(samples)),.001))
    first=cue(dry,.64,1.24,1.02)
    question=cue(dry,2.20,3.30,2.84)
    mix=dry.copy()
    for at,hz,gain,timing in ((.02,161,.034,.15),(.75,405,.010,.07),(1.60,395,.009,.06),(question,146,.022,.14)):
        t=np.arange(round(timing*RATE))/RATE
        envelope=np.sin(np.pi*t/timing)**2
        tone=np.sin(2*np.pi*(hz*t-160*t*t))*gain*envelope
        i=round(at*RATE)
        mix[i:i+len(tone)]+=tone
    np.clip(mix,-.97,.97).astype("<f4").tofile(out)
    return measure_mouth(dry[::3],FPS,5), first, question


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--office",type=Path,required=True)
    parser.add_argument("--voice",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    bg=plate(args.office)
    raw=args.output.with_suffix(".f32")
    mouths,first,question=sound(args.voice,raw)
    print(f"Visual cues: {first:.2f}, {question:.2f}; audio source: {args.voice.name}",flush=True)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
         "-r",str(FPS),"-i","-","-f","f32le","-ar",str(RATE),"-ac","1","-i",str(raw),
         "-vf","scale=1080:1920:flags=lanczos","-c:v","libx264","-preset","fast","-crf","17",
         "-threads","4","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",str(args.output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        for index in range(150):
            frame=shot(bg,index/FPS,mouths[index],first,question)
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("MP4 encoding failed")
    raw.unlink()


if __name__=="__main__":
    main()
