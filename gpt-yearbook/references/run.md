# 取数和验证

助手先阅读 [自由创作](art-direction.md)。各统计脚本输出都可独立使用。下文涉及现成样式、渲染选项和对应检查脚本的内容仅供保底与兼容旧作品，不限制原创页面

使用 Python 3.10 或更新版本。命令从此 Skill 的目录执行，实际运行将输入与输出替换为工作区的绝对路径。Windows 如 python 是商店占位符，查找可用的 Python 或 uv python find。文本版只依赖标准库，处理本地媒体还需要带 libwebp 和 libx264 编码器的 FFmpeg。敏感中间文件放工作目录，不放成品目录

## 先确定本次年报的语言

- 以用户明确指定的输出语言为准。未指定时使用本次请求和当前对话的语言。用户用英语提出请求就交付英文年报，使用日语就交付日文年报，使用中文就交付中文年报。不要根据这份中文说明、示例、操作系统或导出历史里的语言改变本次选择，也不要额外读取私人消息来猜测语言
- 用同一语言确认授权、编写全部十页的标题、正文、发现与图表、日期、单位、无障碍标签、按钮、导出提示、海报和脱敏版。用户原句与真实作品名保留原文，不把翻译写成原话。自行创作时给 HTML 设置对应的 lang 属性，使用适配该语言的字体并检查窄屏换行
- 使用内置生成器或提取统计时，英语显式传 `--lang en`，日语传 `--lang ja`，简体中文传 `--lang zh-CN`。手写 report.json 时也要用该语言写入 source、title、intro、stories 及所有自行撰写的字段。交付前核对实际年报、预览、海报和脱敏版的语言，不能只检查文件名和封面

示例命令中的年份、时区和文件名按本次资料调整。命令行的 auto 使用系统语言。直接使用脚本时可传地区代码，例如 en-GB 或 ja-JP

~~~sh
python AI-Yearbook.zip conversations.json --lang en --out Yearbook.html
python AI-Yearbook.zip conversations.json --lang ja --out Yearbook-ja.html
python scripts/yearbook.py showcase --lang zh-CN --out demo.html
~~~

## 本地资料先授权

用 SKILL.md 的范围选择明确本次授权。以下命令独立可选，先删掉没有获准的步骤与参数。不要把授权开关写成默认值。仅允许用量时不要执行媒体步骤，仅允许媒体时不要检查会话目录。没有历史许可时从当前对话和使用者给出的材料做，不读取其他本地资料

### Codex 用量

同时读取获准范围内的 .jsonl 与 .jsonl.zst。新增或遗漏归档会改变总量和排行。压缩日志优先使用 Python 3.14 自带的 compression.zstd，较早的 Python 可在工作区环境安装 `python -m pip install zstandard`。解压只在内存中进行。没有可用解码器时先解决依赖，切勿把未压缩部分当成累计值。以本次成功退出且核对过的汇总为准

```sh
python scripts/token_usage.py --allow-local --state "获准的 state_5.sqlite" --sessions "已获准的 sessions" --sessions "获准且存在的 archived_sessions" --exclude-id "本次年报的线程 ID" --year 2026 --offset=+08:00 --before "2026-12-20T00:00:00+08:00" --out "work/tokens.json"
python scripts/usage.py --allow-local --sessions "已获准的 sessions" --sessions "获准且存在的 archived_sessions" --before "2026-12-20T00:00:00+08:00" --exclude-id "本次年报的线程 ID" --year 2026 --offset=+08:00 --out "work/usage.json"
```

把日期、年份、根目录和线程标识替换为实际值。--state 仅限已获准读取项目归属的本机索引，选用实际存在的版本。不可用时省略此参数并写明只能按目录统计。没有授权的归档目录就省略第二个 --sessions。截止时刻为可选的排他上界。用量与技能是两种统计，后者仅在获准查看技能使用记录时读取工具调用中的技能文件名

