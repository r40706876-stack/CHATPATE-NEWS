"""Render the approved Hindi Postal Edge short after its existing five-second hook."""

import argparse
from functools import lru_cache
import importlib.util
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageSequence
from postal_edge_lip_shapes import measure_mouth
from postal_edge_puppet import puppet

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
layout_path = ROOT.parent / "postal_syllabus_hook_preview" / "render_syllabus.py"
if not layout_path.exists():
    layout_path = ROOT.parent / "draft" / "render_syllabus.py"
spec = importlib.util.spec_from_file_location("reel_layout", layout_path)
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)

W, H, FPS, RATE = 720, 1280, 30, 48000
CREAM, RED, DEEP, INK, GOLD, NAVY = "#fff8ed", "#a52c3c", "#722435", "#30202a", "#ffda6a", "#25304b"
PALE, LINE = "#f6e1d3", "#e2bca6"
PACING = [4.2, 3.4, 6.0, 5.0, 5.2]
CAPTIONS = [
    ("आधा समय तो सही नोट्स", "और क्वेश्चन ढूँढने में", "ही निकल जाता है!"),
    ("बस इसी परेशानी को समझते हुए", "हमने शुरू किया है Postal Edge।"),
    ("यहाँ टॉपिक आसान भाषा में समझाए हैं,", "चित्रों वाले नोट्स हैं,", "और तैयारी चेक करने के लिए मॉक टेस्ट हैं।"),
    ("पहले फ्री डेमो क्लास देखो,", "खुद पढ़कर समझो", "और फिर फैसला करो।"),
    ("और GDS से MTS बनने के लिए", "शुरुआत कहाँ से करें?", "अगले पार्ट में बताऊँगा।"),
]
KEY = [
    ("आधा समय", "क्वेश्चन", "निकल जाता है"),
    ("परेशानी", "Postal Edge"),
    ("आसान भाषा", "चित्रों वाले नोट्स", "मॉक टेस्ट"),
    ("फ्री डेमो क्लास", "खुद पढ़कर समझो", "फैसला करो"),
    ("GDS से MTS", "शुरुआत कहाँ से करें", "अगले पार्ट"),
]

def smooth(x):
    x = min(1, max(0, x))
    return x*x*(3-2*x)

def at(t, start, end):
    return smooth((t-start)/(end-start))

def rect(d, bounds, fill, radius=14, outline=None):
    layout.box(d, bounds, fill, radius, outline)

def type_at(d, x, y, value, size, color=INK):
    layout.label(d, x, y, value, size, color)

def panel(im, bounds, color=CREAM, radius=22):
    a,b,c,d=bounds
    shade=Image.new("RGBA",(c-a+50,d-b+50))
    rect(ImageDraw.Draw(shade),(22,22,c-a+22,d-b+27),(55,25,28,90),radius)
    im.alpha_composite(shade.filter(ImageFilter.GaussianBlur(9)),(a-22,b-15))
    rect(ImageDraw.Draw(im),bounds,color,radius,LINE)

@lru_cache
def room(name):
    path=ASSETS/f"{name}.webp"
    if not path.exists():
        path=ROOT.parent/"draft"/"office"/"office1.jpg"
    picture=Image.open(path).convert("RGB")
    im=ImageOps.fit(picture,(W,H),centering=(.49,.43),method=Image.Resampling.LANCZOS)
    im=im.filter(ImageFilter.GaussianBlur(2.25)).convert("RGBA")
    return Image.alpha_composite(im,Image.new("RGBA",(W,H),(139,59,49,39)))

def background(name,t,cinematic=.014):
    p=smooth(t/.72)
    return ImageOps.fit(room(name),(W,H),bleed=.02+cinematic*p,centering=(.48+.025*p,.51))

def brand(im):
    d=ImageDraw.Draw(im)
    rect(d,(47,103,673,154),CREAM,12)
    rect(d,(58,115,64,142),RED,3)
    type_at(d,144,129,"POSTAL EDGE",23,RED)
    type_at(d,560,129,"postaledge.in",22,NAVY)

