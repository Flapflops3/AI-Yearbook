"""Editorial selections. All copy and its supporting detail must be reviewed first."""
from html import escape


TABS = {
    "quote": "原话",
    "revision": "打磨",
    "first": "初见",
    "question": "追问",
    "change": "变化",
    "portrait": "印象",
}


def _copy(value, maximum):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("年度发现中的标题、内容和依据必须是文字")
    value = " ".join(value.split()).rstrip("。！？、，：；…!?.,:; ").strip()
    if len(value) > maximum:
        raise ValueError(f"请将年度发现中的单项文案精简至 {maximum} 字以内")
    return value


def render(rows):
    """Return the contents of .page.discoveries > .inside, or nothing."""
    if rows is None:
        return ""
    if not isinstance(rows, list) or len(rows) > 6:
        raise ValueError("请为年度发现提供至多六条已核对的记录")
    notes, buttons, used = [], [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("每条年度发现需要类别、标题、内容和依据")
        kind = row.get("kind")
        if not isinstance(kind, str) or kind not in TABS:
            raise ValueError("年度发现的类别不受支持")
        title = _copy(row.get("title"), 24)
        body = _copy(row.get("body"), 110)
        proof = _copy(row.get("evidence"), 80)
        if not title or not body or not proof:
            continue
        if kind in used:
            raise ValueError("同一类年度发现请选择一个最有代表性的片段")
        i = len(notes)
        used.add(kind)
        label = TABS[kind]
        cls = " short" if len(title) <= 6 else " long" if len(title) > 14 else ""
        notes.append(f'''<article class="find-note{cls}" id="find-note-{i}" data-kind="{kind}">
          <div class="find-tag">年度发现<span>{label}</span></div>
          <h2>{escape(title)}</h2>
          <p>{escape(body)}</p>
          <small>{escape(proof)}</small>
        </article>''')
        buttons.append(f'<button type="button" data-discovery="{i}" aria-pressed="{str(i == 0).lower()}" '
                       f'aria-controls="find-note-{i}">{label}</button>')
    if not notes:
        return ""
    switch = (f'<div class="find-switch" role="group" aria-label="切换年度发现">{"".join(buttons)}</div>'
              if len(notes) > 1 else "")
    return f'''<div class="find-book">
      <div class="find-notes" aria-live="polite" aria-atomic="true">{"".join(notes)}</div>
      <div class="find-figure" aria-hidden="true"><canvas width="640" height="640"></canvas></div>
      {switch}
    </div>'''
