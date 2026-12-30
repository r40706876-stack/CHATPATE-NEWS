import os,json,urllib.request,urllib.parse,subprocess
K=os.environ['PIXABAY_API_KEY'];os.makedirs('out',exist_ok=True);seen=set();M=[]
UA={'User-Agent':'Mozilla/5.0'}
for q in ['indian woman phone','indian man phone','india old woman','india grandmother','old woman sad','elderly woman smartphone','old man smartphone','man worried phone','woman shocked phone','man stressed money','woman crying','hand holding smartphone night','indian village woman','indian rupee money']:
    try:h=json.load(urllib.request.urlopen(urllib.request.Request('https://pixabay.com/api/videos/?'+urllib.parse.urlencode(dict(key=K,q=q,per_page=8,safesearch='true')),headers=UA),timeout=40))['hits']
    except Exception as e:print(q,type(e).__name__);continue
    print(q,len(h))
    for v in h[:6]:
        if v['id'] in seen:continue
        seen.add(v['id']);u=v['videos'];s=u.get('medium') or u.get('small')
        try:
            open('t.mp4','wb').write(urllib.request.urlopen(urllib.request.Request(s['url'],headers=UA),timeout=90).read())
            subprocess.run(['ffmpeg','-y','-v','error','-i','t.mp4','-t','9','-an','-vf','scale=-2:1080','-c:v','libx264','-crf','23','-preset','veryfast',f"out/{v['id']}.mp4"],check=True)
            subprocess.run(['ffmpeg','-y','-v','error','-ss','1.5','-i','t.mp4','-frames:v','1','-vf','scale=-2:300',f"out/{v['id']}.jpg"])
            M.append(dict(id=v['id'],q=q,tags=v['tags'],page=v['pageURL'],user=v['user'],w=s['width'],h=s['height'],d=v['duration']))
        except Exception as e:print(v['id'],type(e).__name__)
json.dump(M,open('out/m.json','w'),indent=1)
