<p align="center"><a href="README.md">简体中文</a>　·　<a href="README.ja.md">日本語</a>　·　<strong>English</strong></p>

[![AI Yearbook · A walking yearbook trying to tuck two chat bubbles back between its pages](https://raw.githubusercontent.com/Flapflops3/AI-Yearbook/refs/heads/main/.github/cover.png)](https://flapflops3.github.io/AI-Yearbook/en.html)

<h1 align="center">My Year with AI</h1>

<p align="center">You’ve seen everyone else’s year in review. Now look back at your own year with AI</p>

<p align="center">
  <a href="https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip"><strong>Download the toolkit</strong></a>　·　
  <a href="https://flapflops3.github.io/AI-Yearbook/en.html"><strong>Browse the ten-page sample</strong></a>　·　
  <a href="https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4">Watch the 81-second walkthrough in Chinese</a>
</p>

Rediscover the project you spent months revising and the phrase you kept typing into chat

Turn a year of conversations, projects and creative work into an interactive yearbook you can scroll through, listen to and record. Select the cover above to try it without uploading anything. All the projects, artwork and figures in the sample are fictional

**Choose your language**　The offline creator starts in your browser’s language. Use **Interface and yearbook language** to choose English, Japanese or Simplified Chinese. The setting applies to the controls and the yearbook you save. Quotes and the names of your work stay in their original language

## Drop the ZIP into Codex

**Step 1**　Download [AI-Yearbook.zip](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip). Drag it into a new Codex conversation without unzipping it, then send this message

> Use this to make my yearbook in English

**Step 2**　Choose what the assistant may use this time. You can stick to usage statistics or include your work, recurring topics and phrases you often type. You decide separately whether the assistant may refer to a piece and whether it may show it in your yearbook

<p>
  <img width="49%" src="media/codex.webp" alt="Dropping the toolkit into a conversation and asking for a yearbook">
  <img width="49%" src="media/scope.webp" alt="Choosing what the assistant may read and what it may display">
</p>

**Step 3**　Open the HTML file your assistant gives you. Scroll at your own pace and pause on any page you like. At the end, save a poster, a redacted copy or a video of your visit

If drag and drop is unavailable, send Codex the path to the ZIP on your computer. To share the tool with a friend, forward just the toolkit. They can choose their own material in their account

## Why every yearbook looks different

Your assistant designs the yearbook from scratch using the context it can access in your account, the work you select and the records you authorize. Your material shapes the story, the first image you see, how the text appears and where the motion pauses. You can get started without choosing a style or writing a design brief

The [creative guidelines](gpt-yearbook/references/art-direction.md) also explain how to check the finished yearbook. The assistant compares it with a baseline version to verify the figures, readability, motion and interactions, then checks the layout on a phone screen. If the assistant can’t build a webpage in your environment, the toolkit includes an offline version you can open directly

## Inside the ten pages

[![Open the ten-page interactive yearbook with fictional sample data](media/cover.webp)](https://flapflops3.github.io/AI-Yearbook/en.html)

### The phrase you typed most

In the screenshot below, the author typed “继续” (“Keep going”) 24 times across 17 conversations, with a longest streak of three in a row. Your yearbook only quotes your words if you allow it

![The most frequent phrase page shows 24 instances of 继续](media/phrase.webp)

### Which project used the most tokens

The counter rolls up from zero, one digit settling after another. Select a project to see when its usage peaked

![An animated token counter and project ranking](media/token-roll.gif)

In the sample, “Alley Sketch Map” (“巷口手绘地图”) accounts for 36.90% of token usage. The [counting method](gpt-yearbook/references/usage.md) distinguishes usage linked to project records, grouped by directory, inferred or left unassigned. Token counts require usage logs. With only a chat export, the yearbook shows your actual message counts and activity patterns

### Your busiest days

<p>
  <img width="49%" src="media/rhythm.webp" alt="An hourly heatmap highlights the most active times of day">
  <img width="49%" src="media/peaks.webp" alt="Calendar pages for the seven busiest days, which account for about 43% of annual usage in the sample">
</p>

Explore the heatmap to find the hours you tend to work. Then pick one of your seven busiest days to turn to its calendar page

### Your longest-running projects and most-used Skills

![Timelines for three projects showing active days and the longest streak for each](media/projects.webp)

![Skills ranked by the number of main sessions that requested each Skill file](media/skills.webp)

Gaps between workdays remain visible on the timelines. The Skill ranking counts distinct main sessions that requested a read of each Skill file. Repeated requests in the same main session count once per Skill

### The last page is for your work

![Three featured works with controls to change the effect, make a poster, save a redacted copy and export a video](media/works.webp)

Open a piece for a closer look. Select **Try another effect** to change the presentation. When your browser asks what to record, choose the yearbook tab. Turn on music in the yearbook to include the soundtrack. Recording options and export formats depend on your browser

## Use it without Codex

Extract [AI-Yearbook.zip](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip) and open **Yearbook-Local.html** in your browser. Drop in a [ChatGPT data export](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data) ZIP or a conversations JSON file. You can leave the ChatGPT export zipped

![The offline page lets you choose a conversation file, year, recurring topics, frequent phrases and cover image](media/offline.webp)

**To read your yearbook right away**　Select **Save yearbook** to save a ten-page offline webpage with music and interactive features. Topics, frequent phrases and a cover image are optional. Images keep their original proportions

**To have your GPT redesign it**　Select **Save statistics as JSON**. Give the summary and toolkit to an assistant that can work with files. The summary contains numbers only. It excludes chat text, topics, creative work, account details and file paths. If you share only the statistics, the original conversations can stay on your computer

| Your setup | Where to start |
| --- | --- |
| Codex or sharing with a friend | [Full toolkit](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip) |
| An existing Skills directory | [Standalone Skill](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/gpt-yearbook.zip) · Keep the `gpt-yearbook` folder intact after extracting |
| Browser only | [Download the offline page](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/Yearbook-Local.html) · No installation required |
| DSH, Claude Code and other coding assistants | [DSH](gpt-yearbook/references/dsh.md) · [Generic JSON and JSONL](gpt-yearbook/references/agents.md) |
| A GPT on the web that can work with files | [Getting started](gpt-yearbook/START.md) · [Custom GPT instructions](guides/custom-gpt.txt) |
| Compact Windows app | [Build guide](gpt-yearbook/references/run.md) · [Source for the borderless window](gpt-yearbook/desktop) |

**Check before sharing**　Your HTML file, poster and video may include direct quotes, project names and creative work. A redacted copy still shows the year, approximate totals and relative trends. If you give an online assistant a chat export, that service receives the data you select. Use the local webpage to keep the whole process offline

## Video and source code

[![Download the 81-second walkthrough of My Year with AI](media/film.webp)](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4)

[Download the walkthrough](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4) · [Download the fictional sample](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Demo-en.html) · [View release files](https://github.com/Flapflops3/AI-Yearbook/releases/latest)

<details>
<summary>Build from source and run the tests</summary>

Use Python 3.10 or later and run these commands from the repository root. The compressed session samples in the tests require `zstandard`

```sh
python build.py
python -m pip install zstandard
python -m unittest discover -s tests
python gpt-yearbook/scripts/yearbook.py showcase --require-ten --out dist/sample.html
```

The command-line generator follows your system language by default. Add `--lang en`, `--lang ja` or `--lang zh-CN` to the toolkit or the `render` or `showcase` command to choose the output language

The build writes both ZIP files and the standalone webpage to `dist`. To design your own page, extract just the yearbook content with this command

```sh
python dist/AI-Yearbook.zip conversations.json --facts-out dist/facts.json
```

Review `dist/facts.json` and keep only the data approved for the yearbook. To embed it in a page you designed, put `<!--YEARBOOK:DATA-->` in `my.html` exactly once, then run

```sh
python gpt-yearbook/scripts/author.py --page my.html --facts dist/facts.json --out dist/custom.html
```

The script escapes HTML-sensitive characters and replaces the placeholder with a JSON data block whose ID is `yearbook-data`. Anywhere after the block, read the data with `JSON.parse(document.getElementById('yearbook-data').textContent)`. You can structure the rest of the page however you like

[Local data and dependencies](gpt-yearbook/references/run.md) · [Font sources and licenses](gpt-yearbook/assets/fonts/SOURCES.txt) · [Windows WebView2 notices](gpt-yearbook/desktop/WebView2-NOTICES.txt)

</details>
