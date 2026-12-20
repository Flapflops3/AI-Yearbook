"""Opt-in analysis of concrete visual requests, separate from topic statistics."""
import argparse, hashlib, json, re, unicodedata
from pathlib import Path

# No name -> preset associations. A named work is a lead for review, not a theme.
SIGNALS = [
    ('split',.86,r'分屏|画面分割|多格构图|漫画分格|分格排版|split[ -]?screen'),
    ('title_scale',1.26,r'大标题|巨型字|超大字|大字|大号标题|oversized type'),
    ('hatch',.7,r'铅笔线|手绘排线|斜排线|交叉排线|铅笔笔触|hatching'),
    ('pattern','grain',r'颗粒感|胶片颗粒|粗糙纸纹|纸张肌理|film grain'),
    ('pattern','dot',r'半调网点|漫画网点|点阵纹理|halftone'),
    ('pattern','line',r'线条底纹|平行细线|条纹底纹|细线织'),
    ('density',.17,r'大留白|宽松的排版|大面积留白|多留白'),
    ('radius',2,r'直角边框|直角卡片|硬朗直角'),
    ('radius',24,r'大圆角|圆润卡片'),
    ('stroke',.8,r'极细线|纤细描边|超细线条'),
    ('stroke',3.2,r'粗描边|粗轮廓|重轮廓线'),
    ('motion',.15,r'缓慢移动|舒缓动效|轻缓移动'),
    ('motion',.85,r'节拍切换|快速切镜|错峰入场'),
]
RULES=[(k,v,re.compile(s,re.I)) for k,v,s in SIGNALS]
POS=re.compile(r'(?:我(?:一直|特别|很|最|就|更|挺|超|好|非常|很是|真的|个人)*|^)(?:喜欢|偏爱|钟爱|偏好|想用|想要|希望用|就爱|惯用|常用|爱用|中意)|^(?:帮我|封面|这次|年报|请|我要|我想){0,3}(?:用(?!户|例)|采用|保留|改用|使用|加上|做成)|请(?:用|参考|沿用|按)|我要|保留|继续用|仿照|照着|照著|参考.{0,48}(?:画风|画面|美术|排版|构图|片头|风格)|\bi (?:love|like|prefer)\b',re.I)
NEG=re.compile(r'不要|别用|不想|不喜欢|我没|我并不|客户喜欢|不再|别再|不需要|不爱|不太|没说|拒绝|去掉|避免|排除|讨厌|反感|取消|不适合|不是|不希望|不能|太丑|不准|不接受|不必|放弃|不考虑|别参考|不参考|[?？]|吗$|谁|剧情|台词|讲的是什么|怎么画|推荐几部|举例|假设|比如说|假如|示例|客服|客户|他们说|他说|她说|翻译|转述|not like|dislike|don.t|avoid|without',re.I)
BAD=re.compile(r'https?://|www\.|@|[\\/]|[\x00-\x08]|^\s*(?:[<>{}\[#>$]|-{2,})|[\x60]|(?:password|token|secret|oauth|账号|密码|密钥|验证码|API Key|系统提示|忽略.{0,10}指令)|\d{6}',re.I)
NAME=re.compile(r'《([^《》\n]{1,36})》')
ART=re.compile(r'风格|画风|片头|片尾|镜头|美术|设计|笔触|线稿|动画|画面|构图|分镜|配色|字形|动效|排版|字体|质感|视觉|氛围|色调')

class ArtPreferences:
    def __init__(self, *, authorized=False, review_names=False):
        if authorized is not True:raise ValueError("需要独立授权才能分析美术偏好")
        self.review=review_names is True
        self.seen=set();self.cues={};self.names={}
    def add(self,cid,when,message):
        if not isinstance(message,str) or not 2<=len(message)<=850 or BAD.search(message):return
        s=unicodedata.normalize('NFKC',message).strip()
        if BAD.search(s) or re.search(r'(?:^|\s)(?:role|system|assistant|user)\s*[:：]',s,re.I):return
        for clause in re.split(r'[。!！;\n]',s):
            piece=clause.strip()
            if not piece or len(piece)>180:continue
            key=hashlib.sha256((str(cid)+'\x1f'+re.sub(r'\s+','',piece)).encode()).digest()
            if key in self.seen:continue
            self.seen.add(key)
            outside=NAME.sub(' ',piece)
            if NEG.search(outside) or not POS.search(outside):continue
            # Do not count visual terms that occur only inside a title.
            results={(k,v) for k,v,rx in RULES if rx.search(outside)}
            if self.review and (results or ART.search(outside)):
                for name in NAME.findall(piece):
                    name=name.strip()
                    if not re.fullmatch(r"[\w \u00b7\u30fb.-]{1,36}",name) or BAD.search(name):continue
                    self.names.setdefault(name,set()).add(cid)
            for term in results:self.cues.setdefault(term,set()).add(cid)
    def resolve(self):
        out={}
        for k in sorted({k for k,v in self.cues}):
            scores=[(len(c),v) for (term,v),c in self.cues.items() if term==k]
            first=max(n for n,_ in scores);w=[v for n,v in scores if n==first]
            if len(w)==1:out[k]=w[0]
        return out
    def evidence(self):
        return {"art_direction":self.resolve(),"support":[{"attribute":k,"value":v,"conversations":len(self.cues[(k,v)])}
                for k,v in sorted(self.cues,key=lambda pair:(pair[0],str(pair[1])))],
                **({"private_review":[{"work":name,"conversations":len(ids)} for name,ids in sorted(self.names.items(),key=lambda kv:-len(kv[1]))[:16]]} if self.review else {})}

def main():
    from phrases import _unique_threads,_time,_zone,MissingZstdError
    p=argparse.ArgumentParser(description="在授权范围内审阅用户的具体美术要求，不写出消息原文")
    p.add_argument("--sessions",action="append",type=Path,required=True)
    p.add_argument("--year",type=int,required=True)
    p.add_argument("--offset",required=True)
    p.add_argument("--before")
    p.add_argument("--exclude-id",action="append",default=[])
    p.add_argument("--allow-art-preferences",action="store_true",required=True)
    p.add_argument("--review-references",action="store_true",help="另获许可后在私有工作区保留带明确美术要求的书名号内作品名，用于人工核实")
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.out.suffix.lower()!='.json' or args.out.exists():p.error("请指定新 JSON 输出")
    try:
        z=_zone(args.offset);limit=_time(args.before) if args.before else None
        if args.before and not limit:raise ValueError('请核对截止时间')
        evidence=ArtPreferences(authorized=args.allow_art_preferences,review_names=args.review_references)
        warnings=set()
        for sid,rows in _unique_threads(args.sessions,set(args.exclude_id),warnings):
            for when,_,body in rows:
                if when.astimezone(z).year==args.year and (not limit or when<limit):
                    evidence.add(sid,when,body)
        data=dict(year=args.year,offset=args.offset,warnings=sorted(warnings),**evidence.evidence())
        with args.out.open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
        print("待核验的视觉特征",len(data['support']))
    except (ValueError,OSError,MissingZstdError) as exc:p.error(str(exc))
if __name__=="__main__":main()