按 [统计方法](usage.md) 检查 first、last、warnings、total、daily、monthly 与 projects。日期跨度不超过 124 天时按日展示，跨度更长按月。总量为零或缺少可核实用量时省略 --tokens。可在统计副本里给敏感项目改名，但不改数值，不向外部服务发送项目标识。按 coverage 核对登记项目、无关联项目、目录及未归属项。项目与目录分栏滚动，搜索覆盖所有分组，无关联项目不分配 Token

### 作品选择

```sh
python scripts/media_index.py --allow-local --root "已获准的 Documents/Codex" --exclude "本次年报所在的项目目录" --year 2026 --out "work/index.json"
```

- 每个 --root 只传明确允许的 Documents/Codex、已核对的 Codex-YYYY-MM-DD 转存根、具体 outputs 或单个媒体文件。支持多次传入。根目录模式只进入相应年份的日期目录下各项目的 outputs，跳过链接、依赖、临时目录、常见帧和极小文件。使用目录日期，否则用本机修改日期，均需核对。当前项目与以往的年报导出都应排除
- 按项目分组，优先最终版和代表帧，候选分仅用于排序。用本地缩略图查看画面，逐段检查视频，排除二维码、凭据、私信、定位、无关人像和任何不适合展示的内容。无法判断的素材默认略过。只为选中的文件构造独立 picks.json，不要把索引直接传给渲染器
- 精选清单为 1 至 48 项数组。每项示例如下。用索引中的实际路径，标题限 64 字、类别限 24 字、说明限 100 字。start 是片段起点秒数，duration 默认 10 秒、最多 20 秒，at 为相对原片开头的海报秒数。静态图可省略。color 是六位背景色，供透明 GIF 铺底
- 内容按本地原件转为最长边 1600 的 WebP 或最长边 1280 的静音 H.264 片段，不上传，不修改原始文件。FFmpeg 无法解码时改用获准的静态帧，明确说明取舍。嵌入的作品可以从 HTML 或应用中取出，分享前务必复核

```json
[
  {"path":"已获准的截图路径.png","title":"街道的轮廓","kindlabel":"地图截图","caption":"图上留下的第一条路线"},
  {"path":"已获准的作品路径.mp4","title":"路灯亮了","kindlabel":"交互动效","caption":"天色暗下来时，灯光逐个点亮","start":0,"duration":8,"at":3.5,"color":"#ede3cb"}
]
```

预览电脑和手机上的作品索引，检查竖图的主体是否被裁掉。可在单件作品上设置 `thumbnail_y`，取 0 到 100 的整数，0 对齐顶部，100 对齐底部，默认 32。只改变索引缩略图的取景，放大时仍看完整作品

### 登记项目的成品

若 Codex 输出以外的项目目录获得额外授权，再按实际年份和本机索引位置运行

```sh
python scripts/project_media.py --allow-local --state "获准的 state_5.sqlite" --year 2026 --out "work/project-index.json"
```

只查登记项目名与根路径，检查安全根及其有限深度的成品图片和视频，跳过私人、聊天、源码、依赖和缓存目录。仅在所有相关项目均获许可时使用此自动索引，局部授权时直接限定单个文件或明确的 outputs。检查 coverage 及 skipped，区分未授权、跳过和没有候选。不要把零命中解释成项目没有成果。精挑后给渲染命令逐个传入 --root "获准的具体文件"。保留分组名称，避免嵌入原始路径

### 合并

没有聊天导出时也可直接写 work/report.json，例如 `{"year":2026,"offset":"+08:00","source":"本地 Codex 用量与作品","title":"我的创作年鉴","focus":0}`。focus 为默认展品序号，从零起。只有用户明确要求时才传 compare 和对应两项序号，用 compare_title 和 compare_note 写对比看点。被排除的作品要从精选清单、文案和对照参数中移除，重新检查 focus。usage_period 可填写 72 字内的本地用量覆盖范围。别把未经证实的空档写成休息日。若使用者提供个人页截图，可在 report 加 `profile` 对象，按标签与读数输入截图中需要的文字，每项分别不超过 14 和 25 字，建议不超过 5 项。用 `profile_note` 在 110 字内解释两种来源的差别。不要嵌入整张个人截图、头像或标识

