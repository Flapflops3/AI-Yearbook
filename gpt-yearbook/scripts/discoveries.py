"""Editorial selections. All copy and its supporting detail must be reviewed first."""
from html import escape
if __package__:
    from .language import tr
else:
    from language import tr



TABS = {
    "quote": ("原话", "Quote", "ひと言"),
    "revision": ("打磨", "Edits", "推敲"),
    "first": ("初见", "Firsts", "出会い"),
    "question": ("追问", "Questions", "問い"),
    "change": ("变化", "Shifts", "変化"),
    "portrait": ("印象", "Portrait", "印象"),
}


def _copy(value, maximum):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(tr("年度发现中的标题、内容和依据必须是文字", "Highlight titles, notes and evidence must be text", "見出し、本文、根拠はテキストで入力してください"))
    value = " ".join(value.split()).rstrip("。！？、，：；…!?.,:; ").strip()
    if len(value) > maximum:
        raise ValueError(tr(f"请将年度发现中的单项文案精简至 {maximum} 字以内", f"Keep each entry to {maximum} characters or less", f"各項目を {maximum} 字以内にしてください"))
    return value


def render(rows):
    """Return the contents of .page.discoveries > .inside, or nothing."""
    if rows is None:
        return ""
    if not isinstance(rows, list) or len(rows) > 6:
        raise ValueError(tr("请为年度发现提供至多六条已核对的记录", "Choose up to six verified highlights", "確認済みの出来事を 6 件まで選んでください"))
    notes, buttons, used = [], [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(tr("每条年度发现需要类别、标题、内容和依据", "Each highlight needs a type, title, note and evidence", "各項目には種類、見出し、本文、根拠が必要です"))
        kind = row.get("kind")
        if not isinstance(kind, str) or kind not in TABS:
            raise ValueError(tr("年度发现的类别不受支持", "Unknown highlight type", "この種類の出来事には対応していません"))
        title = _copy(row.get("title"), 24)
        body = _copy(row.get("body"), 110)
        proof = _copy(row.get("evidence"), 80)
        if not title or not body or not proof:
            continue
        if kind in used:
            raise ValueError(tr("同一类年度发现请选择一个最有代表性的片段", "Choose one highlight per category", "種類ごとに代表的な出来事を一つ選んでください"))
        i = len(notes)
        used.add(kind)
        label = tr(*TABS[kind])
        cls = " short" if len(title) <= 6 else " long" if len(title) > 14 else ""
        notes.append(f'''<article class="find-note{cls}" id="find-note-{i}" data-kind="{kind}">
          <div class="find-tag">{tr("年度发现","Highlights","今年の発見")}<span>{label}</span></div>
          <h2>{escape(title)}</h2>
          <p>{escape(body)}</p>
          <small>{escape(proof)}</small>
        </article>''')
        buttons.append(f'<button type="button" data-discovery="{i}" aria-pressed="{str(i == 0).lower()}" '
                       f'aria-controls="find-note-{i}">{label}</button>')
    if not notes:
        return ""
    switch = (f'<div class="find-switch" role="group" aria-label="{tr("切换年度发现","Choose a highlight","今年の発見を切り替える")}">{"".join(buttons)}</div>'
              if len(notes) > 1 else "")
    return f'''<div class="find-book">
      <div class="find-notes" aria-live="polite" aria-atomic="true">{"".join(notes)}</div>
      <div class="find-figure" aria-hidden="true"><canvas width="640" height="640"></canvas></div>
      {switch}
    </div>'''
