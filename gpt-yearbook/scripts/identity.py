"""Content-specific visual choices. Optional message analysis retains only fixed labels & counts."""
from collections import Counter, defaultdict
import re
from language import tr, month

TRACES = {
    "动画":("play",r"动效|动画|关键帧|中间帧|逐帧|animation|motion design|补帧|アニメーション|動画制作|キーフレーム|keyframes?|motion graphics"),
    "插画":("play",r"插画|手绘|像素|贴纸|漫画|分镜|角色设计|illustration|像素画|イラスト|絵コンテ|漫画|drawing|comics?|storyboard"),
    "游戏":("play",r"游戏|玩法|卡牌|关卡|gameplay|游戏机制|unity|\bgames?\b|ゲーム|カードバトル|level design"),
    "文字":("paper",r"长文|文案|诗歌|章节|写作|小说|散文|稿件|叙事|文笔|杂志|\bwriting\b|novels?|copywriting|poetry|小説|文章|執筆"),
    "语言":("paper",r"语法|翻译|听力|单词|口语|英文|英语|日语|托福|grammar|translate|translation|vocabulary|文法|翻訳|単語|日本語|英語"),
    "阅读":("paper",r"读书|书评|书籍|书摘|书单|阅读|文学|\bbooks?\b|\breading\b|書評|読書"),
    "编程":("code",r"代码|调试|编译|报错|单元测试|脚本|python|typescript|debug|开发环境|\bcode\b|coding|programming|compiler|デバッグ|コード|プログラミング"),
    "数据":("code",r"数据分析|可视化|统计|监控|数据库|图表|回测|指标|sql\b|database|charts?|statistics|data analysis|データ|統計|グラフ"),
    "设计":("album",r"按钮|排版|字体|配色|界面|设计|网页|构图|前端|页面|壁纸|design|typography|layout|fonts?|デザイン|フォント|レイアウト"),
    "影像":("album",r"拍摄|视频|照片|摄影|镜头|剪辑|图像|配乐|唱片|音轨|video|photos?|soundtracks?|photography|動画|写真|撮影|映像"),
}
TOPIC_NAMES={'动画': ('Animation', 'アニメーション'), '插画': ('Illustration', 'イラスト'), '游戏': ('Games', 'ゲーム'), '文字': ('Writing', '文章'), '语言': ('Languages', '語学'), '阅读': ('Reading', '読書'), '编程': ('Coding', 'プログラミング'), '数据': ('Data', 'データ'), '设计': ('Design', 'デザイン'), '影像': ('Media', '映像')}

def topic_name(key):
    return tr(key, *TOPIC_NAMES[key])

MATCH={k:re.compile(rx,re.I) for k,(_,rx) in TRACES.items()}
KINDS={"album":"continue","code":"continue","paper":"paper","play":"pulse"}
TRACKS={"continue":"继续","paper":"页边雨","pulse":"跳格子"}

def themes(text):
    return [k for k,rx in MATCH.items() if rx.search(text)]

def identity(d,gallery,theme):
    # Only explicit overrides can change the fallback. Subjects are content, not style.
    base=d.get("kind","album")
    if base not in KINDS:raise ValueError("kind 请选择 album、paper、play 或 code")
    track=d.get("track","continue")
    if track not in TRACKS:raise ValueError("track 请选择 continue、paper 或 pulse")
    return base,track

def metrics(d,tokens,gallery):
    words=d.get('echoes') or {}
    chats=[d.get("messages") or words.get('messageCount') or 0,
           d.get("conversations") or words.get('threadCount') or 0,
           d.get("days") or words.get('activeDays') or 0]
    t=tokens or {}
    values=chats+[t.get("total",0),len(gallery or []),len(d.get("local_skills") or {}),len(d.get('stories',[]))]
    stats=','.join(str(n if type(n)==int and 0<n<2**53 else 0) for n in values)
    series=t.get("monthly") or d.get("monthly") or []
    pulse=""
    if len(series)==12 and all(type(n)==int and n>=0 for n in series) and max(series)>0:
        pulse=','.join(str(round(n/max(series)*1000)) for n in series)
    return stats,pulse