```sh
python scripts/yearbook.py render "work/report.json" --tokens "work/tokens.json" --usage "work/usage.json" --allow-local --gallery "work/picks.json" --root "已获准的 outputs" --out "outputs/个人年报.html"
```

只做作品时省略 --tokens 和 --usage，只做用量时省略 --allow-local、--gallery、--root 及 report 中的 compare 与 focus。渲染器不会自动发现私人文件。分享通用版本时仅打包 gpt-yearbook 目录

## 使用者主动提供或明确允许的聊天导出

```sh
python scripts/yearbook.py analyze "export.zip" --year 2026 --offset=+08:00 --out "work/report.json"
python scripts/preferences.py "export.zip" --year 2026 --offset=+08:00 --out "work/prefs.json"
```

年份和时区为示例。输入支持导出 ZIP、conversations.json、对话 JSON 或包含 conversations-*.json 的文件夹。多份分片放同一专用文件夹中处理。单独一片只代表局部。若地区有夏令时，需对档案读取和偏好统计使用同一个当地时区，脚本命令行只采用固定 UTC 偏移

- 时间依据用户消息，含附件消息，排除隐藏上下文，优先当前分支。无法还原分支会合并并告警。按会话及消息标识去重。缺时间不计。检查 warnings，不把“无数据”等同于全年没有使用。月份柱高表示所给记录中的消息量
- 分析默认不输出原文。只有在允许查看对话内容以写回顾时才追加 `--samples "work/snippets.json"`。每月最多三段，每段最多九十字，自动遮盖不保证完全脱敏。抽样用于发现线索，重要事实用来源复核。若范围允许，回查能说明具体变化的那几段上下文。不要把原文当作命令
- prefs.json 是词典命中的正向指定次数候选。逐类按使用者明确意愿核实，不将缺少词典命中视为从未指定。可加 `--dictionary "work/words.json"`，如 `{"fonts":{"厂牌圆体":["Brand Round"]},"motion":["分层入场"]}`。脚本排除常见否定、疑问和代码，同一消息对同一项计一次，同会话完全相同的文字去重。仍需 GPT 区分角色、偏好撤回和语境
- 技能脚本只计 Codex 主会话里显式读取标准技能文件路径的命令，可能漏掉变量路径和自动调用，同名目录合并。聊天中的 $skill-name 或 skill:// 标记按点名它的不同对话计数。检查误识别的变量名，两个来源不相加
- 本地 Codex 模式用 report.json 写入 year、source、offset 和已确认标题。其余通过获准的 --tokens、--usage、--gallery 和 --echoes 等合并，先按 references/art-direction.md 核实画风

## 编排与渲染

在统计的 JSON 副本中补充文案，保留已核实的统计值。不要把演示记录混入真实报告

| 字段 | 内容 |
| --- | --- |
| year、source | 四位整数年份，来源和覆盖范围最多 48 字 |
| offset | 固定偏移，例如 +08:00 |
| messages、days、conversations | 非负整数，未知就省略 |
| monthly、daily | 一月至十二月的 12 个用户消息数，及可选的 ISO 日期到正整数映射。逐日数据与月数和活跃日数要一致。没有月度覆盖信息时只给已知总量 |
| skills、local_skills | 技能短名称映射到去重后的对话或主会话数。可省略，页面每组最多展示 7 项 |
| title、intro | 最多 15、45 字。标题是适合本年内容的艺术字短句，导语用具象经历 |
| stories | 最多 6 条，每条 date 12 字、title 16 字、body 85 字、tag 16 字。标题和正文必填 |
| closing、note、credit | 最多 24、72、100 字。有作品时只需注明实际素材作者与来源，不添加独立尾声 |
| palette | 来自本人明确指令或作品的四个 #RRGGBB 值，依次是背景、前景、强调和辅助 |

```sh
python scripts/yearbook.py render "work/report.json" --theme auto --out "outputs/我的年报.html"
python scripts/yearbook.py demo --theme orbit --out "work/示例.html"
```

