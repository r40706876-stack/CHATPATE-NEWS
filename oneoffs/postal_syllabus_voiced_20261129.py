from functools import lru_cache
from pathlib import Path
import base64
import io
import math
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy.signal import resample_poly

from postal_edge_lip_shapes import CLOSED, measure_mouth
from postal_edge_puppet import puppet

WIDTH, HEIGHT, FPS, FRAMES = 1080, 1920, 30, 192
LEFT, RIGHT = 72, 928
RED, WINE, INK, GREEN = "#A60927", "#793848", "#302121", "#20402D"
PAPER, EDGE, GOLD = "#FFFAF5", "#EACDCA", "#FBE28E"
MINT, ROSE = "#E8F3DE", "#F9DFD9"
OUT = Path("syllabus_output")
OUT.mkdir(exist_ok=True)
AUDIO = Path("speech/Postal_Edge_Bhaiya_Dialogue_6_4s.wav")
SAMPLERATE, samples = wavfile.read(AUDIO)
assert samples.ndim == 1 and len(samples) == round(SAMPLERATE * FRAMES / FPS)
factor = math.gcd(16000,SAMPLERATE)
wave = samples.astype(np.float64)/32768.
mouths = measure_mouth(resample_poly(wave,16000//factor,SAMPLERATE//factor),FPS,FRAMES/FPS)
assert len(mouths)==FRAMES and (mouths[:,1]>3).sum()>18
assert not np.any(samples[:round(.34*SAMPLERATE)]) and not np.any(samples[round(4.64*SAMPLERATE):])

@lru_cache(None)
def font(size,hindi=False):
    family = "NotoSansDevanagari" if hindi else "NotoSans"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/noto/{family}-Bold.ttf",size)

def label(img,xy,content,size,color=INK,align="l"):
    import re
    draw=ImageDraw.Draw(img)
    parts=re.findall(r"[\u0900-\u097f]+|[^\u0900-\u097f]+",content)
    runs=[(part,font(size,"\u0900"<=part[0]<="\u097f")) for part in parts]
    if len(runs)==1:
        draw.text(xy,content,font=runs[0][1],fill=color,anchor=align+"m")
        return
    bounds=[face.getbbox(part,anchor="ls") for part,face in runs]
    widths=[face.getlength(part) for part,face in runs]
    x,y=xy
    x -= sum(widths)*{"l":0,"m":.5,"r":1}[align]
    baseline=y-(min(b[1] for b in bounds)+max(b[3] for b in bounds))/2
    for (part,face),width in zip(runs,widths):
        draw.text((x,baseline),part,font=face,fill=color,anchor="ls")
        x+=width

def box(img,coords,radius,color,outline=None,width=1):
    ImageDraw.Draw(img).rounded_rectangle(coords,radius=radius,fill=color,outline=outline,width=width)

def ease(t):
    return (1-math.cos(math.pi*min(max(t,0),1)))/2

def pulse(frame,start,rise,hold,fall):
    return ease((frame-start)/rise)*ease((start+rise+hold+fall-frame)/fall)

def bg():
    top=np.array([253,247,235]); bottom=np.array([247,220,216])
    f=np.linspace(0,1,HEIGHT)[:,None,None]
    img=Image.fromarray(np.broadcast_to(top+f*(bottom-top),(HEIGHT,WIDTH,3)).round().astype(np.uint8))
    draw=ImageDraw.Draw(img)
    draw.rectangle((0,0,WIDTH,17),fill=RED)
    draw.rectangle((0,HEIGHT-18,WIDTH,HEIGHT),fill=RED)
    label(img,(500,180),"GDS TO MTS / POSTMAN 2027",35,WINE,"m")
    box(img,(LEFT,221,RIGHT,315),27,RED)
    return img

BACKGROUND=bg()

def rows(img,top,title,marks,entries,color,tint):
    header,row=60,62
    box(img,(LEFT,top,RIGHT,top+header+row*len(entries)+4),24,PAPER,EDGE,2)
    box(img,(LEFT+1,top+1,RIGHT-1,top+header),23,tint)
    draw=ImageDraw.Draw(img)
    draw.rectangle((LEFT+1,top+37,RIGHT-1,top+header),fill=tint)
    label(img,(LEFT+29,top+30),title,43,color)
    label(img,(RIGHT-28,top+30),marks,38,color,"r")
    for index,(name,score) in enumerate(entries):
        y=top+header+index*row
        if index:
            draw.line((LEFT+28,y,RIGHT-28,y),fill=EDGE,width=1)
        if score=="46":
            box(img,(RIGHT-94,y+7,RIGHT-24,y+55),13,GOLD)
        label(img,(LEFT+28,y+31),name,37 if len(name)<=31 else 35)
        label(img,(RIGHT-59,y+31),score,42,color,"m")

def data_card():
    img=BACKGROUND.copy()
    rows(img,753,"MTS","100 अंक",[
        ("PO Guide Part I","46"),("Postal Manual Vol. V (Definitions)","14"),
        ("गणित","20"),("सामान्य ज्ञान (GK–GS)","20"),
    ],GREEN,MINT)
    rows(img,1077,"Postman","अतिरिक्त 50 अंक",[
        ("PO Guide Part I","10"),("Postal Manual Vol. VI","20"),("Postal Manual Vol. VII","20"),
    ],RED,ROSE)
    label(img,(LEFT+8,1369),"Postman कुल",36)
    label(img,(RIGHT-8,1369),"150 अंक",44,RED,"r")
    ImageDraw.Draw(img).line((LEFT+8,1401,RIGHT-8,1401),fill=EDGE,width=2)
    label(img,(LEFT+8,1430),"Local Language + DEST",34)
    label(img,(RIGHT-8,1430),"अर्हकारी",34,GREEN,"r")
    box(img,(LEFT,1478,RIGHT,1564),24,RED)
    draw=ImageDraw.Draw(img)
    draw.line([(107,1538),(107,1502),(132,1502),(132,1538),(120,1529),(107,1538)],fill=GOLD,width=4,joint="curve")
    label(img,(157,1522),"सेव करें  •  GDS साथियों को भेजें",40,"#FFFFFF")
    label(img,(RIGHT-6,1610),"postaledge.in",34,WINE,"r")
    return img

DATA=data_card()

def office(width,height):
    img=Image.new("RGB",(width,height),"#F8E8D9")
    draw=ImageDraw.Draw(img)
    draw.rectangle((0,int(height*.76),width,height),fill="#F0CFC2")
    box(img,(24,24,width-24,height-40),33,"#FFEFE1","#E8BEAE",2)
    for x in (95,width-217):
        box(img,(x,103,x+120,246),15,"#E7CED0","#E5B3AC",4)
        draw.line((x+60,105,x+60,244),fill="#E5B3AC",width=5)
        draw.line((x,171,x+120,171),fill="#E5B3AC",width=5)
    box(img,(285,44,width-285,95),13,"#B84250")
    label(img,(width//2,71),"भारतीय डाक  •  India Post",25,"#FFF1DE","m")
    return img

STAGE=office(852,397)
END_STAGE=office(852,540)

def paint_panel(img,panel,position):
    mask=Image.new("L",panel.size)
    box(mask,(0,0,panel.width-1,panel.height-1),25,255)
    img.paste(panel,position,mask)

def actor(img,golu,index,x,y,scale,gesture,action,shape=None):
    time=index/FPS
    mood="happy" if action>.27 else "rest"
    sprite=puppet(golu,time,0,.57 if golu else -.57,shape,mood,
                  (action,gesture),.58 if golu else -.58,0,0)
    size=(round(sprite.width*scale),round(sprite.height*scale))
    sprite=sprite.resize(size,Image.Resampling.LANCZOS)
    img.paste(sprite,(round(x),round(y)),sprite)

def stage(index):
    panel=STAGE.copy()
    if index<15:
        caption,value="PO Guide Part I","46 अंक?"
    elif index<65:
        caption,value="PO Guide Part I","46 अंक"
    elif index<89:
        caption,value="Postman","+50 अंक"
    else:
        caption,value="Postman कुल","150 अंक"
    box(panel,(211,127,641,282),31,"#E4C3A8")
    box(panel,(211,120,641,275),31,"#FFF8E9","#DEA779",3)
    label(panel,(426,158),caption,35,"#60372E","m")
    label(panel,(426,222),value,61,GREEN if index>=89 else RED,"m")
    draw=ImageDraw.Draw(panel)
    for x,y,strength,side in (
        (627,200,pulse(index,18,4,4,11),-1),
        (225,211,pulse(index,66,4,4,11),1),
    ):
        if strength:
            radius=10+round((1-strength)*12)
            tone=tuple(round(a+(b-a)*strength) for a,b in zip((255,248,233),(221,111,19)))
            draw.ellipse((x-radius,y-radius,x+radius,y+radius),outline=tone,width=4)
            draw.ellipse((x-4,y-4,x+4,y+4),fill=tone)
            for offset in (-1,1):
                draw.line((x+side*15,y+offset*13,x+side*23,y+offset*19),fill=tone,width=3)

    movement=math.sin(index*math.tau/58)
    p=pulse(index,13,8,27,10)
    g=pulse(index,61,8,12,9)
    speaking=tuple(mouths[index]) if mouths[index,1]>=3 else None
    actor(panel,True,index,-13+g*9,67-movement*3-g*8,.65,
          "pointright" if g>.1 else "open",.12+.83*g)
    actor(panel,False,index,637-p*7,36+movement*3-p*7,.72,
          "pointleft" if p>.1 else "open",.12+.83*p,speaking)
    return panel

def main(index):
    img=DATA.copy()
    if index<15:
        title="PO Guide Part I से 46 अंक?"
    elif index<65:
        title="MTS में PO Guide Part I से 46 अंक"
    elif index<89:
        title="Postman के लिए अतिरिक्त 50 अंक"
    else:
        title="MTS और Postman का अंक-विभाजन"
    label(img,(500,269),title,49,"#FFFFFF","m")
    if 15<=index<65:
        strength=pulse(index,18,4,5,18)
        color=tuple(round(a+(b-a)*strength) for a,b in zip((255,250,245),(255,239,181)))
        ImageDraw.Draw(img).rectangle((LEFT+2,814,RIGHT-2,874),fill=color)
        box(img,(RIGHT-94,820,RIGHT-24,868),13,GOLD)
        label(img,(LEFT+28,844),"PO Guide Part I",37)
        label(img,(RIGHT-59,844),"46",42+round(strength*8),GREEN,"m")
    elif 65<=index<89:
        strength=pulse(index,65,5,6,12)
        tint=tuple(round(a+(b-a)*strength) for a,b in zip((249,223,217),(255,218,118)))
        box(img,(RIGHT-306,1083,RIGHT-15,1132),13,tint)
        label(img,(RIGHT-28,1107),"अतिरिक्त 50 अंक",38+round(strength*4),RED,"r")
    elif 88<=index<133:
        strength=pulse(index,88,5,25,13)
        if strength:
            color=tuple(round(a+(b-a)*strength) for a,b in zip((166,9,39),(135,15,28)))
            box(img,(LEFT,1478,RIGHT,1564),24,color,GOLD,3+round(strength*4))
            draw=ImageDraw.Draw(img)
            y=1502-round(strength*5)
            draw.line([(107,y+36),(107,y),(132,y),(132,y+36),(120,y+27),(107,y+36)],
                      fill=GOLD,width=4,joint="curve")
            label(img,(157,1522),"सेव करें  •  GDS साथियों को भेजें",40,"#FFFFFF")
    paint_panel(img,stage(index),(74,338))
    return img

def end(index):
    img=BACKGROUND.copy()
    label(img,(500,269),"GDS मतलब Postal Edge",53,"#FFFFFF","m")
    box(img,(LEFT,338,RIGHT,735),26,"#FFF2E0","#EACDCA",2)
    box(img,(403,378,597,484),32,RED)
    draw=ImageDraw.Draw(img)
    draw.rounded_rectangle((451,404,549,458),radius=7,outline="#FFFAF5",width=5)
    draw.line(((453,408),(500,441),(547,408)),fill="#FFFAF5",width=5,joint="curve")
    label(img,(500,554),"Postal Edge",94,RED,"m")
    label(img,(500,660),"आपका अपना प्लेटफॉर्म",56,INK,"m")
    panel=END_STAGE.copy()
    box(panel,(219,181,633,370),31,"#FFF8E9","#DEA779",3)
    label(panel,(426,239),"GDS के सभी अपडेट",43,RED,"m")
    label(panel,(426,308),"के लिए आज ही जुड़ें",40,INK,"m")
    shift=math.sin((index-145)*math.tau/69)
    actor(panel,True,index,-22,96-shift*6,.85,"open",.3)
    actor(panel,False,index,595,56+shift*7,.9,"welcome",.24)
    paint_panel(img,panel,(74,753))
    box(img,(LEFT,1369,RIGHT,1478),25,"#FFF8EC",EDGE,2)
    label(img,(500,1424),"अपडेट   •   नोट्स   •   फ्री मॉक टेस्ट",43,RED,"m")
    label(img,(RIGHT-6,1540),"postaledge.in",34,WINE,"r")
    return img

def frame(index):
    if index<138:
        return main(index)
    if index<146:
        return Image.blend(main(138),end(146),ease((index-138)/8))
    if index<181:
        return end(index)
    if index==FRAMES-1:
        return main(0)
    return Image.blend(end(181),main(0),ease((index-181)/(FRAMES-1-181)))

output=OUT/"Postal_Edge_Syllabus_Reel_Voiced.mp4"
args=["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920",
      "-r",str(FPS),"-i","pipe:0","-i",str(AUDIO),"-map","0:v:0","-map","1:a:0",
      "-c:v","libx264","-qp","16","-force_key_frames",f"expr:eq(n,{FRAMES-1})",
      "-pix_fmt","yuv420p","-preset","fast","-vf","scale=out_color_matrix=bt709",
      "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
      "-c:a","aac","-b:a","160k","-movflags","+faststart",str(output)]
with subprocess.Popen(args,stdin=subprocess.PIPE) as encoder:
    for index in range(FRAMES):
        encoder.stdin.write(frame(index).tobytes())
    encoder.stdin.close()
    if encoder.wait():
        raise RuntimeError("Encoding failed")

subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(output),"-f","null","-"],check=True)
raw=subprocess.check_output(["ffmpeg","-v","error","-i",str(output),"-vf",
    f"select=eq(n\\,0)+eq(n\\,{FRAMES-1})","-fps_mode","passthrough",
    "-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
length=WIDTH*HEIGHT*3
assert len(raw)==length*2 and raw[:length]==raw[length:], "Decoded loop join differs"
print("Verified seamless loop: first and last decoded video frames match.")
print(f"Bhaiya lip shapes active across {int((mouths[:,1]>3).sum())} voiced frames. Golu always closed.")
sheet=Image.new("RGB",(648,768))
for i,n in enumerate([0,22,70,100,156,191]):
    sheet.paste(frame(n).resize((216,384),Image.Resampling.LANCZOS),(i%3*216,i//3*384))
sheet.save(OUT/"review.jpg",quality=84)
memory=io.BytesIO()
sheet.resize((432,512)).save(memory,format="JPEG",quality=66)
print("QC_REEL_IMAGE="+base64.b64encode(memory.getvalue()).decode("ascii"))
