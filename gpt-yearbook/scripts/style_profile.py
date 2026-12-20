"""Resolve only reviewed visual evidence. Never learn taste from a conversation topic.
Input records are anonymous: one positive observation per independent work or request.
For near-duplicate drafts use one id. Current choices and prohibitions override history.
"""
from collections import Counter
from statistics import median
import re

FIELDS={"hatch","split","title_scale","width","anchor","radius","stroke","texture","density","motion","letter_spacing","pattern"}
OPTIONS={"lettering","layout","button","track"}
def active(d, gallery):
    data=dict(d)
    raw=data.pop("style_history",[])
    if not isinstance(raw,list) or len(raw)>300:
        raise ValueError("style_history 应为已审阅的作品特征数组")
    art=data.get("art_direction",{})
    if not isinstance(art,dict):raise ValueError("art_direction 需要对象")
    art=dict(art)
    unique={}
    for r in raw:
        if not isinstance(r,dict) or not re.fullmatch(r"[\w-]{1,32}",str(r.get('id',''))):
            raise ValueError("每项需要匿名编号")
        if r.get('approved') is not True:continue
        for key,v in r.items():
            if key in FIELDS-{'pattern'} and type(v) not in (float,int):
                raise ValueError("作品特征必须为数字")
            if key in OPTIONS|{'pattern'} and not isinstance(v,str):
                raise ValueError("样式属性应为文字")
        unique[str(r['id'])]=r
    for key in sorted(FIELDS|OPTIONS):
        obj=art if key in FIELDS else data
        if key in obj:continue
        values=[r[key] for r in unique.values() if key in r]
        if len(values)<2:continue
        if key in FIELDS-{'pattern'}:
            num=median(values)
            obj[key]=round(num) if key=="radius" else num
        else:
            counts=Counter(values)
            top=counts.most_common(1)[0][1]
            if top>=2:obj[key]=next(v for v in reversed(values) if counts[v]==top)
    # An open vocabulary of visual motifs, independent of subject or preset names.
    motifs=Counter()
    def features(row):
        terms=row.get("motifs",[])
        if not isinstance(terms,list) or any(not isinstance(t,str) or not t.strip() or len(t)>48 for t in terms):
            raise ValueError("motifs 应为经过核实的视觉特征短词")
        return {t.strip().casefold() for t in terms}
    for row in unique.values():motifs.update(features(row))
    if gallery and 'references' not in art:
        ranked={}
        for row in unique.values():
            i=row.get('index')
            if type(i) is not int or not 0<=i<len(gallery):continue
            freq=sum(motifs[t]-1 for t in sorted(features(row)))
            if freq:ranked[i]=freq
        if ranked:art['references']=sorted(ranked,key=lambda i:(-ranked[i],i))[:6]
    if gallery and art.get('references') and isinstance(art['references'],list):
        data.setdefault('focus',art['references'][0])
    if art:data["art_direction"]=art
    return data

def contrast(a,b):
    def lum(h):
        x=[int(h[j:j+2],16)/255 for j in (1,3,5)]
        return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v,k in zip(x,(.2126,.7152,.0722)))
    x,y=lum(a),lum(b)
    return (max(x,y)+.05)/(min(x,y)+.05)

def legible(palette):
    if not isinstance(palette,(list,tuple)) or len(palette)!=4 or not all(isinstance(v,str) and re.fullmatch(r"#[a-fA-F0-9]{6}",v) for v in palette):
        raise ValueError("palette 需要从作品提取的四个 #RRGGBB 值")
    bg=palette[0]
    def lift(v):
        if contrast(bg,v)>=4.5:return v
        end=255 if contrast(bg,'#ffffff')>contrast(bg,'#000000') else 0
        channels=[int(v[i:i+2],16) for i in (1,3,5)]
        for j in range(1,101):
            trial='#'+''.join('%02x'%round(k+(end-k)*j/100) for k in channels)
            if contrast(bg,trial)>=4.5:return trial
        return '#%02x%02x%02x'%((end,)*3)
    return [bg,lift(palette[1]),lift(palette[2]),palette[3]]
