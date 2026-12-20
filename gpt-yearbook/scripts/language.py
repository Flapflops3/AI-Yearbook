"""Locale selection is local to one render. Never infer it from private messages."""
from contextlib import contextmanager
from contextvars import ContextVar
import locale
import os
import re
import sys

_CODES = ('zh-CN', 'en', 'ja')
_ACTIVE = ContextVar('yearbook_language', default='zh-CN')
_TRACKS = {
    'continue': ('继续', 'Keep Going', '続けて'),
    'paper': ('页边雨', 'Rain in the Margins', '余白の雨'),
    'pulse': ('跳格子', 'Hopscotch', 'けんけんぱ'),
}

def _tag(name):
    code = re.split(r'[-_.:@]', (name or '').lower())[0]
    return {'zh':'zh-CN', 'ja':'ja', 'en':'en'}.get(code)

def resolve_lang(value='auto'):
    if value and value.lower() != 'auto':
        lang = _tag(value)
        if not lang:
            raise ValueError('Choose zh-CN, en or ja')
        return lang
    for key in ('YEARBOOK_LANG', 'LC_ALL', 'LC_MESSAGES', 'LANGUAGE', 'LANG'):
        if lang := _tag(os.environ.get(key)):
            return lang
    if sys.platform == 'win32':
        try:
            from ctypes import windll
            code = windll.kernel32.GetUserDefaultUILanguage()
            return _tag(locale.windows_locale.get(code)) or 'en'
        except (AttributeError, OSError, ImportError):
            pass
    try:
        return _tag(locale.getlocale()[0]) or 'en'
    except (ValueError, TypeError):
        return 'en'

def current_lang():
    return _ACTIVE.get()

@contextmanager
def using_language(value):
    token = _ACTIVE.set(resolve_lang(value) if value else current_lang())
    try:
        yield current_lang()
    finally:
        _ACTIVE.reset(token)

def tr(zh, en, ja):
    return (zh, en, ja)[_CODES.index(current_lang())]

def track_name(key):
    return tr(*_TRACKS[key])

def month(n):
    return tr(f'{n} 月', ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')[n-1], f'{n}月')

def heading(brand):
    return tr(f'我和 {brand} 的这一年', f'My Year with {brand}', f'{brand} と過ごした一年')

def count(n, singular, plural=None):
    return f"{n:,} {singular if n == 1 else plural or singular+'s'}"