def actor(im,role,t,center,top,scale,mouth=None,gesture="open",gaze=0,mood="happy"):
    is_golu=role=="golu"
    facing=.37 if is_golu else -.38
    movement=.18*math.sin(t*4.2)
    art=puppet(is_golu,t,0,facing,mouth,mood,(.71,gesture),gaze,0,movement)
    art=art.resize((scale,round(scale*520/340)),Image.Resampling.LANCZOS)
    at=(round(center-scale/2),round(top))
    shade=Image.new("RGBA",art.size,(55,25,24))
    shade.putalpha(art.getchannel("A").point(lambda a:a*32//100).filter(ImageFilter.GaussianBlur(4)))
    im.alpha_composite(shade,(at[0]+5,at[1]+7))
    im.alpha_composite(art,at)

def chip(im, x, y, text, width=224):
    d=ImageDraw.Draw(im)
    rect(d,(x-width//2,y-22,x+width//2,y+22),NAVY,12)
    type_at(d,x,y,text,23,CREAM)

def word_groups(index):
    return CAPTIONS[index]

def active_group(index, t, seconds):
    groups=word_groups(index)
    weight=np.array([sum(len(x) for x in line.split())+2 for line in groups],dtype=float)
    bounds=np.cumsum(weight)/sum(weight)*max(.1,seconds)
    return min(len(groups)-1,int(np.searchsorted(bounds,max(0,t-.04),side="right")))

def captions(im,index,t,seconds):
    k=active_group(index,t,seconds)
    text=CAPTIONS[index][k]
    keyword=KEY[index][k]
    panel(im,(42,1027,678,1118),CREAM,18)
    d=ImageDraw.Draw(im)
    font=33
    while layout.text_width(d,text,font)>578:
        font-=1
    p=text.find(keyword)
    if p>=0:
        x=360-layout.text_width(d,text,font)/2+layout.text_width(d,text[:p],font)
        w=layout.text_width(d,keyword,font)
        rect(d,(round(x)-4,1053,round(x+w)+4,1092),GOLD,6)
    type_at(d,360,1072,text,font)

def sheet_icon(im,x,y,kind,t):
    art=Image.new("RGBA",(156,185))
    panel(art,(9,8,142,169),CREAM,14)
    d=ImageDraw.Draw(art)
    rect(d,(18,18,133,63),RED if kind!="क्वेश्चन" else NAVY,8)
    type_at(d,76,40,kind,19,CREAM)
    for i in range(3):
        line_y=85+i*23
        rect(d,(30,line_y,35,line_y+7),"#bb7373",2)
        d.line((45,line_y+3,114,line_y+3),fill="#c5a094",width=3)
    art=art.rotate(-8+5*math.sin(t*1.7),Image.Resampling.BICUBIC,expand=True)
    im.alpha_composite(art,(round(x),round(y)))

def study_problem(t,seconds,mouth):
    p=at(t,0,.42)
    im=background("study",t)
    actor(im,"golu",t,224,394,428,mouth,"chin",.68,"think")
    actor(im,"bhaiya",t,505,452,356,None,"open",-.55)
    panel(im,(82,219,638,370),CREAM)
    d=ImageDraw.Draw(im)
    type_at(d,360,268,"सही नोट्स कहाँ मिलेंगे?",42,INK)
    rect(d,(229,317,491,354),GOLD,10)
    type_at(d,360,336,"फ्री डेमो क्लास",25,RED)
    x=141+48*p
    sheet_icon(im,x,780,"नोट्स",t)
    sheet_icon(im,362-19*p,805,"क्वेश्चन",t+.61)
    return im

def introduction(t,seconds,mouth):
    p=at(t,0,.49)
    im=background("counter",t)
    panel(im,(70,222,650,493),CREAM,27)
    d=ImageDraw.Draw(im)
    rect(d,(107,265,613,378),RED,19)
    type_at(d,360,322,"Postal Edge",70,CREAM)
    type_at(d,360,423,"GDS से MTS / Postman",33,INK)
    chip(im,360,535,"फ्री डेमो क्लास")
    actor(im,"golu",t,227,558,351,None,"chin",.71)
    actor(im,"bhaiya",t,488,520-13*p,421,mouth,"welcome",-.36)
    return im

@lru_cache
def demo_frames():
    path=ASSETS/"demo.webp"
    if not path.exists():
        return []
    source=Image.open(path)
    return [x.convert("RGBA").copy() for x in ImageSequence.Iterator(source)]

def demo_screen(im,t,x=89,y=306,width=542,height=337):
    panel(im,(x,y,x+width,y+height),NAVY,20)
    frames=demo_frames()
    if frames:
        img=frames[min(len(frames)-1,round(max(0,t)*12))]
        picture=ImageOps.fit(img,(width-20,height-19),method=Image.Resampling.LANCZOS,centering=(.5,.38))
        mask=Image.new("L",picture.size)
        ImageDraw.Draw(mask).rounded_rectangle((0,0,picture.width-1,picture.height-1),radius=12,fill=255)
        picture.putalpha(mask)
        im.alpha_composite(picture,(x+10,y+9))
    else:
        type_at(ImageDraw.Draw(im),x+width/2,y+height/2,"डाकघर की कार्यप्रणाली",34,CREAM)

def delivery_example(im,t):
    panel(im,(86,325,634,653),CREAM)
    d=ImageDraw.Draw(im)
    type_at(d,360,370,"एक पत्र की यात्रा",36,INK)
    d.line((161,492,553,492),fill="#ba7a75",width=5)
    for x,name,kind in ((164,"पत्र","box"),(360,"छँटाई","sort"),(553,"डिलीवरी","home")):
        d.ellipse((x-47,445,x+47,539),fill=PALE,outline="#e0b6a6",width=2)
        if kind=="box":
            rect(d,(x-20,460,x+20,521),RED,13)
            d.line((x-11,478,x+11,478),fill=CREAM,width=4)
            d.ellipse((x-3,504,x+3,510),fill=GOLD)
        elif kind=="sort":
            rect(d,(x-25,469,x+25,516),NAVY,7)
            for a in (-16,0,16):
                for b in (479,493,508):
                    d.rectangle((x+a-4,b-3,x+a+4,b+3),fill=GOLD)
        else:
            d.polygon(((x-29,487),(x,459),(x+29,487)),fill=RED)
            rect(d,(x-22,484,x+22,524),"#ce8c6b",4)
            d.rectangle((x-6,502,x+6,524),fill=CREAM)
        type_at(d,x,571,name,25,INK)
    travel=at(t,.06,1.63)
    x=round(164+389*travel)
    y=round(417-20*math.sin(math.pi*travel))
    rect(d,(x-20,y-12,x+20,y+12),GOLD,4,"#a45e56")
    d.line((x-17,y-8,x,y+4,x+17,y-8),fill=RED,width=2)

def lesson_notes(im,t):
    panel(im,(79,323,641,638),CREAM)
    d=ImageDraw.Draw(im)
    rect(d,(120,349,600,417),RED,13)
    type_at(d,360,383,"डाकघर के प्रकार",38,CREAM)
    for i,(abbr,desc) in enumerate((("HO","प्रधान डाकघर"),("SO","उप डाकघर"),("BO","शाखा डाकघर"))):
        p=at(t,i*.20,i*.20+.32)
        if p==0:
            continue
        x=178+i*182
        y=511+round(26*(1-p))
        rect(d,(x-70,y-62,x+70,y+62),PALE,16)
        type_at(d,x,y-21,abbr,40,RED)
        type_at(d,x,y+31,desc,21,INK)

def mock_card(im,t):
    panel(im,(91,310,629,647),CREAM)
    d=ImageDraw.Draw(im)
    type_at(d,360,371,"HO का पूरा नाम क्या है?",36,INK)
    for i,option in enumerate(("Head Office","Home Office","Head Order")):
        y=448+i*60
        sel=i==0 and t>.59
        rect(d,(134,y-22,588,y+24),GOLD if sel else PALE,10)
        d.ellipse((151,y-8,167,y+8),outline=RED,width=3,fill=RED if sel else None)
        type_at(d,360,y,option,26,INK)

def features(t,seconds,mouth):
    group=active_group(2,t,seconds)
    title=("आसान भाषा में समझें","चित्रों वाले नोट्स","मॉक से तैयारी जाँचें")[group]
    im=background("notebook" if group==1 else "counter",t)
    panel(im,(65,214,655,301),CREAM,18)
    type_at(ImageDraw.Draw(im),360,255,title,43,RED)
    if group==0:
        delivery_example(im,t)
    elif group==1:
        lesson_notes(im,max(0,t-seconds*.39))
    else:
        mock_card(im,max(0,t-seconds*.57))
    actor(im,"golu",t,227,700,319,None,"chin",.59)
    actor(im,"bhaiya",t,484,649,374,mouth,"pointup",-.34)
    return im

def demo(t,seconds,mouth):
    im=background("study",t)
    panel(im,(76,205,644,326),CREAM,23)
    d=ImageDraw.Draw(im)
    type_at(d,360,254,"पहले फ्री डेमो देखें",47,RED)
    type_at(d,360,296,"postaledge.in",24,NAVY)
    demo_screen(im,t,x=81,y=352,width=558,height=343)
    actor(im,"golu",t,230,707,320,None,"chin",.59)
    actor(im,"bhaiya",t,483,663,358,mouth,"welcome",-.27)
    return im

def next_part(t,seconds,mouth):
    im=background("outside",t,.026)
    panel(im,(73,243,647,485),CREAM,25)
    d=ImageDraw.Draw(im)
    rect(d,(222,266,498,320),RED,13)
    type_at(d,360,293,"अगले पार्ट में",32,CREAM)
    type_at(d,360,382,"GDS से MTS",58,INK)
    type_at(d,360,440,"शुरुआत कहाँ से करें?",35,RED)
    actor(im,"golu",t,228,526,407,None,"chin",.62,"surprise")
    actor(im,"bhaiya",t,492,490,443,mouth,"pointup",-.38)
    return im

SHOTS=(study_problem,introduction,features,demo,next_part)

def frame(index,t,seconds,mouth):
    im=SHOTS[index](t,seconds,mouth)
    brand(im)
    captions(im,index,t,seconds)
    return im.convert("RGB")

def read_audio(path):
    proc=["ffmpeg","-v","error","-i",str(path),"-af","highpass=f=65","-ac","1","-ar",str(RATE),"-f","f32le","-"]
    data=np.frombuffer(subprocess.check_output(proc),dtype="<f4").copy()
    if not .7*RATE < len(data) < 12*RATE:
        raise RuntimeError(f"Approved dialogue duration is invalid: {path.name}")
    return data

def soundtrack(audio_dir,output):
    segments=[]
    mixed=[]
    for index,minimum in enumerate(PACING):
        dry=read_audio(audio_dir/f"line{index+1}.wav")
        rms=float(np.sqrt(np.mean(dry*dry)))
        peak=float(np.max(abs(dry)))
        dry*=min(.125/max(rms,.001),.82/max(peak,.001))
        data=np.concatenate((np.zeros(2800,dtype=np.float32),dry))
        frames=math.ceil(max(minimum,len(data)/RATE+.23)*FPS)
        spaced=np.pad(data,(0,frames*RATE//FPS-len(data))).astype("<f4")
        mouth=measure_mouth(spaced[::3],FPS,frames/FPS)
        mix=spaced.copy()
        if index in (1,2,3,4):
            n=round(.13*RATE)
            x=np.arange(n)/RATE
            mix[:n]+=.022*np.sin(2*np.pi*(186*x-115*x*x))*np.sin(np.pi*x/.13)**2
        mixed.append(mix)
        segments.append((index,frames,len(dry)/RATE,mouth))
    np.concatenate(mixed).astype("<f4").tofile(output)
    return segments

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--audio-dir",type=Path)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--qc",action="store_true")
    args=p.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    if args.qc:
        check=Image.new("RGB",(5*216,2*384))
        for i in range(5):
            for row,t in enumerate((.1,2.5)):
                check.paste(frame(i,t,PACING[i],(27,11,.4,.2)).resize((216,384)),(i*216,row*384))
        check.save(args.output,quality=88)
        return
    audio_path=args.output.with_suffix(".f32")
    segments=soundtrack(args.audio_dir,audio_path)
    print("Scene durations:",[(n+1,round(count/FPS,2),round(s,2)) for n,count,s,_ in segments],flush=True)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
         "-framerate",str(FPS),"-i","-","-f","f32le","-ar",str(RATE),"-ac","1","-i",str(audio_path),
         "-vf","scale=1080:1920:flags=lanczos","-c:v","libx264","-preset","fast","-crf","16",
         "-threads","4","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",str(args.output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        for index,count,sec,mouths in segments:
            for j in range(count):
                ff.stdin.write(frame(index,j/FPS,sec,mouths[j]).tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("The body video did not encode")
    audio_path.unlink()

if __name__=="__main__":
    main()
