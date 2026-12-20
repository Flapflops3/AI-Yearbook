"""Compose a ten-part edition from the available facts, never padded with demo data."""
import re
from supplement import supplements

# A topic, a tool or an art title alone never selects an appearance.
def appearance(d):
    hints=" ".join(d.get("style_hints",[]))
    styles = {k:d.get(k,"auto") for k in ("layout","button","motion","lettering")}
    if styles["motion"]=="auto" and re.search(r"舒缓动效|轻动效|减少动态|calm",hints,re.I):
        styles["motion"]="calm"
    return styles

def compose(parts,tokens,d,year,source):
    parts=[p for p in parts if p[2]]
    if len(parts)<10:
        additions=supplements(tokens or {},d)
        parts+=additions[:10-len(parts)]
    order="cover catchphrase echo discoveries supp-reply counts supp-hour calendar supp-length supp-volume usage rhythm supp-week peakdays supp-busy supp-streak supp-quarter footprints supp-mix audit supp-child skills stories archive closepage".split()
    parts.sort(key=lambda p:order.index(p[1]))
    if d.get('portable') and len(parts)<10:
        from portable_extras import fill
        parts=fill(parts,d,year,source)
    groups=[[p] for p in parts]
    # Extra input can include two different skill rankings, regular ChatGPT
    # charts and personal memories. Preserve these next to their closest match.
    while len(groups)>10:
        pairs={'skills':('skills',),'stories':('stories','archive'),'calendar':('counts','rhythm'),'counts':('rhythm','usage'),'audit':('footprints',),'echo':('catchphrase',)}
        for extra,targets in pairs.items():
            i=next((i for i,g in enumerate(groups) if g[0][1]==extra),None)
            j=next((j for t in targets for j,g in enumerate(groups) if j!=i and g[0][1]==t),None)
            if i is not None and j is not None:
                if extra==groups[j][0][1]:
                    groups[i].extend(groups.pop(j))
                else:
                    groups[j].extend(groups.pop(i))
                break
        else:
            raise ValueError("请将同类片段合并在同一章节中")
    pages=[]
    for idx,group in enumerate(groups,1):
        label,cls,body=group[0]
        content=f'<div class="inside">{body}</div>'
        for sublabel,subcls,subbody in group[1:]:
            extra=f'<div class="extra {subcls}" role="region" aria-label="{sublabel}"><div class="inside">{subbody}</div></div>'
            content=extra+content if cls=="archive" else content+extra
        pages.append(f'<section class="page {cls}" aria-label="{label}" data-label="{label}">'
                     f'<div class="folio"><b>{year} &nbsp; / &nbsp; {label}</b><span>{source}　{idx:02}</span></div>'
                     f'{content}</section>')
    return pages
