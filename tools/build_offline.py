"""Compile the offline user-facing generator. No third-party runtime dependencies."""
import argparse,base64,json,re,sys
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'gpt-yearbook/scripts'))
import yearbook as core
from web_stats import _SAFE
from identity import TRACES
cli=argparse.ArgumentParser()
cli.add_argument('--out',type=Path,default=base.parent/'dist/Yearbook-Local.html')
out=cli.parse_args().out
out.parent.mkdir(parents=True,exist_ok=True)
all_fonts=core.font_css(''.join(chr(i) for i in range(32,65535)),families={'Grotesk','Round','Butter'})
core.font_css=lambda chars:''
config={'year':2097,'brand':'AI','source':'__SCOPE__','title':'我和 AI 的这一年','intro':'__INTRO__',
        'kind':'album','track':'continue',
        'stories':[dict(title=f'__TITLE{i}__',body=f'__BODY{i}__',tag=f'__TAG{i}__') for i in range(3)]}
template,_,_=core.render(config,'orbit')
start=template.index('<main>')
end=template.index('</main>')
body=template[start:end].replace('2097','__YEAR__').replace('<span>20</span>','<span>__YA__</span>').replace('<span>97</span>','<span>__YB__</span>')
body=body.replace('<section class="page stories"', '__STATS__<section class="page stories"')
body=body.replace('<section class="page archive"', '__POSTER__<section class="page archive"')
template=template[:start].replace('<title>2097','<title>__YEAR__')+body+template[end:]
for marker in ('__YA__','__YB__','__STATS__','__POSTER__'):
    assert marker in template,marker
attrs={'stats':'__TOTALS__','pulse':'__PULSE__'}
def attrs_for_local(m):
    s=m[0][:-1]
    for name,value in attrs.items():
        s=re.sub(f' data-{name}="[^"]*"','',s)+f' data-{name}="{value}"'
    return s+' class="__COVERMODE__">'
template=re.sub(r'<html [^>]+>',attrs_for_local,template,count=1)
assert all(f'data-{k}="{v}"' in template[:500] for k,v in dict(theme='orbit',track='continue',kind='album').items())
template=template.replace('左右切换回忆','左右切换卡片')
template,n=re.subn('(<script id="yearbook-score" type="application/octet-stream">)[^<]+',lambda m:m[1]+'__MUSIC__',template,count=1)
assert n==1
template=template.replace('</style>',(base/'local-layout.css').read_text(encoding='utf8')+'\n__COVERCSS__</style>',1)
score=base64.b64encode((core.ASSETS/'continue.ogg').read_bytes()).decode()
s=(base/'offline.template.html').read_text(encoding='utf-8')
for marker,path in (('ZIPCODE','local-zip.js'),('STATS','local-stats.js'),('ARTWORK','local-memory.js')):
    s=s.replace('@@'+marker+'@@',(base/path).read_text(encoding='utf-8'))
topics={key:v if isinstance(v,str) else v[-1] for key,v in TRACES.items()}
s=s.replace('@@TOPICS@@',json.dumps(topics,ensure_ascii=False))
s=s.replace('@@ALLOWLIST@@',json.dumps(sorted(_SAFE),ensure_ascii=False)).replace('@@SCORE@@',json.dumps(score))
s=s.replace('@@ENGINE@@',json.dumps(template,ensure_ascii=False).replace('<',r'\u003c')).replace('@@FONTS@@',all_fonts)
s=s.replace('选到年报工具包了，请换成自己从 ChatGPT 导出的数据 ZIP','这是年报工具包，请直接拖给 Codex 并输入「用这个做我的年报」。本页只导入 ChatGPT 导出 ZIP 或对话 JSON')
assert not re.search(r'@@[A-Z]+@@|memoEdition|回忆|三个片段|artprefs|artLexicon|artDirection|grainStyle',s)
out.write_text(s,encoding='utf-8')
print('compiled',len(s),'orbit / album / continue')
