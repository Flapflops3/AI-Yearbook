"""Optional editorial evidence. No titles, free text, file names or thread IDs in output."""
import argparse,json,re,sqlite3
from collections import Counter
from pathlib import Path
from contextlib import closing
from identity import Topics
from phrases import _unique_threads,_zone,_time,MissingZstdError

# Count a message once even if it uses several edit verbs. This is a proxy only.
EDIT=re.compile(r'修改|改成|改为|重做|重画|再做|优化|修复|调整|改一下|换成|改动|重新|调成|换一下|缩小|放大|补帧|还原|更改|改回|修正|替换|移除|删掉|不要再|去掉|改进|加大|调大|调小|往左|往右|改好|移动到|修一下|再改|补充')
WORDS='音乐游戏 音游 游戏 动画 UI 界面 设计 音乐 播放器 角色 插画 视频 贴纸 故事 编辑 文章 代码 程序 网页 工具 直播 英语 单词 听力 学习 照片 键盘 桌面 播放 软件'.split()

def review(roots, state, year, offset, before=None, exclude=(), *, authorized=False):
    if authorized is not True:raise ValueError("请先获得分析会话标题和用户消息的许可")
    zone=_zone(offset);limit=_time(before) if before else None
    if before and not limit:raise ValueError("请核对截止时间")
    topics=Topics();table=[];warnings=set();months=Counter()
    with closing(sqlite3.connect(Path(state).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        for sid,rows in _unique_threads(roots,set(exclude),warnings):
            lines=[(t.astimezone(zone),s) for t,_,s in rows if (not limit or t<limit) and t.astimezone(zone).year==year]
            if not lines:continue
            result=db.execute('SELECT title FROM threads WHERE id=?',(sid,)).fetchone()
            title=result[0] if result and result[0] else ""
            labels=[k for k in WORDS if k.lower() in title.lower()]
            changes=0;words=Counter();verbs=Counter()
            for t,s in lines:
                months[t.month]+=1
                topics.add(sid,t,s)
                hits=set(EDIT.findall(s))
                if hits:
                    changes+=1;verbs.update(hits)
                    words.update(k for k in WORDS if k in s)
            table.append(dict(labels=labels,start=lines[0][0].date().isoformat(),end=lines[-1][0].date().isoformat(),
                              messages=len(lines),edit_mentions=changes,subjects=dict(words.most_common(6)),verbs=dict(verbs.most_common(8))))
    report=dict(year=year,offset=offset,before=before,messages=sum(months.values()),sessions=len(table),months=dict(months),warnings=sorted(warnings))
    if table:
        winner=max(r['edit_mentions'] for r in table)
        report['leaders']=[r for r in table if r['edit_mentions']==winner] if winner else []
    report['topics']={k:dict(first=topics.start[k].date().isoformat(),messages=n,days=len(topics.days[k]),sessions=len(topics.threads[k])) for k,n in topics.totals.most_common()}
    report['byMonth']={m:dict(n.most_common()) for m,n in topics.months.items()}
    return report

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--sessions',action='append',required=True,type=Path)
    a.add_argument('--state',type=Path,required=True)
    a.add_argument('--allow-title-and-message-analysis',action='store_true',required=True)
    a.add_argument('--year',required=True,type=int)
    a.add_argument('--offset',required=True)
    a.add_argument('--before')
    a.add_argument('--exclude-id',action='append',default=[])
    a.add_argument('--out',type=Path,required=True)
    p=a.parse_args()
    if p.out.suffix!='.json' or p.out.exists():a.error("请指定新的 JSON 输出路径")
    try:
        summary=review(p.sessions,p.state,p.year,p.offset,p.before,p.exclude_id,authorized=p.allow_title_and_message_analysis)
        with p.out.open('x',encoding='utf8') as f:json.dump(summary,f,ensure_ascii=False,indent=2)
        print('已汇总',summary['sessions'],'段对话',summary['messages'],'条用户消息')
    except (OSError,ValueError,sqlite3.Error,MissingZstdError) as e:a.error(str(e))

if __name__=='__main__':main()
