"""Contrast checks on an explicitly supplied fallback palette."""
import re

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