class Topics:
    def __init__(self):
        self.totals=Counter()
        self.months=defaultdict(Counter)
        self.days=defaultdict(set)
        self.threads=defaultdict(set)
        self.start={}
        self.edits=Counter()
    def add(self,cid,moment,text):
        s=text.strip()[:1400]
        if not s or s.startswith(('<','{','[','~~~','\x60\x60\x60')):return
        for topic in themes(s):
            self.totals[topic]+=1
            self.months[moment.month][topic]+=1
            self.days[topic].add(moment.date())
            self.threads[topic].add(cid)
            self.start[topic]=min(self.start.get(topic,moment),moment)
            if re.search(r"再改|重做|调整|修改|细化|打磨|优化|修正|改成|重写|revise|rewrite|adjust|refine|修正|書き直|調整",s,re.I):self.edits[topic]+=1
    def describe(self,d):
        if not self.totals:return
        ranked=self.totals.most_common()
        top,n=ranked[0]
        if n<2:return
        alone=self.totals.values() and list(self.totals.values()).count(n)==1
        moments=[]
        def row(kind,title,body,evidence):
            if kind=="question":
                t=topic_name(top)
                days=len(self.days[top])
                chats=len(self.threads[top])
                title=tr(title,t+" again",t+"の話をもう一度")
                body=tr(body, f"Days you mentioned {t.lower()} · {days} / Chats · {chats}", f"{t}に触れたのは {days} 日、会話は {chats} 件")
                evidence=tr(evidence, f"Messages with matching keywords · {n:,}", f"キーワードを含むメッセージ {n:,} 件")
            elif kind=="revision":
                t=topic_name(item)
                title=tr(title,t+" edits",t+"の見直し")
                body=tr(body,f"You mentioned revisions in {k} messages about {t.lower()}",f"{t}に関する {k} 件のメッセージで修正や調整に言及")
                evidence=tr(evidence,"Counted by message, not by version","作品の版数ではなくメッセージ単位で集計")
            elif kind=="first":
                t=topic_name(item)
                title=tr(title,"First · "+t,t+"の初登場")
                body=tr(body,f"The first mention of {t.lower()} in this export was on {month(dt.month)} {dt.day}", f"この記録で{t}の話題が初めて出たのは {dt.month}月{dt.day}日")
                evidence=tr(evidence,f"Matching messages · {total:,}",f"関連するメッセージ {total:,} 件")
            elif kind=="change":
                left,right=topic_name(x[0]),topic_name(y[0])
                title=tr(title,"Changing interests","話題の移り変わり")
                body=tr(body,f"{month(a)} · {left} in {x[1]} messages / {month(b)} · {right} in {y[1]} messages", f"{a}月は{left}の話が {x[1]} 件、{b}月は{right}の話が {y[1]} 件")
                evidence=tr(evidence,"First and last months with topic matches","話題が見つかった最初の月と最後の月を比較")
            elif kind=="portrait":
                t=topic_name(top)
                title=tr(title,"Top topic · "+t,"一番の話題は"+t)
                body=tr(body,f"If these chats were a book, {t.lower()} would get the longest chapter",f"一年の会話を本にしたら、一番長い章は{t}")
                evidence=tr(evidence,f"Most mentions among tracked topics · {n:,} messages",f"対象の話題で最多の {n:,} 件")
            moments.append(dict(kind=kind,title=title,body=body,evidence=evidence))
        if len(self.days[top])>1:
            row("question",f"又聊起了{top}",f"这一年，有 {len(self.days[top])} 天你提到了{top}。这些消息散落在 {len(self.threads[top])} 段对话里",f"{n:,} 条用户消息含对应主题词")
        if self.edits:
            item,k=self.edits.most_common(1)[0]
            if k>=2:row("revision",f"把{item}再改改",f"你在聊{item}时，有 {k} 条消息同时提到了修改或调整","按消息计数，未合并为作品版本")
        for item,total in reversed(ranked):
            if total>=2 and self.start[item].month>min(self.months):
                dt=self.start[item]
                row("first",f"聊到{item}的那天",f"{dt.month} 月 {dt.day} 日，这份年度记录中第一次出现了{item}相关的词语",f"所给记录中共出现于 {total:,} 条用户消息")
                break
        a,b=min(self.months),max(self.months)
        if a!=b:
            x,y=[self.months[m].most_common(1)[0] for m in [a,b]]
            if x[0]!=y[0] and min(x[1],y[1])>=2:
                row("change",f"从{x[0]}到{y[0]}",f"{a} 月有 {x[1]} 条消息提到{x[0]}，到了 {b} 月，{y[0]}出现在 {y[1]} 条消息里","按记录中首末两个有主题词的月份比较")
        if alone and n>=4:
            row("portrait",f"把{top}放在心上",f"如果把这些对话排成一本书，我会给{top}留出最长的一章",f"所选主题中，{top}相关消息最多，共 {n:,} 条")
        if moments:d["discoveries"]=moments