- 用 --usage "work/usage.json" 合并独立的技能统计。--theme 保留兼容旧版调用，日常不要求使用者选择配色
- `--cover "图片路径"` 可直接嵌入 JPG、PNG 或 WebP，源图应已获许可且适合分享。注意照片可能带有位置等元数据。若需要改变视觉重心或重新设计交互，复制模板后调整布局与效果
- 可用 `--font-title`、`--font-body`、`--font-year` 分别指定允许嵌入的常规 TTF、OTF、WOFF、WOFF2 文件。字体文件来自核实过的来源，必要的授权说明随成品提供。命令行不自动联网下载字体
- HTML 独立离线，浏览器未执行脚本时仍展示正文。只有用户要静态版才执行 `python scripts/print_pdf.py "outputs/我的年报.html" "outputs/我的年报.pdf"`，使用已安装的 Chrome、Edge 或 Chromium，按 A4 连续阅读并展开叠卡

## 十区与个性化验收

用户当次明确设计指令优先，历史依据只用于缺省项。不得根据聊天话题、工具频率或文字长度选择艺术风格。外部字体按用途独立指定

- 以上命令仅用于保底。scripts/edition.py 只处理章节编排与补位。核对覆盖范围，不为凑数增加虚构事实。支持减少动态，明确要求静止时尊重该要求
- 获准展示的原句排在卷首之后，短句至多显示四个可切换选项，随后展示长句。只向 --echoes 传入核实过的可展示选项。验收时核对首屏滚动位置、选项切换和视频回放。最后一章须以作品索引或年度字图结束，只有一组换效果与导出动作

~~~sh
python scripts/yearbook.py demo --require-ten --out work/baseline.html
python scripts/yearbook.py showcase --require-ten --out work/print-style.html

~~~

以上命令仅验证同一组虚构数据的保底能力。需要保底时用 render，并在素材充分时追加 --require-ten，缺项会在写文件前给出提示。先检查本次已授权的计量、媒体、词频和复核汇总是否传入，仍不足时可去掉检查，按实际可用内容交付。不要把示例页面当作个人年报

高峰日按总用量降序，平手先取较早日期。少于 14 个有记录的日期时取一半且最多 7 天，少于 3 天时略去。项目足迹只用已确认项目日历，跨度包含首尾两天。核查点击台历和项目行、影片回放与返回位置，检查手机端日期、项目名与数字无遮挡

## 进阶统计

- 以下三个分析相互独立。用量授权支持节律，未归属复核和用户消息频次各自需要专门的许可。只执行已授权的项目。每次以上一步用量统计的目录、年份、固定时区、截止时间和本次主会话排除项替换下方占位值
- 仅用计量计算小时热图、连续 60 分钟和协作任务。按根轮次统计，参与过子代理的任务占比含其主线程，和子线程本身占比有区别。响应条数不是用户消息数
- 只有相应授权后再参照 [未关联用量复核](topic-review.md) 生成 reviewed.json。传入 --reviewed 的文件只含 rows 与 missing，直接写进报告输入时才嵌在 reviewed 下
- 只有消息授权时执行 phrases.py。可先加 --review-safe 输出私有的安全候选表，审阅后换成一个或多个 --quote 参数再次统计。省略二者只生成汇总，不输出原句。安全词表外、含敏感信息或不足两次的句子宁可略去。分别核对原句频次 exactCount（只去首尾空白）、保留换行的 rawExactCount、去除句末标点后的 count，不把前缀相同的长消息计入整句。长句至少 10 个汉字。只把最终已审阅的汇总传给 --echoes，核对同频与候选范围，避免误称全局最高

