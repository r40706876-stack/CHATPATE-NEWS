"""Assemble EP 01 from the approved takes, real order crops and real lesson footage."""
from bisect import bisect_right
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageFilter, ImageEnhance

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"promotion_2027_hook"))
from render import backdrop, box, font, label, cast, measure_mouth

ASSETS=HERE/"assets"
W,H,FPS,RATE=1080,1920,24,48000
CREAM,RED,INK,GOLD,PALE="#fff4e6","#772838","#342721","#ecc48e","#f1dfcb"
ROWS=json.loads((HERE/"dialogue.json").read_text())
# The narration is timed from the approved recordings. These floors reserve time to read key screens.
HOOK_SECONDS=139/30
PACE={0:1.16,1:1.24,2:1.22,3:1.15,4:1.25,5:1.25,6:1.23,7:1.23,8:1.16,9:1.24}
CAPTIONS=(
 ("अगर यही नियम रहे, तो कटऑफ 1 जनवरी 2027।","1 जनवरी 2024 वालों के तीन साल पूरे।","2 जनवरी वालों का एक दिन कम।"),
 ("1 जनवरी 2024 या पहले जॉइन किया?","तो MTS के तीन साल पूरे।"),
 ("Postman के पाँच साल?","1 जनवरी 2022 या पहले।","अपनी जॉइनिंग डेट कमेंट में लिखो।"),
 ("भैया, Postman के लिए मेरे चार साल हुए तो?",),
 ("तैयारी मत छोड़ो, गोलू।","2024 और 2026 में Postman के लिए","एक साल की छूट मिली थी।"),
 ("अब तीन साल का प्रस्ताव भी आया है।","पक्का फैसला 2027 की अधिसूचना से होगा।"),
 ("HO, SO, BO में फर्क समझना है?","Postal Edge की ये क्लास देखो।","पूरा डेमो वेबसाइट पर फ्री है।"),
 ("सेव कर लो।","उस GDS साथी को भेजो,","कहीं सर्विस गिनने में गलती न कर दे।"),
 ("भैया, MTS और Postman में बेहतर कौन है?",),
 ("अगले एपिसोड में दोनों की","सैलरी और ड्यूटी का फर्क बताएँगे!"),
)

def run(*args,**kw):
    return subprocess.run(args,check=True,**kw)

def ease(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def type_line(d,text,x,y,size,color=INK,limit=845,bold=True):
    parts=re.findall(r"[\u0900-\u097f]+|[^\u0900-\u097f]+",text)
    fonts=[font(size,bool(re.match("[\u0900-\u097f]",p)),bold) for p in parts]
    width=sum(d.textlength(p,font=f) for p,f in zip(parts,fonts))
    if width>limit and size>19:
        return type_line(d,text,x,y,size-2,color,limit,bold)
    x-=width/2
    for p,f in zip(parts,fonts):
        d.text((round(x),y),p,font=f,fill=color,anchor="ls")
        x+=d.textlength(p,font=f)

def panel(im,b,fill=CREAM):
    x,y,e,f=map(round,b)
    sh=Image.new("RGBA",(e-x+58,f-y+58))
    box(ImageDraw.Draw(sh),(23,18,e-x+23,f-y+18),(58,27,23,145),28)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(13)),(x-16,y-8))
    box(ImageDraw.Draw(im),(x,y,e,f),fill,27,"#dbc4a7",2)

def brand(im,mode):
    d=ImageDraw.Draw(im)
    box(d,(104,143,976,205),"#f6ebdd",14)
    label(d,"POSTAL EDGE",(250,185),31,RED)
    label(d,"postaledge.in",(826,185),28,"#5e4037")

def heading(im,top,bottom=None):
    d=ImageDraw.Draw(im)
    type_line(d,top,540,351,66,"#fff4e4",865)
    if bottom:
        type_line(d,bottom,540,407,32,"#ecd2ac",862)
    d.line((499,432,581,432),fill="#dcaa71",width=4)

def date_box(im,x,y,head,date,tag,alpha=1):
    y=round(y+26*(1-alpha))
    if alpha<.04:
        return
    panel(im,(x,y,x+378,y+288),CREAM)
    d=ImageDraw.Draw(im)
    box(d,(x+13,y+13,x+365,y+77),RED,15)
    type_line(d,head,x+189,y+57,35,CREAM,341)
    type_line(d,date,x+189,y+168,50,INK,350)
    type_line(d,tag,x+189,y+236,27,RED,350)

