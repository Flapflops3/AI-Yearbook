<p align="center"><strong>简体中文</strong>　·　<a href="README.ja.md">日本語</a>　·　<a href="README.en.md">English</a></p>

[![AI Yearbook · 一本边走边把对话气泡往书页里塞的年鉴](https://raw.githubusercontent.com/Flapflops3/AI-Yearbook/refs/heads/main/.github/cover.png)](https://flapflops3.github.io/AI-Yearbook/?lang=zh-CN)

<h1 align="center">我和 AI 的这一年</h1>

<p align="center">看了这么多年度报告，想不想看看自己和 AI 的这一年</p>

<p align="center">
  <a href="https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip"><strong>下载工具包</strong></a>　·　
  <a href="https://flapflops3.github.io/AI-Yearbook/?lang=zh-CN"><strong>在线翻看十页样本</strong></a>　·　
  <a href="https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4">81 秒使用演示</a>
</p>

哪件作品让你反复改了好几个月，哪句话你对 AI 说了又说

把这一年的对话、项目和作品做成一本能滚动、能听、能录下来的互动年报。点开上面的封面就能试，样本里的项目、作品和数字都为演示虚构，无需上传文件

**选择语言**　用中文、日语或英语向 Codex 提出请求，年报会跟随当前对话的语言。也可以直接指定输出语言。离线网页默认使用浏览器语言，可用「界面与年报语言」切换，预览和保存结果会一起切换。原话和作品名保留原文

## 把压缩包拖给 Codex

**第一步**　下载 [AI-Yearbook.zip](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip)，原样拖进 Codex 的新对话，发一句

> 用这个做我的年报

**第二步**　选择这次允许使用的资料。可以只看用量，也可以加入作品、常聊话题或常发的原句。允许参考作品和允许把作品放进年报可以分开选

<p>
  <img width="49%" src="media/codex.webp" alt="操作示意，将工具包拖进对话并发送请求">
  <img width="49%" src="media/scope.webp" alt="授权示意，选择可读取和可展示的内容">
</p>

**第三步**　打开助手交给你的 HTML，滚动翻看。喜欢哪一页就停下来，最后可以保存海报、脱敏版或这次浏览的视频

如果不能拖放，也可以把 ZIP 在本机的路径发给 Codex。想推荐给朋友，转发工具包就够了，由对方在自己的账号里选择资料

## 为什么每个人拿到的年报会不一样

你账号里的助手会结合它实际看得到的上下文、你选的作品和获准使用的记录，从零设计这一份年报。哪些事值得讲，先看到哪张图，文字怎样出现，画面在哪里停下来，都由这次的内容决定。无需先选风格，也不用额外写设计要求

[创作说明](gpt-yearbook/references/art-direction.md)里也约定了如何检查成品。助手会对照保底版核对数据、可读性、动效和交互，检查手机上的显示。当前环境无法制作网页时，工具包里还备有可直接打开的离线版

## 十页里有什么

[![打开虚构样本，翻看十页互动年报](media/cover.webp)](https://flapflops3.github.io/AI-Yearbook/?lang=zh-CN)

### 你发得最多的一句话

下图里的作者在 17 段对话中发了 24 次「继续」，最长连发 3 次。只有你允许展示原话时，年报才会引用它

![高频短句的页面，继续出现二十四次](media/phrase.webp)

### 哪个项目用掉的 Token 最多

数字从零快速滚动，每一位错开停下。选一个项目，看看用量在什么时间集中起来

![逐位滚动并停稳的 Token 数字和项目排行](media/token-roll.gif)

示例中「巷口手绘地图」占 36.90%。[统计方法](gpt-yearbook/references/usage.md)区分项目记录、目录、推断和未归属部分。有用量记录才能统计 Token，只有聊天导出时改用真实的消息和活跃分布

### 一年里最忙的几天

<p>
  <img width="49%" src="media/rhythm.webp" alt="小时热力图标出最活跃的时段">
  <img width="49%" src="media/peaks.webp" alt="翻日历查看峰值日，七天用掉全年约百分之四十三">
</p>

点开热力图，看自己常在哪个时段工作。再从用量最高的七天中选一天，翻一页日历

### 坚持最久的项目和常用 Skill

![三个项目的工作日轨迹与最长连续天数](media/projects.webp)

![按读取技能文件的主会话数量排列的 Skill 榜](media/skills.webp)

项目足迹保留中间的空档。Skill 榜按请求读取对应技能文件的主会话数排列，同一主会话只计一次

### 最后一页留给作品

![三件作品的索引，底部可换效果、生成海报、保存脱敏版和导出视频](media/works.webp)

点开作品看细节，用「换个效果？」调整呈现。录制时按浏览器提示选择年报标签页，想保留配乐就打开年报里的音乐开关。导出能力和格式取决于浏览器

## 没用过 Codex 也可以

解压 [AI-Yearbook.zip](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip)，用浏览器打开 **Yearbook-Local.html**，拖入你从 [ChatGPT 导出的数据](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data) ZIP 或对话 JSON。导出的数据 ZIP 无需再解压

![离线网页可选择对话文件、年份、常聊话题、常用短句和封面图](media/offline.webp)

**想直接看年报**　点「保存年报」就能得到十页离线网页，保留配乐和互动。话题、常发短句和封面图都可选，选中的图片按原比例展示

**想让自己的 GPT 重新设计**　点「保存统计 JSON」，把这份汇总和工具包交给支持文件处理的助手。统计文件只保留数字，不含聊天原文、话题、作品、账号或文件路径。只想提供统计时，原始对话可以一直留在本机

| 使用环境 | 入口 |
| --- | --- |
| Codex 及想转发给朋友的用户 | [通用工具包](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip) |
| 已有 Skill 目录 | [独立 Skill](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/gpt-yearbook.zip) · 解压后保留 gpt-yearbook 目录 |
| 只有浏览器 | [单独下载免安装网页](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/Yearbook-Local.html) |
| DSH、Claude Code 和其他编程助手 | [DSH](gpt-yearbook/references/dsh.md) · [通用 JSON 与 JSONL](gpt-yearbook/references/agents.md) |
| 支持文件处理的网页版 GPT | [开始说明](gpt-yearbook/START.md) · [自定义 GPT 指令](guides/custom-gpt.txt) |
| Windows 小窗 | [生成说明](gpt-yearbook/references/run.md) · [无边框窗口源码](gpt-yearbook/desktop) |

**分享前检查一次**　个人 HTML、海报和视频可能含原话、项目名与作品。生成的脱敏版仍保留年份、粗略总量及相对趋势。把聊天导出交给在线助手会让该服务接触你选中的数据，想全程离线就选本地网页

## 短片与源码

[![我和 AI 的这一年，81 秒使用演示，点此下载](media/film.webp)](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4)

[下载演示短片](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4) · [下载虚构样本](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Demo.html) · [查看版本文件](https://github.com/Flapflops3/AI-Yearbook/releases/latest)

<details>
<summary>从源码构建和运行测试</summary>

使用 Python 3.10 或更高版本，在仓库根目录运行。测试中的压缩会话样本会用到 zstandard

```sh
python build.py
python -m pip install zstandard
python -m unittest discover -s tests
python gpt-yearbook/scripts/yearbook.py showcase --require-ten --out dist/sample.html
```

命令行默认跟随系统语言。用 `--lang en`、`--lang ja` 或 `--lang zh-CN` 指定英文、日文或简体中文，适用于工具包、generate.py 和 showcase、render 命令

两个 ZIP 和免安装网页会生成在 `dist` 目录。想自己写页面，可以用这条命令只提取年报内容

```sh
python dist/AI-Yearbook.zip conversations.json --facts-out dist/facts.json
```

先检查 `dist/facts.json`，只保留允许写进年报的数据。如果希望把数据嵌进自己设计的网页，在 `my.html` 中放置一次 `<!--YEARBOOK:DATA-->`，再运行

```sh
python gpt-yearbook/scripts/author.py --page my.html --facts dist/facts.json --out dist/custom.html
```

脚本会把占位符替换成 ID 为 `yearbook-data` 的 JSON 数据块，写入前会对 HTML 中的特殊字符做安全转义。页面可在数据块之后用 `JSON.parse(document.getElementById('yearbook-data').textContent)` 取数，无需遵循固定页面结构

[本地数据与工具依赖](gpt-yearbook/references/run.md) · [字体来源与许可](gpt-yearbook/assets/fonts/SOURCES.txt) · [Windows WebView2 声明](gpt-yearbook/desktop/WebView2-NOTICES.txt)

</details>
