"""Localize the bundled assets before the renderer inserts any user content."""
import re


# Only published UI strings belong here. User text, filenames, track IDs, native
# WebView messages and the numeric arrays in data-stats/data-pulse stay intact.
_STOP = ('Stop recording', '録画を停止')
_CLOSE = ('Close', '閉じる')
_PLAY = ('Play', '再生')
_READY = ('Video ready', '動画を作成しました')
_COPY = {
    'book.html': {
        'lang="zh-CN"': ('lang="en"', 'lang="ja"'),
        '播放配乐 · 继续': ('Play music · Keep Going', '音楽を再生 · 続けて'),
        '原版': ('Original', '元に戻す'),
        '停止录制': _STOP,
        '最小化': ('Minimize', '最小化'),
        '关闭': _CLOSE,
    },
    'music.js': {
        '页边雨': ('Rain in the Margins', '余白の雨'),
        '跳格子': ('Hopscotch', 'けんけんぱ'),
        '继续': ('Keep Going', '続けて'),
        '关闭配乐': ('Mute music', '音楽をオフにする'),
        '播放配乐': ('Play music', '音楽を再生'),
    },
    'motion.js': {
        "c.dataset.month+' 月 · '+c.dataset.n+' 条'": (
            "'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[Number(c.dataset.month)-1]"
            "+' · '+c.dataset.n+(c.dataset.n==='1'?' message':' messages')",
            "c.dataset.month+'月 · '+c.dataset.n+'件'",
        ),
        '停止录制': _STOP,
        '保存中': ('Saving', '保存中'),
        '桌面录制需要 FFmpeg，可用网页版录制': (
            'Desktop recording requires FFmpeg. You can also record in a browser',
            'デスクトップでの録画には FFmpeg が必要です。ブラウザでも録画できます',
        ),
        '录制失败，请检查权限或保存路径': (
            'Recording failed. Check permissions and the save location',
            '録画できませんでした。権限と保存先を確認してください',
        ),
        '视频已保存': ('Video saved', '動画を保存しました'),
        '当前浏览器无法录制标签页，请用桌面版或新版 Chrome、Edge': (
            'This browser cannot record a tab. Use the desktop app or a recent version of Chrome or Edge',
            'このブラウザではタブを録画できません。デスクトップ版か最新の Chrome、Edge を使ってください',
        ),
        '为保护隐私，请选择本年报所在的标签页': (
            'For privacy, select only the tab showing this yearbook',
            'プライバシー保護のため、この年鑑のタブだけを選んでください',
        ),
        '没有收到录制画面，请保持标签页可见或使用桌面版': (
            'No video was captured. Keep this tab visible or use the desktop app',
            '映像を取得できませんでした。このタブを表示したままにするか、デスクトップ版を使ってください',
        ),
        '视频已生成': _READY,
    },
    'export.js': {
        '视频已生成': _READY,
        '已取消导出，可重新选择': ('Export canceled. You can try again', '書き出しをキャンセルしました。もう一度選べます'),
        '导出失败，请检查录制权限后重试': (
            'Export failed. Check recording permissions and try again',
            '書き出せませんでした。録画の権限を確認してから、もう一度お試しください',
        ),
        '当前浏览器无法录制，请用桌面版或新版 Chrome、Edge': (
            'Use the desktop app or a recent version of Chrome or Edge to record',
            '録画するにはデスクトップ版か最新の Chrome、Edge を使ってください',
        ),
        '请只选择本年报所在的标签页': ('Select only the yearbook tab', 'この年鑑のタブだけを選んでください'),
        '桌面导出需要 FFmpeg，也可使用网页版': (
            'Desktop export requires FFmpeg. You can also export in a browser',
            'デスクトップでの書き出しには FFmpeg が必要です。ブラウザでも書き出せます',
        ),
        '未录制本次浏览': ('This visit was not recorded', '今回の閲覧は録画していません'),
    },
    'studio.js': {
        "'无法播放'": ("'Playback unavailable'", "'再生できません'"),
        '播放': _PLAY,
        '暂停': ('Pause', '一時停止'),
        '停止录制': _STOP,
        '无记录': ('No data', '記録なし'),
        "monthly[i].toLocaleString('en-US')+' Token'": (
            "monthly[i].toLocaleString('en-US')+(monthly[i]===1?' token':' tokens')",
            "monthly[i].toLocaleString('ja-JP')+'トークン'",
        ),
    },
    'studio.css': {'播放': _PLAY},
    'footprints.css': {'content:"天"': ('content:"d"', 'content:"日"')},
    'poster.js': {
        '我的这一年': ('My Year', '私の一年'),
        '年度记忆': ('Year in review', '一年の思い出'),
        '个人年鉴': ('Personal yearbook', '私の年鑑'),
        '我和 AI 的这一年': ('My Year with AI', 'AI と過ごした一年'),
        '一年，一张独有的图案': ('Your year in a pattern of its own', 'この一年だけの模様'),
        '已保存到本机': ('Saved on this device', 'この端末に保存しました'),
        '保存失败，请重新选择位置': ('Could not save. Choose another location', '保存できませんでした。保存先を選び直してください'),
        '文件生成失败': ('Could not create the file', 'ファイルを作成できませんでした'),
        '年度海报': ('Yearbook poster', '一年のポスター'),
        '保存海报': ('Save poster', 'ポスターを保存'),
        '关闭': _CLOSE,
        '每月相对活跃度': ('Relative activity by month', '月ごとの活動量の比較'),
        '年报配乐': ('Yearbook soundtrack', '年鑑の音楽'),
        'lang="zh-CN"': ('lang="en"', 'lang="ja"'),
        '年度艺术海报': ('A poster based on activity throughout the year', '一年の活動量をもとに描いたポスター'),
        '我的年度印记': ('My year in numbers', '数字で見る私の一年'),
        '分享版 · 仅展示概略统计': ('Shared edition · Approximate figures only', '共有版 · おおよその数値のみ'),
        '脱敏版已生成，仅含概略统计和年度图案': (
            'Redacted copy ready with approximate figures and the year’s artwork',
            'おおよその数値と一年の模様だけを残した共有版を作成しました',
        ),
        '未能生成脱敏版，请重试': (
            'Could not create the redacted copy. Please try again',
            '共有版を作成できませんでした。もう一度お試しください',
        ),
    },
}