def cutoff(im,t,duration):
    heading(im,"एक दिन से क्या फर्क?","MTS का उदाहरण · अगर सामान्य नियम जारी रहे")
    panel(im,(97,477,983,924),"#fbecda")
    d=ImageDraw.Draw(im)
    box(d,(123,501,957,586),RED,15)
    type_line(d,"कटऑफ · 1 जनवरी 2027",540,560,48,CREAM)
    y=628
    type_line(d,"जॉइनिंग डेट",540,630,31,RED)
    box(d,(146,y+30,512,y+211),"#f3dec7",17)
    box(d,(567,y+30,933,y+211),"#f3dec7",17)
    type_line(d,"1 जनवरी 2024",329,y+110,45,INK,347)
    type_line(d,"3 साल पूरे",329,y+165,34,RED,347)
    focus=ease((t-duration*.68)/.24)
    if focus>.10:
        box(d,(567,y+30,933,y+211),RED,17)
        type_line(d,"2 जनवरी 2024",750,y+110,45,CREAM,347)
        if t>duration*.74:
            type_line(d,"3 साल पूरे होने में 1 दिन कम",750,y+164,34,"#f5cd98",347)
    else:
        type_line(d,"2 जनवरी 2024",750,y+110,45,INK,347)
    d.line((540,664,540,833),fill="#d0ab89",width=2)

def keep_preparing(im):
    heading(im,"तैयारी मत छोड़ो","4 साल की सर्विस वाले GDS साथियों के लिए")
    panel(im,(99,480,981,904),"#fbecda")
    d=ImageDraw.Draw(im)
    type_line(d,"मौके के लिए तैयार रहो",540,677,69,RED,819)
    type_line(d,"2027 की अधिसूचना का इंतज़ार है",540,774,37,INK,809)

def save_dates(im,t,stage,comment=False):
    heading(im,"अपनी जॉइनिंग डेट मिलाओ","नियमित GDS सर्विस · कटऑफ का उदाहरण")
    if stage==1:
        y=round(475+26*(1-ease(t/.34)))
        panel(im,(110,y,970,y+296),"#fbecda")
        d=ImageDraw.Draw(im)
        box(d,(134,y+25,946,y+102),RED,16)
        type_line(d,"GDS से MTS",540,y+80,48,CREAM)
        type_line(d,"1 जनवरी 2024",540,y+194,89,INK)
        type_line(d,"या पहले • 3 साल",540,y+249,38,RED)
    else:
        date_box(im,137,481,"GDS से MTS","1 जनवरी 2024","या पहले • 3 साल",1)
        date_box(im,565,481,"GDS से Postman","1 जनवरी 2022","या पहले • 5 साल",ease(t/.43))
    d=ImageDraw.Draw(im)
    box(d,(109,805,971,910),"#2f211e",16,"#aa7656",2)
    note="अगर सामान्य नियम जारी रहे"
    if comment:
        box(d,(260,820,303,846),None,7,"#f4c990",3)
        d.line(((270,845),(270,854),(281,845)),fill="#f4c990",width=3)
        type_line(d,"जॉइनिंग डेट कमेंट में लिखो",579,850,37,"#f4c990",520)
    else:
        type_line(d,note,540,848,31,"#f4c990")
    type_line(d,"2027 की अंतिम अधिसूचना मान्य होगी",540,889,33,CREAM)

@lru_cache(maxsize=12)
def proof_images(key):
    return tuple(Image.open(ASSETS/f"{key}-{part}.webp").convert("RGBA") for part in ("page","header","line"))

@lru_cache(maxsize=1)
def draft_plain():
    return Image.open(ASSETS/"draft27-line-plain.webp").convert("RGBA")

