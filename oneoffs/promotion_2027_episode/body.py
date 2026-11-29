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
from PIL import Image, ImageDraw, ImageOps, ImageFilter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"promotion_2027_hook"))
from render import backdrop, box, font, label, cast, measure_mouth

ASSETS=HERE/"assets"
W,H,FPS,RATE=1080,1920,24,48000
CREAM,RED,INK,GOLD,PALE="#fff4e6","#772838","#342721","#ecc48e","#f1dfcb"
ROWS=json.loads((HERE/"dialogue.json").read_text())
# The narration is timed from the approved recordings. These floors reserve time to read key screens.
FLOORS=(5.3,4.4,5.5,2.05,5.0,5.4,6.6,3.6,2.5,3.3)
CAPTIONS=(
 ("गोलू, अगर यही नियम रहे,","तो सर्विस 1 जनवरी 2027 तक गिनी जाएगी।","एग्ज़ाम वाले दिन तक नहीं।"),
 ("1 जनवरी 2024 या पहले जॉइन किया?","तो MTS के तीन साल पूरे।"),
 ("Postman के पाँच साल के लिए,","1 जनवरी 2022 या उससे पहले।","इसे सेव कर लो।"),
 ("भैया, Postman के लिए मेरे चार साल हुए तो?",),
 ("2024 और 2026 में Postman के लिए","एक साल की छूट मिली थी।"),
 ("अब ड्राफ्ट में तीन साल का प्रस्ताव है।","फैसला 2027 के नोटिफिकेशन से होगा।","तब तक तैयारी शुरू रखो।"),
 ("HO, SO, BO में फर्क समझना है?","Postal Edge की ये क्लास देखो।","पूरा डेमो वेबसाइट पर फ्री है।"),
 ("अपने GDS साथी को भी भेजो,","कहीं वो सर्विस गिनने में गलती न कर दे!"),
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
    box(d,(104,145,976,209),CREAM,14)
    label(d,"POSTAL EDGE",(259,189),31,RED)
    label(d,"postaledge.in",(826,188),28,"#5e4037")
    type_line(d,mode,540,291,33,"#fff7eb")

def heading(im,top,bottom=None):
    panel(im,(103,330,977,528),RED)
    d=ImageDraw.Draw(im)
    type_line(d,top,540,422,62,CREAM,810)
    if bottom:
        type_line(d,bottom,540,481,31,"#f2cea1",805)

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
    heading(im,"सर्विस कब तक गिनेगी?","अगर सामान्य नियम जारी रहे")
    panel(im,(105,579,975,1061),CREAM)
    d=ImageDraw.Draw(im)
    type_line(d,"जॉइनिंग से कटऑफ तक",540,664,37,RED)
    start,end,y=191,881,848
    stop=692
    d.line((start,y,end,y),fill="#d9bea2",width=7)
    x=round(start+(stop-start)*ease((t-.55)/max(.8,duration*.40)))
    d.line((start,y,x,y),fill="#a83242",width=8)
    d.ellipse((x-12,y-12,x+12,y+12),fill=RED)
    type_line(d,"जॉइनिंग",208,927,32)
    type_line(d,"1 जनवरी 2027",stop,792,48,RED)
    if t>duration*.48:
        d.line((stop,y-44,stop,y+43),fill=RED,width=3)
        type_line(d,"एग्ज़ाम का दिन",840,929,27,"#7b6858")
        type_line(d,"सर्विस की गिनती यहाँ रुकती है",540,1014,32,RED)

def save_dates(im,t,stage):
    heading(im,"अपनी जॉइनिंग डेट मिलाओ","नियमित GDS सर्विस · अनुमानित कटऑफ 1 जनवरी 2027")
    date_box(im,121,584,"GDS → MTS","1 जनवरी 2024","या पहले • 3 साल",ease(t/.36) if stage==1 else 1)
    date_box(im,582,584,"GDS → Postman","1 जनवरी 2022","या पहले • 5 साल",ease(t/.43) if stage==2 else 0)
    panel(im,(107,910,973,1049),CREAM)
    d=ImageDraw.Draw(im)
    type_line(d,"अगर सामान्य नियम जारी रहे",540,964,31,RED)
    type_line(d,"2027 की अंतिम अधिसूचना मान्य होगी",540,1011,31,INK)
    if stage==2 and t>.9:
        box(d,(337,1082,743,1146),RED,17)
        type_line(d,"सेव करें",540,1124,33,CREAM)

@lru_cache(maxsize=12)
def proof_images(key):
    return tuple(Image.open(ASSETS/f"{key}-{part}.webp").convert("RGBA") for part in ("page","header","line"))

def proof(im,t,key,title,note):
    heading(im,title,note)
    page,header,line=proof_images(key)
    shift=(1-ease(t/.28))*27
    panel(im,(111,566,969,1168),CREAM)
    thumbnail=ImageOps.contain(page,(230,420),Image.Resampling.LANCZOS)
    im.alpha_composite(thumbnail,(round(145-shift),609))
    top=ImageOps.contain(header,(546,232),Image.Resampling.LANCZOS)
    im.alpha_composite(top,(round(385+shift),615))
    crop=ImageOps.contain(line,(560,174),Image.Resampling.LANCZOS)
    xx=round(377+shift)
    im.alpha_composite(crop,(xx,844))
    d=ImageDraw.Draw(im)
    box(d,(xx-3,841,xx+crop.width+3,847+crop.height),None,8,"#bc7750",4)
    if key=="draft27":
        type_line(d,"अंतिम फैसला 2027 की अधिसूचना से",540,1125,29,RED)
    else:
        type_line(d,"GDS से Postman के लिए 4 साल की सेवा",540,1125,29,RED)

def question(im,t):
    heading(im,"Postman के लिए 4 साल हुए तो?","पहले पिछले सालों के आदेश देखो")
    panel(im,(220,615,860,961),CREAM)
    d=ImageDraw.Draw(im)
    type_line(d,"4 साल?",540,795,118,RED)
    type_line(d,"गोलू का सवाल",540,900,36,INK)

@lru_cache(maxsize=30)
def demo_still(f):
    return Image.open(f).convert("RGBA")

def lesson(im,t,dur,frames):
    heading(im,"HO, SO, BO को चित्रों से समझो","Postal Edge की असली डेमो क्लास")
    panel(im,(107,561,973,1260),CREAM)
    n=min(len(frames)-1,max(0,round(ease(t/max(.1,dur-.6))*(len(frames)-1))))
    photo=ImageOps.contain(demo_still(frames[n]),(824,638),Image.Resampling.LANCZOS)
    im.alpha_composite(photo,((W-photo.width)//2,580))
    if t>dur*.61:
        d=ImageDraw.Draw(im)
        box(d,(244,1275,836,1350),RED,19)
        type_line(d,"फ्री डेमो · postaledge.in",540,1326,40,CREAM,563)

def envelope(im,t):
    heading(im,"अपने GDS साथी को भेजो","ताकि सर्विस की तारीख सही गिने")
    x=round(190+208*ease(t/.9))
    y=round(763-39*math.sin(math.pi*ease(t/.9)))
    d=ImageDraw.Draw(im)
    box(d,(x,y,x+310,y+185),CREAM,20,"#c19368",3)
    d.line((x+12,y+17,x+154,y+111,x+298,y+17),fill=RED,width=5,joint="curve")
    box(d,(x+190,y+121,x+277,y+149),RED,5)
    d.line((x+343,y+78,x+469,y+78),fill=GOLD,width=9)
    d.polygon(((x+443,y+56),(x+476,y+78),(x+443,y+101)),fill=GOLD)

def next_episode(im,t,answer):
    heading(im,"MTS या Postman?","EP 02 · कौन-सी नौकरी बेहतर है?")
    date_box(im,125,603,"MTS","ऑफिस","अंदर की ड्यूटी",1)
    date_box(im,578,603,"Postman","डिलीवरी","फील्ड की ड्यूटी",ease(t/.25) if answer else 1)
    if answer:
        panel(im,(143,935,937,1090),CREAM)
        d=ImageDraw.Draw(im)
        type_line(d,"सैलरी और ड्यूटी",540,1005,45,RED)
        type_line(d,"अगला एपिसोड • Follow Postal Edge",540,1054,32,INK)

def caption(im,line):
    d=ImageDraw.Draw(im)
    box(d,(88,1518,992,1614),"#322421",20,"#88684b",2)
    type_line(d,line,540,1582,45,"#fff7ea",850)

def audio(path):
    p=run("ffmpeg","-v","error","-i",str(path),"-ac","1","-ar",str(RATE),"-f","f32le","-",
          stdout=subprocess.PIPE).stdout
    wave_data=np.frombuffer(p,dtype="<f4")
    active=np.flatnonzero(np.abs(wave_data)>.006)
    assert active.size,path
    return wave_data[max(0,active[0]-650):min(len(wave_data),active[-1]+1410)]

def pace(line,speed):
    if speed<=1.001:
        return line
    p=run("ffmpeg","-v","error","-f","f32le","-ar",str(RATE),"-ac","1","-i","-",
          "-af",f"atempo={speed:.6f}","-f","f32le","-",input=line.tobytes(),stdout=subprocess.PIPE)
    return np.frombuffer(p.stdout,dtype="<f4")

def prepare(root,out):
    raw=[audio(root/f"voice{i}.wav") for i in range(len(ROWS))]
    # Leave a tail to look at the last save card; cap overall feed timing without abrupt audio cuts.
    tails=(.10,.10,1.25,.13,.16,.17,.17,.11,.11,.20)
    speed=1.0
    predict=lambda p:sum(max(f,len(x)/RATE/p+tail+.09) for f,x,tail in zip(FLOORS,raw,tails))
    while predict(speed)>49.4 and speed<1.28:
        speed+=.025
    raw=[pace(x,speed) for x in raw]
    audio_frames=[]
    timings=[]
    for i,(line,floor,tail) in enumerate(zip(raw,FLOORS,tails)):
        voice_start=.078
        count=math.ceil(max(floor,voice_start+len(line)/RATE+tail)*FPS)
        n=round(count*RATE/FPS)
        start=round(voice_start*RATE)
        clip=np.zeros(n,dtype=np.float32)
        gain=min(.81/max(.001,np.max(np.abs(line))),.107/max(.001,np.sqrt(np.mean(line**2))))
        clip[start:start+len(line)]=line*gain
        audio_frames.append(clip)
        timings.append((count,voice_start,voice_start+len(line)/RATE))
    mix=np.concatenate(audio_frames)
    with wave.open(str(out/"body.wav"),"wb") as w:
        w.setparams((1,2,RATE,0,"NONE","not compressed"))
        w.writeframes((np.clip(mix,-.96,.96)*32767).astype("<i2").tobytes())
    print("Body duration",len(mix)/RATE,"tempos",speed,"line frames",timings,flush=True)
    return timings,mix

def active_caption(index,t,start,end):
    lines=CAPTIONS[index]
    total=sum(len(x) for x in lines)
    bounds=np.cumsum([len(x) for x in lines])/total
    n=np.searchsorted(bounds,max(0,(t-start)/max(.1,end-start)))
    return lines[min(n,len(lines)-1)]

def main():
    root,out,demo,brand_asset=map(Path,sys.argv[1:5])
    out.mkdir(parents=True,exist_ok=True)
    frames_dir=out/"demo-frames"
    frames_dir.mkdir(exist_ok=True)
    run("ffmpeg","-y","-v","error","-ss","35.6","-i",str(demo),"-t","6.30",
        "-vf","crop=620:490:50:218,fps=18",str(frames_dir/"frame-%04d.jpg"))
    frames=sorted(frames_dir.glob("frame-*.jpg"))
    assert len(frames)>=75,"Real lesson excerpt not available"
    timers,mix=prepare(root,out)
    mouth=measure_mouth(mix[::3],FPS,len(mix)/RATE)
    bg=backdrop(brand_asset)
    cmd=("ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r",str(FPS),"-i","pipe:0",
         "-i",str(out/"body.wav"),"-vf","fps=30","-c:v","libx264","-preset","veryfast","-crf","18",
         "-pix_fmt","yuv420p","-threads","4","-c:a","aac","-ar","48000","-ac","1","-b:a","160k",str(out/"body.mp4"))
    count=0
    offsets=[]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as video:
        for index,(total,start,end) in enumerate(timers):
            offsets.append(round(count/FPS+5,3))
            role,scene,_=ROWS[index]
            print("Drawing",scene,total,"frames",flush=True)
            dur=total/FPS
            for i in range(total):
                t=i/FPS
                im=bg.copy()
                brand(im,"GDS → MTS / Postman" if index<6 else "Postal Edge • Promotion 2027")
                if scene=="cutoff":
                    cutoff(im,t,dur)
                elif scene in ("mts","postman"):
                    save_dates(im,t,index)
                elif scene=="question":
                    question(im,t)
                elif scene=="orders":
                    half=dur*.48
                    if t<half:
                        proof(im,t,"order24","2024 • एक साल की छूट","डाक विभाग · पश्चिम बंगाल सर्कल")
                    else:
                        proof(im,t-half,"order26","2026 • एक साल की छूट","डाक निदेशालय · 11 जून 2026")
                elif scene=="draft":
                    proof(im,t,"draft27","Postman • 3 साल प्रस्तावित","20 नवंबर 2026 का ड्राफ्ट")
                elif scene=="demo":
                    lesson(im,t,dur,frames)
                elif scene=="share":
                    envelope(im,t)
                else:
                    next_episode(im,t,scene=="next_a")
                if scene not in ("orders","draft","demo"):
                    talk=mouth[min(count,len(mouth)-1)]
                    cast_layer=Image.new("RGBA",(W,H))
                    duo=scene in ("cutoff","question","next_q","next_a")
                    if role=="golu":
                        cast(cast_layer,True,t+3.7,talk,(0.,3.7+start),0.,3.7+end,1.7)
                        cast(cast_layer,False,t+3.7,None,(20.,3.55),0.,0.,1.7)
                    elif duo:
                        cast(cast_layer,True,t+3.7,None,(0.,3.55),0.,0.,1.7)
                        cast(cast_layer,False,t+3.7,talk,(3.7+start,3.55),3.7+end,0.,1.7)
                    else:
                        cast(cast_layer,False,t,talk,(start,20.),end,0.,1.7)
                    clip=cast_layer.crop((0,770,W,1508))
                    compact=scene in ("mts","postman")
                    size=(round(W*(.49 if compact else .55)),round(738*(.49 if compact else .55)))
                    clip=clip.resize(size,Image.Resampling.BILINEAR)
                    at=((W-size[0])//2,1151 if compact else 1095)
                    im.alpha_composite(clip,at)
                caption(im,active_caption(index,t,start,end))
                if i==total//2:
                    im.resize((270,480),Image.Resampling.LANCZOS).convert("RGB").save(out/f"qc-{index:02d}.jpg",quality=90)
                video.stdin.write(im.convert("RGB").tobytes())
                count+=1
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Body encode failed")
    (out/"chapters.json").write_text(json.dumps(dict(zip((r[1] for r in ROWS),offsets)),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