# Use the same coarse bands as the original share export. The English display
# changes the unit only after rounding down. Small counts remain hidden except
# for the number of works, as in the Chinese version.
_POSTER_METRICS = {
    'en': """const group=(n,open)=>!open||n<10?n.toLocaleString('en-US'):
 n>=1e9?(Math.floor(n/1e7)/100)+'B+':n>=1e8?(Math.floor(n/1e7)*10)+'M+':
 n>=1e6?(Math.floor(n/1e4)/100)+'M+':n>=1e4?(Math.floor(n/1e4)*10)+'K+':
 n>=1e3?Math.floor(n/1e3)+'K+':n>=100?Math.floor(n/100)*100+'+':Math.floor(n/10)*10+'+';
function facts(open){
 const rows=[[tokens,'token'],[messages,'message'],[talks,'conversation'],
             [days,'active day'],[works||assets.length,'work'],[skills,'skill']];
 return rows.filter(([v,k])=>v>0&&(!open||v>=10||k==='work'))
   .map(([v,k])=>[group(v,open),v===1?k:k+'s']);
}""",
    'ja': """const group=(n,open)=>!open||n<10?n.toLocaleString('ja-JP'):
 n>=1e8?(Math.floor(n/1e7)/10)+'億以上':n>=1e4?Math.floor(n/1e4)+'万以上':
 n>=1e3?Math.floor(n/1e3)+'千以上':n>=100?Math.floor(n/100)*100+'以上':Math.floor(n/10)*10+'以上';
function facts(open){
 const rows=[[tokens,'トークン'],[messages,'メッセージ'],[talks,'会話'],
             [days,'活動日数'],[works||assets.length,'作品'],[skills,'スキル']];
 return rows.filter(([v,k])=>v>0&&(!open||v>=10||k==='作品'))
   .map(([v,k])=>[group(v,open),k]);
}""",
}
_SHARE_ALPHABET = {
    'en': 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789,·+.',
    'ja': ('YEARBOOKAI0123456789,·+.と過ごした一年数字で見る私の月ごとの活動量の比較'
           '共有版およその数値のみ以上千億万トークンメッセージ会話日作品スキル'),
}


def _poster(content, lang):
    # This export is deliberately constructed from constants and numbers, never
    # from the displayed labels or the private edition's text and images.
    start = content.index('const group=')
    end = content.index('function colors()', start)
    content = content[:start] + _POSTER_METRICS[lang] + '\n' + content[end:]
    content = re.sub(r"const glyphs=Array\.from\('[^']*'\)",
                     f"const glyphs=Array.from('{_SHARE_ALPHABET[lang]}')", content)
    if lang == 'ja':
        # Prefer Japanese system glyphs to bundled Simplified Chinese glyphs.
        content = content.replace('Butter,Round,sans-serif', 'Yu Gothic,Hiragino Sans,Round,sans-serif')
        content = content.replace('Grotesk,Round,sans-serif', 'Grotesk,Yu Gothic,Hiragino Sans,Round,sans-serif')
        content = content.replace("sans='Round,sans-serif'", "sans='Yu Gothic,Hiragino Sans,Round,sans-serif'")
    return content


