"""Render ONLY reviewed aggregates, never raw thread, prompt or event data."""
from collections import Counter
from language import tr, count as quantity
import re

def n(value):
    if type(value) is not int or not 0 <= value <= 9_007_199_254_740_991:
        raise ValueError("请提供非负整数")
    return value

def review_html(data, u, txt):
    c = u["coverage"]
    residual = n(c["folder_total"]) + n(c.get("unknown_total",0))
    confirmed = n(c["project_total"])
    total = n(u["total"])
    sums = Counter()
    byname = Counter()
    known = set(c["no_usage_projects"]) | {p['name'] for p in u['projects'] if p['origin']=='project'}
    group_names={
        "目录":tr("目录","Folder","フォルダー"),"推断":tr("推断","Inferred","推定"),
        "混合":tr("混合","Mixed","混在"),"主题":tr("主题","Topic","話題"),
        "待定":tr("待定","Pending","未確定")}
    details = []
    for row in data["rows"]:
        group, name, amount = row["method"], row["name"], n(row["total"])
        if group not in {"目录","推断","主题","混合","待定"}:
            raise ValueError("未知的复核类型")
        if group in ("目录","推断"):
            if name not in known:
                raise ValueError("项目不在登记表中")
            byname[name] += amount
        sums[group] += amount
        details.append(f'<div><strong>{txt(name,100)}</strong><b>{amount:,}</b><small>{group_names[group]}　{txt(row.get("reason"),90)}</small></div>')
    if not residual or sum(sums.values()) != residual or confirmed+residual != total:
        raise ValueError("复核合计应恰好等于未关联用量")
    unresolved = sums["待定"] + sums["混合"]
    matched = sums["目录"] + sums["推断"]
    values=[(tr("按工作目录","By folder","フォルダー別"),sums["目录"]),(tr("按对话推断","Inferred from chats","会話から推定"),sums["推断"]),(tr("仅识别主题","Topic only","話題のみ"),sums["主题"]),(tr("暂不拆分","Unassigned","未分類"),unresolved)]
    breakdown=''.join(f'<div><span>{k}</span><b>{v:,}</b></div>' for k,v in values)
    names=[]
    for row in data.get('missing',[]):
        name=row['name']
        if name not in c["no_usage_projects"]:
            raise ValueError("缺失项目与登记表不符")
        amount=f'{byname[name]:,}' if byname[name] else tr("未拆分","Unassigned","未分類")
        names.append(f'<div><strong>{txt(name,100)}</strong><b>{amount}</b><small>{txt(row["reason"],90)}</small></div>')
    detail_label=tr("复核明细","Details","内訳")
    unlinked=tr(f"未关联的 {len(names)} 个项目",f"Unlinked · {len(names)}",f"未関連のプロジェクト {len(names)} 件")
    tabs = f'<button aria-pressed="true" data-proof="0">{unlinked}</button><button aria-pressed="false" data-proof="1">{detail_label}</button>' if names else detail_label
    return f'''<div class="evidence">
       <div class="unassigned"><h2>{residual/total:.2%}</h2><p>{tr(f"未标项目的 {residual:,} Token",f"{residual:,} tokens without a project", f"プロジェクト未指定のトークン {residual:,} 件")}</p>
       <div class="subtotals">{breakdown}</div>
       <small>{tr("已关联项目","Linked","関連付け済み")} {confirmed/total:.2%}　{tr("含推断","With estimates","推定を含む")} { (confirmed+matched)/total:.2%}</small></div>
       <div class="review"><div class="proofnav">{tabs}</div>
       <div class="proofset" {"" if names else "hidden"}>{"".join(names)}</div>
       <div class="proofset" tabindex="0" aria-label="{detail_label}" {"hidden" if names else ""}>{"".join(details)}</div></div>
       </div>'''

