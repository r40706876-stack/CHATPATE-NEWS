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
    type_line(d,mode,540,260,33,"#fff7eb")

def heading(im,top,bottom=None):
    panel(im,(103,284,977,441),RED)
    d=ImageDraw.Draw(im)
    type_line(d,top,540,361,59,CREAM,810)
    if bottom:
        type_line(d,bottom,540,408,31,"#f2cea1",805)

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
    panel(im,(105,475,975,919),CREAM)
    d=ImageDraw.Draw(im)
    type_line(d,"जॉइनिंग से कटऑफ तक",540,558,37,RED)
    start,end,y=214,875,710
    stop=665
    d.line((start,y,end,y),fill="#d9bea2",width=7)
    x=round(start+(stop-start)*ease((t-.55)/max(.8,duration*.40)))
    d.line((start,y,x,y),fill="#a83242",width=8)
    d.ellipse((x-12,y-12,x+12,y+12),fill=RED)
    type_line(d,"जॉइनिंग",213,790,32)
    type_line(d,"1 जनवरी 2027",stop,650,57,RED)
    if t>duration*.48:
        d.line((stop,y-46,stop,y+46),fill=RED,width=3)
        type_line(d,"एग्ज़ाम का दिन",838,791,27,"#7b6858")
        type_line(d,"सर्विस की गिनती यहाँ रुकती है",540,865,39,RED)

def save_dates(im,t,stage):
    heading(im,"अपनी जॉइनिंग डेट मिलाओ","नियमित GDS सर्विस · कटऑफ का उदाहरण")
    if stage==1:
        y=round(489+15*(1-ease(t/.31)))
        panel(im,(158,y,922,y+277),CREAM)
        d=ImageDraw.Draw(im)
        box(d,(188,y+26,892,y+92),RED,14)
        type_line(d,"GDS से MTS",540,y+72,40,CREAM)
        type_line(d,"1 जनवरी 2024",540,y+180,74,INK)
        type_line(d,"या पहले • 3 साल",540,y+247,36,RED)
    else:
        date_box(im,136,465,"GDS से MTS","1 जनवरी 2024","या पहले • 3 साल",1)
        date_box(im,566,465,"GDS से Postman","1 जनवरी 2022","या पहले • 5 साल",ease(t/.43))
    panel(im,(108,786,972,900),CREAM)
    d=ImageDraw.Draw(im)
    note="सेव करें • अगर सामान्य नियम जारी रहे" if stage==2 and t>3.8 else "अगर सामान्य नियम जारी रहे"
    type_line(d,note,540,833,30,RED)
    type_line(d,"2027 की अंतिम अधिसूचना मान्य होगी",540,876,32,INK)

@lru_cache(maxsize=12)
def proof_images(key):
    return tuple(Image.open(ASSETS/f"{key}-{part}.webp").convert("RGBA") for part in ("page","header","line"))

def proof(im,t,key,title,note):
    heading(im,title,note)
    page,header,line=proof_images(key)
    panel(im,(102,472,978,1464),CREAM)
    d=ImageDraw.Draw(im)
    d.line((143,1007,937,1007),fill="#d2b69a",width=2)
    phase=ease((t-.13)/.54)
    thumbnail=ImageOps.contain(page,(round(360-63*phase),448),Image.Resampling.LANCZOS)
    im.alpha_composite(thumbnail,(143,514))
    top=ImageOps.contain(header,(465,221),Image.Resampling.LANCZOS)
    im.alpha_composite(top,(480,538))
    d=ImageDraw.Draw(im)
    type_line(d,"आदेश की संबंधित लाइन",691,886,32,RED,448)
    zoom=ease((t-.03)/.45)
    crop=ImageOps.contain(line,(round(765+64*zoom),248),Image.Resampling.LANCZOS)
    xx=(W-crop.width)//2
    yy=round(1030+14*(1-zoom))
    im.alpha_composite(crop,(xx,yy))
    d=ImageDraw.Draw(im)
    box(d,(xx-5,yy-5,xx+crop.width+5,yy+crop.height+5),None,9,"#b57054",4)
    info="अंतिम फैसला 2027 की अधिसूचना से" if key=="draft27" else "GDS से Postman के लिए 4 साल की सेवा"
    type_line(d,info,540,1392,40,RED,809)

def question(im,t):
    heading(im,"Postman के लिए 4 साल हुए तो?","पिछले सालों के आदेश देखते हैं")
    y=round(493+13*(1-ease(t/.3)))
    panel(im,(198,y,882,y+385),CREAM)
    d=ImageDraw.Draw(im)
    type_line(d,"4 साल?",540,y+217,155,RED)
    type_line(d,"गोलू का सवाल",540,y+319,44,INK)

@lru_cache(maxsize=30)
def demo_still(f):
    return Image.open(f).convert("RGBA")

def lesson(im,t,dur,frames):
    heading(im,"HO, SO, BO को चित्रों से समझो","Postal Edge की असली डेमो क्लास")
    panel(im,(91,471,989,1228),CREAM)
    n=min(len(frames)-1,max(0,round(ease(t/max(.1,dur-.6))*(len(frames)-1))))
    photo=ImageOps.contain(demo_still(frames[n]),(850,703),Image.Resampling.LANCZOS)
    im.alpha_composite(photo,((W-photo.width)//2,493+(708-photo.height)//2))
    p=ease((t-dur*.50)/.48)
    if p>.05:
        y=round(1280+30*(1-p))
        panel(im,(119,y,961,y+145),RED)
        d=ImageDraw.Draw(im)
        type_line(d,"फ्री डेमो · postaledge.in",540,y+89,54,CREAM,799)

def envelope(im,t):
    heading(im,"अपने GDS साथी को भेजो","ताकि सर्विस की तारीख सही गिने")
    panel(im,(109,480,971,907),CREAM)
    p=ease(t/.92)
    x=round(173+267*p)
    y=round(574-34*math.sin(math.pi*p))
    d=ImageDraw.Draw(im)
    d.line((208,805,866,805),fill="#dcc2a5",width=5)
    d.line((208,805,round(208+658*p),805),fill=RED,width=5)
    box(d,(x,y,x+335,y+196),"#fcf3e5",20,RED,3)
    d.line((x+14,y+18,x+165,y+120,x+318,y+18),fill=RED,width=5,joint="curve")
    box(d,(x+206,y+127,x+301,y+154),RED,5)
    if p>.72:
        d.polygon(((811,674),(869,692),(811,710)),fill=RED)

def next_episode(im,t,answer):
    heading(im,"MTS या Postman?","EP 02 · कौन-सी नौकरी बेहतर है?")
    date_box(im,136,465,"MTS","ऑफिस","अंदर की ड्यूटी",1)
    date_box(im,566,465,"Postman","डिलीवरी","फील्ड की ड्यूटी",ease(t/.25) if answer else 1)
    if answer:
        panel(im,(142,786,938,920),CREAM)
        d=ImageDraw.Draw(im)
        type_line(d,"सैलरी और ड्यूटी",540,845,47,RED)
        type_line(d,"अगला एपिसोड • Follow Postal Edge",540,891,32,INK)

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
                brand(im,"GDS से MTS / Postman" if index<6 else "Postal Edge • Promotion 2027")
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
    (out/"chapters.json").write_text(json.dumps(dict(zip((r[1] for r in ROWS),offsets)),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