# The English and Japanese labels occupy more horizontal space than the
# Chinese copy. Keep the comparison controls, export options and notes usable
# in a narrow window without changing the artwork or the user's aspect ratio.
_LAYOUT = """
@media screen{
 .legend,.proofnav,.overline,.rh-key,.switches,.fp-numbers{flex-wrap:wrap}
 .fp-numbers>div,.cap>*,.find-tag span,.tail .credits,.viewerbar b{min-width:0;overflow-wrap:anywhere}
 .fp-numbers>div{flex:1}
 .fp-scale>span{line-height:1.2}
 .find-switch button,.quote-switch button,.peak-tabs button{white-space:normal;overflow-wrap:anywhere}
 .find-tag{flex-wrap:wrap;row-gap:.3em}
 .leaf .leaf-note{font-size:3.75cqw}
 .viewerbar{flex-wrap:wrap;row-gap:4px}
 .tagline{flex-wrap:wrap;row-gap:.2em}
 .archive .tail,.final-tools #filmquestion,.final-tools #filmquestion>div{flex-wrap:wrap}
 .final-tools .filmresult{position:static;flex-basis:100%;text-align:start;overflow-wrap:anywhere}
 .filmresult:empty{display:none}
 .final-tools button{white-space:normal;line-height:1.35;max-width:100%;padding-block:.6em}
 .takeaways,#filmquestion,#filmquestion>div{min-width:0;max-width:100%}
 .final-tools #remix{flex-shrink:0}
 .final-tools #remix i{flex-shrink:0}
}
@media screen and (max-width:760px){
 .fp-numbers{gap:3vw}
 .fp-numbers b{font-size:clamp(23px,7vw,45px)}
 .fp-numbers>div{font-size:12px}
 .fp-sheet{--fp-total:56px}
 .find-book.live .find-switch{width:100%;gap:5px}
 .find-switch button{font-size:clamp(11px,3vw,14px)}
 .peak-tabs button{min-width:0}
 .rh-facts b{white-space:normal}
 .fp-label,.cap,.rh-detail span,.switches button{overflow-wrap:anywhere}
 .rh-key span{gap:4px}
 .rh-key i{width:44px}
 .brand small{letter-spacing:0}
 .tools #restorelook{font-size:12px;padding-inline:10px}
 .quote-deck .lastline h2{flex-wrap:wrap}
}
@media screen and (max-width:440px){
 .brand:has(~.tools :is(#stop,#restorelook):not([hidden])) small{display:none}
 .desktop .tools #stop{font-size:11px;line-height:1.2;max-width:100px}
 .final-tools .takeaways{max-width:100%;gap:8px}
 .final-tools .takeaways button{padding-inline:.7em}
 #artview button{padding-inline:14px}
}
"""
_LANG_LAYOUT = {
    'en': """
@media screen{
 html .eyebrow b,html .intro,html .brand small{letter-spacing:.015em}
 html h1,html h2,html h3,.studio h1{letter-spacing:-.022em}
 .find-switch button,.leaf-note,.fp-numbers,.final-tools button{hyphens:auto}
 .quote-deck h2 span{hyphens:auto}
 .ledger .switches{gap:8px 14px}
 .ledger .lookup input{width:74px}
 .fp-sheet .fp-scale>span:last-child{font-size:.95em}
 .fp-project h2,.find-note h2,.peak-copy h2,.px-copy h2{hyphens:auto}
 .rh-sheet .rh-head h2{white-space:nowrap}
}
""",
    'ja': """
html:lang(ja){
 --sans:var(--body-custom,'Grotesk'),"Yu Gothic UI","Hiragino Sans","Noto Sans JP","Meiryo","Round",system-ui;
 --head:var(--title-custom,'Grotesk'),"Yu Gothic","Hiragino Kaku Gothic ProN","Noto Sans JP","Meiryo","Butter",var(--sans);
 line-break:strict
}
html:lang(ja) :is(h1,h2,h3,p,.fp-label,.final-tools button,.find-tag){word-break:normal;line-break:strict}
html:lang(ja) :is(.find-note h2,.lastline h2 span,.signature b){line-height:1.3}
html:lang(ja) .studio .intro{line-height:1.5}
""",
}


def localize_asset(name: str, content: str, lang: str) -> str:
    """Translate an individual, unexpanded template. Never pass rendered HTML."""
    if lang not in ('en', 'ja'):
        return content
    if name == 'poster.js':
        content = _poster(content, lang)
    options = _COPY.get(name)
    if options:
        col = 0 if lang == 'en' else 1
        # One pass prevents substitutions from matching a translated label.
        pattern = '|'.join(re.escape(k) for k in sorted(options, key=len, reverse=True))
        content = re.sub(pattern, lambda m: options[m[0]][col], content)
    if name == 'poster.css':
        content += _LAYOUT + _LANG_LAYOUT[lang]
    return content