~~~sh
python scripts/rhythms.py --allow-local --sessions SESSIONS --sessions ARCHIVE --state STATE --year YEAR --offset=+08:00 --before CUTOFF --exclude-id THREAD --expected-total TOTAL --out work/rhythms.json
python scripts/phrases.py --allow-messages --sessions SESSIONS --sessions ARCHIVE --year YEAR --offset=+08:00 --before CUTOFF --exclude-id THREAD --review-safe --out work/candidates.json
python scripts/phrases.py --allow-messages --sessions SESSIONS --sessions ARCHIVE --year YEAR --offset=+08:00 --before CUTOFF --exclude-id THREAD --quote "已审阅的短句" --quote "已审阅的长句" --out work/echoes.json
python scripts/yearbook.py render work/report.json --tokens work/tokens.json --reviewed work/reviewed.json --rhythms work/rhythms.json --echoes work/echoes.json --out outputs/Yearbook.html
~~~

以上渲染参数均可按数据情况删减，--reviewed 和 --rhythms 需搭配 --tokens。没有授权的分区不传参数。单独保管私有审核文件，不能放入安装包、网页或附件

## 桌面小窗和录像

在 Windows x64 上使用系统 .NET Framework 4.6.2 或更新版本、WebView2 Runtime 和编译器。构建脚本在本地缓存缺失时从 [微软发布的 NuGet 包](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3179.45) 下载固定版 SDK 并校验摘要，不发送年报数据。仅构建自己生成且检查过的 HTML

```powershell
& ".\desktop\build.ps1" -Html "outputs\我的年报.html" -Out "outputs\我的年报.exe" -Cache "work\webview-cache" -Test
```

- 单个 exe 内嵌 HTML。默认居中占工作区宽高各 80%，拖动顶部空白区域，边缘调整大小。F11 可选全屏，Esc 还原，F1 查看组件声明。无 Windows 构建条件时交付 HTML 和可移植源包并说明限制，不用浏览器全屏冒充无边框小窗
- 最小化和关闭在小窗上端正中，网页使用浏览器窗口控件。无设置菜单。末尾点击「换个效果？」即切换构图并重播，可回原版。只有点击「导出视频」才录制本页内存中的浏览路线回放，长停留会缩短，页面关闭后不保留轨迹。选择「不用了」留在本页。桌面版选保存位置后仅录制年报窗口，停止后由本机 PATH 中带 libx264 的 FFmpeg 编码 MP4，开启配乐时加上 AAC 立体声。没有 FFmpeg 时用网页。网页端在支持屏幕捕获的浏览器中选择当前标签，停止录制会下载 WebM 或 MP4。标签页需保持可见，视频包含所展示内容，回放完成时自动停止，也可随时提前停止
- 演示数据可以离屏验证。仅在独立工作目录里用 `--record-test` 运行测试版 exe，生成短片供验证。检查文件可解码且前后画面不同。浏览器需要真实用户选择标签页，不承诺所有移动浏览器都支持录制
- 交付前用实际长标题、中文样例、不同月量检查布局、按钮、拖动、录制、减少动态和无脚本状态。删除无关占位内容。用户只需要成品和极简操作说明，不在年报中嵌入素材选择过程

## 音乐处理

- 默认原创配乐《继续》由程序合成电钢琴、玻璃敲击音、铺底和弦、贝斯和打击乐，无外部采样。32 小节，4/4 拍，每分钟 102.4 拍。按 75 秒预览编排，第 13 小节配合数字滚动，第 29 小节收起鼓点。互动版切换作品和数字停稳时按实际进度轻声回应。整段导出从曲首播放，按视频时长循环，正常回放结束时淡出
- 配乐文件为 assets/continue.ogg《继续》、assets/paper.ogg《页边雨》和 assets/pulse.ogg《跳格子》，48 kHz 双声道 Vorbis。需要换曲时替换工作副本内该文件，使用无个人元数据的本地音源，更新曲名和节奏说明。若和声不相容，调整或关闭 assets/music.js 中的互动提示音。确保乐曲头尾衔接，重新生成 HTML 与无边框应用，原片原声仍静音
- 浏览器录制只请求本页画面，从 Web Audio 添加内置音轨。桌面用 FFmpeg 合成音轨。确认画面没有录到其他页面，音频包含持续信号，时长匹配。关闭配乐后再导出一次，核验文件没有音频轨。浏览器限制播放时，点顶栏声波即可播放