def echoes(data,txt):
    # Include just the reviewed winners. Never interpolate arbitrary report JSON.
    def winner(key):
        rows=data.get(key) or []
        valid=[v for v in rows if n(v['exactCount'])>=2]
        return max(valid,key=lambda r:r['exactCount'],default=None)
    short,long=winner('short'),winner('long')
    long_html=short_html=""
    if long and (not short or short["text"]!=long["text"]):
        line=txt(long['text'],100)
        pieces=re.split(r'(?<=[，、,])',line)
        spans=''.join('<span>'+p+'</span>' for p in pieces[:5])+''.join(pieces[5:])
        count=n(long['exactCount'])
        run=n(long.get('run',0))
        repeat=f'同一段对话里连发了 {count} 次' if count==run else f'原样发送了 {count} 次'
        repeat=tr(repeat, f"Sent {count} times in a row in one chat" if count==run else f"Sent {count} times",
                  f"同じ会話で {count} 回連続で送信" if count==run else f"同じ言葉を {count} 回送信")
        long_html=f'''<div class="frames"><div class="echo-label">{tr("最常重复的长句","Your most repeated line","何度も送った長い一文")}</div>
          <h2 class="linequote">{spans}</h2><p>{repeat}</p></div>'''
    if short:
        cards,tabs,seen=[],[],set()
        for row in sorted(data['short'],key=lambda r:-n(r['exactCount'])):
            count=n(row['exactCount'])
            if count<2 or len(cards)>=4:
                break
            if cards and (len(row["text"])>tr(4,16,12) or count!=row.get('count',count)):
                continue
            phrase=txt(row["text"],100)
            if not phrase or phrase in seen:
                continue
            seen.add(phrase)
            i=len(cards)
            size="brief" if len(phrase)<=3 else "longer"
            plus=n(row.get('longerPrefixCount',0))
            more=f'<p>还有 {plus:,} 条消息以「{phrase}」开头</p>' if plus and size=="brief" else ""
            run=n(row["run"])
            streak=f'，最多连续发了 {run} 次' if run>1 else ""
            heading=("你常发的一句话" if data.get("restricted") else "你最常发的一句话") if not i else "你还常说"
            heading=tr(heading,("A phrase you often used" if data.get("restricted") else "Your top phrase") if not i else "Another favorite",
                       ("よく使った一言" if data.get("restricted") else "一番よく使った一言") if not i else "ほかによく使った言葉")
            days,threads=n(row["days"]),n(row["threads"])
            stats=tr(f"{days} 天，{threads} 段对话{streak}",
                     f"{quantity(days, 'day')} · {quantity(threads, 'chat')}"+(f" · Up to {run} in a row" if run>1 else ""),
                     f"{days} 日間 · 会話 {threads} 件"+(f" · 最多 {run} 回連続" if run>1 else ""))
            if more:
                more=tr(more, f'<p>Other messages starting with “{phrase}” · {plus:,}</p>',
                        f'<p>「{phrase}」で始まるほかのメッセージは {plus:,} 件</p>')
            cards.append(f'''<div class="lastline {size}" id="word-{i}" {"" if not i else "hidden"}>
              <div class="echo-label">{heading}</div>
              <h2><span>{phrase}</span><em>×</em><b>{count:,}</b></h2>
              <p>{stats}</p>{more}
              </div>''')
            tabs.append(f'<button type="button" data-phrase="{i}" aria-controls="word-{i}" aria-pressed="{str(i==0).lower()}">{phrase}</button>')
        picker=f'<div class="quote-switch" role="group" aria-label="{tr("常发的原句","Frequent phrases","よく使った言葉")}">{"".join(tabs)}</div>' if len(tabs)>1 else ""
        if cards:
            short_html=f'<div class="quote-deck" aria-live="polite">{"".join(cards)}</div>{picker}'
    return long_html,short_html

def finale(closing,note,credit):
    title=f'<div class="lastline longer"><h2><span>{closing}</span></h2><p>{note}</p></div>' if closing else ""
    return f'''<div class="ending">{title}
       <div class="final-tools">
          <div class="takeaways">
            <button id="remix" type="button"><i aria-hidden="true"></i>{tr("换个效果？","Try another effect","別の演出を試す")}</button>
            <button id="poster" type="button" aria-haspopup="dialog">{tr("年度海报","Yearbook poster","年鑑ポスター")}</button>
            <button id="share" type="button" title="{tr("仅保存概略统计和抽象图案，不含原话、项目名和作品","Only rounded statistics and abstract graphics are included. Quotes, project names and artwork stay private","概算と抽象的な図案のみを保存。発言、プロジェクト名、作品は含みません")}">{tr("保存脱敏版","Save a redacted copy","匿名版を保存")}</button>
          </div>
          <div id="filmquestion">
            <p>{tr("要把这次浏览导出成视频吗","Save your visit as a video","今回の閲覧を動画にしますか")}</p>
            <div><button id="savefilm" type="button">{tr("导出视频","Export video","動画を書き出す")}</button><button id="skipfilm" type="button">{tr("不用了","No thanks","今回はしない")}</button></div>
          </div>
          <div class="filmresult"><span id="filmstatus" role="status"></span> <a id="download" hidden>{tr("再次下载","Download again","もう一度ダウンロード")}</a></div>
       </div></div>
       <div class="tail"><div class="credits">{credit}</div>
       <button class="restart" aria-label="{tr("回到开头","Back to the start","最初に戻る")}"><i class="wheel" aria-hidden="true"></i></button></div>'''
