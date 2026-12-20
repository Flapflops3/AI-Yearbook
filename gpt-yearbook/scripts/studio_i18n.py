"""Locale-aware labels for the yearbook's numerical views. Never translate user text."""
if __package__:
    from .language import tr, current_lang
else:
    from language import tr, current_lang


_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def weekdays(full=False):
    if full:
        return tr("星期一 星期二 星期三 星期四 星期五 星期六 星期日",
                  "Monday Tuesday Wednesday Thursday Friday Saturday Sunday",
                  "月曜日 火曜日 水曜日 木曜日 金曜日 土曜日 日曜日").split()
    return tr("周一 周二 周三 周四 周五 周六 周日",
              "Mon Tue Wed Thu Fri Sat Sun", "月 火 水 木 金 土 日").split()


def month_day(dt):
    return tr(f"{dt.month} 月 {dt.day} 日", f"{_MONTHS[dt.month-1]} {dt.day}", f"{dt.month}月{dt.day}日")


def month(n):
    return tr(f"{n:02} 月", _MONTHS[n-1], f"{n}月")


def short_date(dt):
    return tr(f"{dt:%m.%d}", f"{dt:%m/%d}", f"{dt:%m/%d}")


def count(n, noun):
    """Compact counts for tooltips and chart labels."""
    cn, en, ja = {
        "day": ("天", "day", "日"),
        "message": ("条消息", "message", "件"),
        "response": ("次响应", "response", "件の応答"),
        "token": ("Token", "token", "トークン"),
    }[noun]
    return tr(f"{n:,} {cn}", f"{n:,} {en}{'' if n == 1 else 's'}", f"{n:,}{ja}")


def token_unit(n):
    return tr("Token", "token" if n == 1 else "tokens", "トークン")