def proof(im,t,key,title,note):
    heading(im,title,note)
    _,header,line=proof_images(key)
    draft=key=="draft27"
    panel(im,(102,472,978,1460),"#f8eddf")
    d=ImageDraw.Draw(im)
    box(d,(144,520,936,594),"#ecdac2",11)
    source="मूल ड्राफ्ट · पृष्ठ 5 · खंड (b)" if draft else "मूल विभागीय दस्तावेज़ का अंश"
    type_line(d,source,540,570,37,RED,754)

    if draft:
        type_line(d,"W-17/40/2026-SPN-I-DOP",540,647,27,"#755242",812)
        max_height=661
        yy=676
    else:
        head=ImageOps.contain(header,(785,255),Image.Resampling.LANCZOS)
        im.alpha_composite(head,((W-head.width)//2,622))
        d=ImageDraw.Draw(im)
        type_line(d,"GDS से Postman • 4 साल",540,977,59,RED,821)
        max_height=212
        yy=1047

    p=ease((t-.03)/.36)
    width=round((750 if draft else 798)+20*p)
    if draft:
        wipe=ease((t-.18)/.26)
        if wipe<1:
            plain=draft_plain().copy()
            split=round(line.width*wipe)
            if split:
                plain.alpha_composite(line.crop((0,0,split,line.height)),(0,0))
            line=plain
    crop=ImageOps.contain(line,(width,max_height),Image.Resampling.LANCZOS)
    xx=(W-crop.width)//2
    yy+=round(9*(1-p))
    d=ImageDraw.Draw(im)
    box(d,(xx-11,yy-11,xx+crop.width+11,yy+crop.height+11),"#fffaf2",11,"#caa786",3)
    im.alpha_composite(crop,(xx,yy))
    info="अंतिम फैसला 2027 की अधिसूचना से" if draft else "यह छूट उसी भर्ती वर्ष के लिए थी"
    d=ImageDraw.Draw(im)
    type_line(d,info,540,1395,38,RED,807)
    
def question(im,t):
    heading(im,"Postman के लिए 4 साल हुए तो?","पिछले सालों के आदेश देखते हैं")
    y=round(482+18*(1-ease(t/.27)))
    panel(im,(178,y,902,y+417),CREAM)
    d=ImageDraw.Draw(im)
    d.arc((347,y+26,730,y+386),21,339,fill="#c79161",width=6)
    type_line(d,"4 साल?",540,y+248,154,RED)

@lru_cache(maxsize=30)
def demo_still(f):
    return Image.open(f).convert("RGBA")

def lesson(im,t,dur,frames):
    heading(im,"HO, SO, BO को चित्रों से समझो","Postal Edge की असली डेमो क्लास")
    panel(im,(72,469,1008,1250),"#212335")
    n=min(len(frames)-1,max(0,round(ease(t/max(.1,dur-.6))*(len(frames)-1))))
    photo=ImageOps.contain(demo_still(frames[n]),(892,715),Image.Resampling.LANCZOS)
    im.alpha_composite(photo,((W-photo.width)//2,500+(709-photo.height)//2))
    p=ease((t-dur*.49)/.48)
    if p>.05:
        y=round(1280+30*(1-p))
        panel(im,(119,y,961,y+145),"#fbecda")
        d=ImageDraw.Draw(im)
        type_line(d,"फ्री डेमो · postaledge.in",540,y+89,55,RED,799)

def envelope(im,t,share_at):
    heading(im,"सेव करो · साथी को भेजो","कहीं सर्विस गिनने में गलती न हो")
    panel(im,(107,488,973,909),"#f8e9d7")
    d=ImageDraw.Draw(im)
    sending=t>=share_at
    for i,(x,active,word) in enumerate(((154,not sending,"सेव करो"),(565,sending,"साथी को भेजो"))):
        bg=RED if active else "#f2dac1"
        ink=CREAM if active else RED
        box(d,(x,549,x+362,853),bg,26,"#dba882",2)
        cx=x+181
        cy=672-round(7*pulse_icon(t-(share_at if i else 0))) if active else 672
        if i==0:
            d.polygon(((cx-39,cy-56),(cx+39,cy-56),(cx+39,cy+48),
                       (cx,cy+24),(cx-39,cy+48)),fill=ink)
            if active:
                d.line((cx-15,cy-6,cx-3,cy+7,cx+17,cy-19),fill=RED,width=8,joint="curve")
        else:
            d.polygon(((cx-56,cy-22),(cx+58,cy-53),(cx+29,cy+52),
                       (cx+1,cy+17),(cx-17,cy+29),(cx-17,cy+4)),fill=ink)
            d.line((cx-17,cy+4,cx+39,cy-35),fill=bg,width=6)
        type_line(d,word,cx,811,44,ink,339)

def pulse_icon(t):
    return math.sin(math.pi*min(1,max(0,t/.28)))

def next_episode(im,t,answer):
    heading(im,"MTS या Postman?","EP 02 · कौन-सी नौकरी बेहतर है?")
    date_box(im,134,484,"MTS","ऑफिस","अंदर की ड्यूटी",1)
    date_box(im,568,484,"Postman","डिलीवरी","फील्ड की ड्यूटी",ease(t/.25) if answer else 1)
    if answer:
        d=ImageDraw.Draw(im)
        box(d,(121,811,959,919),"#2f211e",17,"#b0815e",2)
        type_line(d,"सैलरी और ड्यूटी",540,860,43,"#f4cca1")
        type_line(d,"EP 02 · शेयर करें · Follow Postal Edge",540,900,29,CREAM)

def caption(im,line):
    d=ImageDraw.Draw(im)
    box(d,(88,1518,992,1614),"#322421",20,"#88684b",2)
    type_line(d,line,540,1582,45,"#fff7ea",850)

def audio(path,limit=None,begin=0.):
    p=run("ffmpeg","-v","error","-i",str(path),"-ac","1","-ar",str(RATE),"-f","f32le","-",
          stdout=subprocess.PIPE).stdout
    wave_data=np.frombuffer(p,dtype="<f4")
    wave_data=wave_data[round(begin*RATE):round(limit*RATE) if limit is not None else None]
    active=np.flatnonzero(np.abs(wave_data)>.006)
    assert active.size,path
    return wave_data[max(0,active[0]-650):min(len(wave_data),active[-1]+1410)]

def pace(line,speed):
    if speed<=1.001:
        return line
    p=run("ffmpeg","-v","error","-f","f32le","-ar",str(RATE),"-ac","1","-i","-",
          "-af",f"atempo={speed:.6f}","-f","f32le","-",input=line.tobytes(),stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout,dtype="<f4")

def compact_pauses(line):
    # Cut the middle of verified quiet runs. Keep both speech edges and a short breath.
    window=RATE//100
    frames=line[:len(line)//window*window].reshape(-1,window)
    rms=np.sqrt(np.mean(frames**2,axis=1))
    quiet=rms<.0125
    changes=np.flatnonzero(np.diff(np.r_[False,quiet,False])).reshape(-1,2)
    clips=[]
    start=0
    for left,right in changes:
        if left==0 or right>=len(frames) or right-left<11:
            continue
        a,b=(left+3)*window,(right-4)*window
        clips.append(line[start:a])
        start=b
    clips.append(line[start:])
    return np.concatenate(clips)

def clarify_one_day(line):
    # Pause at the quiet point between the short question and its answer.
    hop=RATE//100
    blocks=line[:len(line)//hop*hop].reshape(-1,hop)
    rms=np.sqrt(np.mean(blocks**2,axis=1))
    mids=np.arange(round(len(rms)*.68),round(len(rms)*.79))
    quiet=mids[rms[mids]<.013]
    if not len(quiet):
        return line
    midpoint=round(len(rms)*.735)
    at=int(quiet[np.argmin(abs(quiet-midpoint))])*hop
    return np.concatenate((line[:at],np.zeros(round(.13*RATE),dtype=np.float32),line[at:]))

def prepare(root,out):
    sources={i:compact_pauses(audio(root/f"voice{i}.wav")) for i in PACE}
    target=44.0-HOOK_SECONDS
    lead=.024
    tails={i:(.09 if i in (1,2,4,5) else .047) for i in PACE}
    base=sum(len(v)/RATE/PACE[i] for i,v in sources.items())
    speech_budget=target-sum(lead+tail+.021 for tail in tails.values())
    pacing=max(.89,min(1.08,base/speech_budget))
    audio_frames=[]
    timings={}
    for i,speed in PACE.items():
        tail=tails[i]
        line=pace(sources[i],min(1.32,speed*pacing)).copy()
        if i==0:
            line=clarify_one_day(line)
        fade=min(len(line),round(.012*RATE))
        line[-fade:]*=np.linspace(1,0,fade,dtype=np.float32)
        count=math.ceil((lead+len(line)/RATE+tail)*FPS)
        n=round(count*RATE/FPS)
        offset=round(lead*RATE)
        clip=np.zeros(n,dtype=np.float32)
        gain=min(.81/max(.001,np.max(np.abs(line))),.107/max(.001,np.sqrt(np.mean(line**2))))
        clip[offset:offset+len(line)]=line*gain
        audio_frames.append(clip)
        timings[i]=(count,lead,lead+len(line)/RATE)
    mix=np.concatenate(audio_frames)
    with wave.open(str(out/"body.wav"),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        w.writeframes((room_tone(mix,timings)*32767).astype("<i2").tobytes())
    print("Body duration",len(mix)/RATE,"line frames",timings,flush=True)
    return timings,mix

def active_caption(index,t,start,end):
    lines=CAPTIONS[index]
    total=sum(len(x) for x in lines)
    bounds=([.43,.72,1.] if index==0 else [.29,.65,1.] if index==2 else [.22,.76,1.] if index==4 else [.16,.57,1.] if index==7 else np.cumsum([len(x) for x in lines])/total)
    n=np.searchsorted(bounds,max(0,(t-start)/max(.1,end-start)))
    return lines[min(n,len(lines)-1)]


@lru_cache(maxsize=8)
def grade_scene(name):
    bg=backdrop(ASSETS/f"{name}.webp")
    bg=ImageEnhance.Color(bg).enhance(.83)
    y=np.linspace(0,1,H,dtype=np.float32)[:,None]
    x=np.linspace(-1,1,W,dtype=np.float32)[None,:]
    top=(.36*np.exp(-((y-.188)/.22)**2)+.09*x*x+.08*y)
    veil=Image.new("RGBA",(W,H),(37,24,26))
    veil.putalpha(Image.fromarray(np.uint8(255*np.clip(top,0,.70))))
    bg.alpha_composite(veil)
    return bg

def room_for_scene(scene):
    return {"cutoff":"counter","mts":"study","postman":"study","question":"counter",
            "orders":"notebook","draft":"notebook","demo":"study","share":"outside",
            "next_q":"outside","next_a":"outside"}[scene]

def moving_room(scene,t,duration):
    bg=grade_scene(room_for_scene(scene))
    p=ease(t/duration)
    zoom=1.035+.023*p
    cw,ch=round(W/zoom),round(H/zoom)
    ax=round((W-cw)*(.33+.27*p))
    ay=round((H-ch)*(.56-.10*p))
    return bg.crop((ax,ay,ax+cw,ay+ch)).resize((W,H),Image.Resampling.BILINEAR)

def room_tone(mix,timings):
    # A short cue on section changes, with a quiet tonal bed ducked under speech.
    bed=np.zeros(len(mix),dtype=np.float32)
    t=np.arange(len(mix),dtype=np.float32)/RATE
    fade=np.minimum(1,np.minimum(t/.62,(len(mix)/RATE-t)/.52))
    bed+=(.0028*np.sin(math.tau*110*t)+.0016*np.sin(math.tau*164.8*t))*fade
    begin=0
    rng=np.random.default_rng(17)
    for i,(count,start,end) in timings.items():
        a=round(begin+start*RATE)
        b=round(begin+end*RATE)
        bed[a:b]*=.40
        if i in (0,1,3,4,6,8):
            L=round(.31*RATE)
            x=np.arange(L,dtype=np.float32)/RATE
            tone=(.021*np.sin(math.tau*(175*x+70*x*x))+.012*np.sin(math.tau*263*x))*np.sin(math.pi*x/.31)**2
            bed[begin:begin+L]+=tone
        if i in (4,5):
            starts=(begin+round(count*RATE/FPS*.22),begin+round(count*RATE/FPS*.5944)) if i==4 else (begin,)
            for edge in starts:
                L=round(.185*RATE)
                phase=np.linspace(0,math.pi,L)
                noise=np.convolve(rng.normal(0,1,L),[.25,.28,.22,.15,.10],mode="same")
                bed[edge:edge+L]+=.015*noise*np.sin(phase)**1.7
        begin+=round(count*RATE/FPS)
    return np.clip(mix+bed,-.96,.96)

def main():
    root,out,demo,brand_asset=map(Path,sys.argv[1:5])
    out.mkdir(parents=True,exist_ok=True)
    frames_dir=out/"demo-frames"
    frames_dir.mkdir(exist_ok=True)
    run("ffmpeg","-y","-v","error","-ss","37.7","-i",str(demo),"-t","4.25",
        "-vf","crop=620:490:50:218,fps=18",str(frames_dir/"frame-%04d.jpg"))
    frames=sorted(frames_dir.glob("frame-*.jpg"))
    assert len(frames)>=75,"Real lesson excerpt not available"
    timers,mix=prepare(root,out)
    mouth=measure_mouth(mix[::3],FPS,len(mix)/RATE)
    cmd=("ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r",str(FPS),"-i","pipe:0",
         "-i",str(out/"body.wav"),"-vf","fps=30","-c:v","libx264","-preset","veryfast","-crf","18",
         "-pix_fmt","yuv420p","-threads","4","-c:a","aac","-ar","48000","-ac","1","-b:a","160k",str(out/"body.mp4"))
    count=0
    offsets={}
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as video:
        for index,(total,start,end) in timers.items():
            role,scene,_=ROWS[index]
            offsets[scene]=round(count/FPS+HOOK_SECONDS,3)
            print("Drawing",scene,total,"frames",flush=True)
            dur=total/FPS
            for i in range(total):
                t=i/FPS
                im=moving_room(scene,t,dur)
                brand(im,"GDS से MTS / Postman" if index<6 else "Postal Edge • Promotion 2027")
                if scene=="cutoff":
                    cutoff(im,t,dur)
                elif scene in ("mts","postman"):
                    save_dates(im,t,index,index==2 and t>=start+.65*(end-start))
                elif scene=="question":
                    question(im,t)
                elif scene=="orders":
                    intro=dur*.22
                    half=intro+(dur-intro)*.48
                    if t<intro:
                        keep_preparing(im)
                    elif t<half:
                        proof(im,t-intro,"order24","2024 • एक साल की छूट","डाक विभाग · पश्चिम बंगाल सर्कल")
                    else:
                        proof(im,t-half,"order26","2026 • एक साल की छूट","डाक निदेशालय · 11 जून 2026")
                elif scene=="draft":
                    proof(im,t,"draft27","Postman • 3 साल प्रस्तावित","20 नवंबर 2026 का ड्राफ्ट")
                elif scene=="demo":
                    lesson(im,t,dur,frames)
                elif scene=="share":
                    envelope(im,t,start+.16*(end-start))
                else:
                    next_episode(im,t,scene=="next_a")
                if scene not in ("orders","draft","demo") or (scene=="orders" and t<dur*.22):
                    talk=mouth[min(count,len(mouth)-1)]
                    cast_layer=Image.new("RGBA",(W,H))
                    duo=scene in ("cutoff","question","orders","next_q","next_a")
                    if role=="golu":
                        cast(cast_layer,True,t+3.7,talk,(0.,3.7+start),0.,3.7+end,1.7)
                        cast(cast_layer,False,t+3.7,None,(20.,3.55),0.,0.,1.7)
                    elif duo:
                        cast(cast_layer,True,t+3.7,None,(0.,3.55),0.,0.,1.7)
                        cast(cast_layer,False,t+3.7,talk,(3.7+start,3.55),3.7+end,0.,1.7)
                    else:
                        cast(cast_layer,False,t,talk,(start,20.),end,0.,1.7)
                    clip=cast_layer.crop((0,770,W,1508))
                    scale=.84 if duo else .88
                    size=(round(W*scale),round(738*scale))
                    clip=clip.resize(size,Image.Resampling.BILINEAR)
                    at=((W-size[0])//2,909 if duo else 872)
                    im.alpha_composite(clip,at)
                caption(im,active_caption(index,t,start,end))
                if i==total//2:
                    im.resize((270,480),Image.Resampling.LANCZOS).convert("RGB").save(out/f"qc-{index:02d}.jpg",quality=90)
                video.stdin.write(im.convert("RGB").tobytes())
                count+=1
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Body encode failed")
    (out/"chapters.json").write_text(json.dumps(offsets,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
