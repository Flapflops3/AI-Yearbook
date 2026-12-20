<p align="center"><strong>AI YEARBOOK</strong></p>

<h1 align="center">我和 AI 的这一年</h1>

<p align="center">看了这么多年度报告，想不想看看自己和 AI 的这一年</p>

<p align="center">
  <a href="https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip"><strong>下载工具包</strong></a>　·　
  <a href="https://flapflops3.github.io/AI-Yearbook/"><strong>在线翻看十页样本</strong></a>　·　
  <a href="https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4">80 秒使用演示</a>
</p>

[![三件光带系列作品分占封面右侧，左侧是年号和年报标题](media/cover.webp)](https://flapflops3.github.io/AI-Yearbook/)

你这一年把最多的 Token 花在了哪个项目上，又把哪句话发给了 AI 二十四次

用你选定的记录和作品，做一本能滚动、能听、能录下来的十页互动年报。上面的封面、下文的项目和数字都用虚构材料演示，点开样本就能试，无需上传文件

## 把压缩包拖给 Codex

**第一步**　下载 [AI-Yearbook.zip](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip)，原样拖进 Codex 的新对话，发一句

> 用这个包做我的年报，沿用我最常用的美术风格

**第二步**　选定这次允许读取的资料。可以只统计用量，也可以让它参考作品、分析明确的审美偏好，或展示高频原句。允许参考一幅画和允许把它放进成品是两项选择

<p>
  <img width="49%" src="media/codex.webp" alt="操作示意，拖入压缩包后发送生成要求">
  <img width="49%" src="media/scope.webp" alt="范围示意，用量、作品、美术偏好、聊天原句分别授权">
</p>

**第三步**　用浏览器打开生成的 HTML。滑到作品索引，选年度海报、保存脱敏版，或把浏览过程录成视频

上图是交互示意。拖放不可用时，把 ZIP 的本地路径发给 Codex 即可。只发附件能否直接开始取决于助手。转给朋友时只要发工具包，个人数据由对方自己选择

## 你的画风从哪来

这位虚构的作者常把细线画成光带，再让大字压在光带上。聊天里还有一句具体的要求

> 我喜欢《星际牛仔》片头的分屏和大字

![把聊天里明确点出的分屏和大字拆成三个画面，左右保留作者的光带](media/split.webp)

把这两条线索合起来，光带保留在作品里，封面上的作品从扇形排列变成分格构图，标题也跟着放大。两版用的是同一批数据和作品

| 线索有限时的保底版 | 结合作者习惯的个人版 |
| --- | --- |
| ![年报保底封面，作品以扇面铺开](media/baseline.webp) | ![年报个人封面，光带与超大标题分屏](media/cover.webp) |

[美术规则](gpt-yearbook/references/art-direction.md)会引导助手核对独立作品中反复出现的线条、取景、字体和动效。只提到片名、讨论剧情或明确否定某种画法时，不据此选择风格。定制后还要和保底版核对内容、可读性和交互

## 十页里有什么

### 你发得最多的一句话

在样本里，作者在 17 段对话中发了 24 次「继续」，最长连发 3 次。短句单独获准后才会展示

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

点开作品看细节，用「换个效果？」调整呈现。录制时按浏览器提示选择年报标签页，想保留配乐就同时共享标签页音频。导出能力和格式取决于浏览器

## 没用过 Codex 也可以

解压 [AI-Yearbook.zip](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip)，用浏览器打开 **Yearbook-Local.html**，选择你从 [ChatGPT 导出的数据](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data) ZIP 或对话 JSON。文件在本地解析，预览后保存成独立 HTML

![离线生成器可选择 ChatGPT 导出文件、年份、审美偏好和可展示的参考图](media/offline.webp)

免安装版也有十页。可单独开启话题、常用短句和明确的美术偏好。浏览器只识别支持的视觉描述，复杂画风可以把代表作和要求交给有看图能力的助手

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

[![我和 AI 的这一年，80 秒配乐字幕演示，点此下载](media/film.webp)](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4)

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

生成的两个 ZIP 和免安装网页位于 dist 目录。用自选数据生成时可运行

```sh
python dist/AI-Yearbook.zip conversations.json --out dist/Yearbook.html
```

[本地数据与工具依赖](gpt-yearbook/references/run.md) · [字体来源与许可](gpt-yearbook/assets/fonts/SOURCES.txt) · [Windows WebView2 声明](gpt-yearbook/desktop/WebView2-NOTICES.txt)

</details>
