<p align="center"><a href="README.md">简体中文</a>　·　<strong>日本語</strong>　·　<a href="README.en.md">English</a></p>

[![AI Yearbook · ページから飛び出した吹き出しを押さえながら歩く年鑑](https://raw.githubusercontent.com/Flapflops3/AI-Yearbook/refs/heads/main/.github/cover.png)](https://flapflops3.github.io/AI-Yearbook/ja.html)

<h1 align="center">AI と過ごした一年</h1>

<p align="center">いろいろな人の一年を見たあとは、自分と AI の一年を振り返ってみませんか</p>

<p align="center">
  <a href="https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip"><strong>ツールキットをダウンロード</strong></a>　·　
  <a href="https://flapflops3.github.io/AI-Yearbook/ja.html"><strong>全10ページのサンプルを見る</strong></a>　·　
  <a href="https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4">81秒でわかる使い方（中国語）</a>
</p>

何か月もかけて手直しした作品や、AI に何度も送ったひと言を覚えていますか

一年分の会話やプロジェクト、作品を、音楽を聴きながらスクロールして楽しめる年鑑にまとめます。見て回った様子を動画にも残せます。上の表紙を押すと、ファイルをアップロードせずに試せます。サンプルのプロジェクト、作品、数値はすべて架空のものです

**言語の選び方**　オフライン版はブラウザの言語に合わせて起動します。「画面と年鑑の言語」で日本語、簡体字中国語、英語を選ぶと、操作画面と保存する年鑑の両方に反映されます。引用文と作品名は原文のままです

## ZIP ファイルを Codex にドラッグ

**手順 1**　[AI-Yearbook.zip](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip) をダウンロードします。解凍せずに Codex の新しいチャットにドラッグして、次のひと言を送ります

> これを使って私の年鑑を日本語で作って

**手順 2**　今回使ってよい資料を選びます。利用状況の集計だけに絞ることも、作品やよく話すテーマ、何度も送った言葉を加えることもできます。作品を参考にしてよいか、年鑑に掲載してよいかは別々に指定できます

<p>
  <img width="49%" src="media/codex.webp" alt="ツールキットをチャットにドラッグして年鑑の作成を依頼する画面">
  <img width="49%" src="media/scope.webp" alt="アシスタントが読み取ってよい資料と年鑑に掲載してよい内容を選ぶ画面">
</p>

**手順 3**　アシスタントから受け取った HTML ファイルを開き、スクロールしながら気になるページで手を止めてみてください。最後に、ポスター、個人情報を伏せた版、閲覧の様子を収めた動画を保存できます

ドラッグできない場合は、パソコン上の ZIP ファイルのパスを Codex に送ってください。友人に紹介するときはツールキットだけを渡せば、それぞれのアカウントで使う資料を選べます

## 一人ひとり違う年鑑ができる理由

アシスタントは、あなたのアカウントで実際に参照できる情報、あなたが選んだ作品、利用を許可した記録をもとに、年鑑を一からデザインします。どんな出来事を取り上げるか、最初にどの画像を見せるか、文字をどう表示し、どこで動きを止めるかも、その年の内容に合わせて決めます。あらかじめスタイルを選んだり、デザインの指示を書いたりする必要はありません

[制作ガイド](gpt-yearbook/references/art-direction.md)には、仕上がりの確認方法も記載しています。アシスタントは基本版と見比べながら、数値、読みやすさ、アニメーション、操作性を確かめ、スマートフォンでの表示も確認します。ウェブページを作れない環境でも、ツールキットに入っているオフライン版をそのまま開けます

## 全10ページの見どころ

[![架空のデータで作った全10ページの年鑑を開く](media/cover.webp)](https://flapflops3.github.io/AI-Yearbook/ja.html)

### いちばんよく送ったひと言

下の画面の例では、作者は17件の会話で「继续」（続けて）と24回送り、最多で3回連続して使いました。あなたが原文の掲載を許可したときだけ、年鑑に実際の言葉が載ります

![「继续」が24回登場したことを示すページ](media/phrase.webp)

### トークンを最も多く使ったプロジェクト

数字がゼロから勢いよく回り、ひと桁ずつ順に止まります。プロジェクトを選ぶと、いつ利用が集中したかを確認できます

![トークン数がひと桁ずつ止まる様子とプロジェクトの順位](media/token-roll.gif)

サンプルでは「手描きの路地地図」（巷口手绘地图）が全体の36.90%を占めています。[集計方法](gpt-yearbook/references/usage.md)では、プロジェクトの記録に基づく分、ディレクトリ別にまとめた分、推定した分、帰属先が不明な分を区別します。トークン数の集計には利用記録が必要です。チャットのエクスポートしかない場合は、実際のメッセージ数や活動の分布を表示します

### 一年でいちばん忙しかった日

<p>
  <img width="49%" src="media/rhythm.webp" alt="活動が集中する時間帯を示す時間別ヒートマップ">
  <img width="49%" src="media/peaks.webp" alt="利用量の多かった日をカレンダーで確認する画面。サンプルでは上位7日間で年間利用量の約43%を占める">
</p>

ヒートマップを開くと、よく作業している時間帯がわかります。利用量が多かった上位7日間から気になる日を選んで、カレンダーをめくってみてください

### 長く続けたプロジェクトとよく使ったスキル

![3つのプロジェクトで作業した日と最長連続日数](media/projects.webp)

![各スキルのファイルを読み込むよう要求したメインセッション数によるランキング](media/skills.webp)

プロジェクトの履歴には、作業しなかった期間も空白のまま残ります。スキルの順位は、該当するスキルファイルの読み込みを要求したメインセッションの数で決まります。同じメインセッションで何度要求しても、スキルごとに1回と数えます

### 最後のページは作品のために

![3点の作品と、演出の変更、ポスター作成、個人情報を伏せた版の保存、動画の書き出しを選べる画面](media/works.webp)

作品を開くと、細部まで見られます。「別の演出を試す」で見せ方を変えられます。録画時はブラウザの案内に従って年鑑のタブを選んでください。BGM も残したい場合は、年鑑の音楽スイッチをオンにします。録画の可否や書き出し形式はブラウザによって異なります

## Codex を使わずに作る方法

[AI-Yearbook.zip](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip) を解凍し、ブラウザで **Yearbook-Local.html** を開きます。[ChatGPT からエクスポートしたデータ](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data)の ZIP ファイルか、会話の JSON ファイルをドラッグしてください。ChatGPT から取得した ZIP は解凍せずに使えます

![オフライン版で会話ファイル、対象年、よく話すテーマ、よく送る言葉、表紙画像を選ぶ画面](media/offline.webp)

**すぐに年鑑を読みたいとき**　「年鑑を保存」を押すと、音楽や操作機能を残した全10ページのオフライン版を保存できます。テーマ、よく送る言葉、表紙画像の指定は任意です。画像は元の縦横比で表示されます

**自分の GPT にデザインを頼みたいとき**　「統計を JSON で保存」を押し、保存した集計ファイルとツールキットを、ファイルを扱えるアシスタントに渡します。集計ファイルに残るのは数値だけです。会話の原文、テーマ、作品、アカウント情報、ファイルのパスは含まれません。統計だけを渡せば、元の会話はパソコンの中に置いたままにできます

| 利用環境 | はじめ方 |
| --- | --- |
| Codex で使う、または友人に紹介する | [ツールキット一式](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook.zip) |
| スキル用のディレクトリがすでにある | [スキル単体](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/gpt-yearbook.zip) · 解凍後は `gpt-yearbook` フォルダをそのまま使います |
| ブラウザだけで使う | [インストール不要のオフライン版](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/Yearbook-Local.html) |
| DSH、Claude Code などのコーディング支援ツール | [DSH](gpt-yearbook/references/dsh.md) · [汎用 JSON と JSONL](gpt-yearbook/references/agents.md) |
| ファイルを扱えるウェブ版 GPT | [使い方](gpt-yearbook/START.md) · [カスタム GPT 用の指示](guides/custom-gpt.txt) |
| Windows の小型ウィンドウ | [ビルド方法](gpt-yearbook/references/run.md) · [枠なしウィンドウのソースコード](gpt-yearbook/desktop) |

**共有前の確認**　個人用の HTML、ポスター、動画には、実際に送った言葉やプロジェクト名、作品が含まれることがあります。個人情報を伏せた版にも、対象年、おおよその合計、相対的な傾向が残ります。会話のエクスポートをオンラインのアシスタントに渡すと、選んだデータがそのサービスに送られます。すべてオフラインで済ませたいときはローカル版を使ってください

## 動画とソースコード

[![「AI と過ごした一年」の使い方を紹介する81秒の動画をダウンロード](media/film.webp)](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4)

[使い方の動画をダウンロード](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Walkthrough.mp4) · [架空のデータで作ったサンプルをダウンロード](https://github.com/Flapflops3/AI-Yearbook/releases/latest/download/AI-Yearbook-Demo-ja.html) · [リリースファイルを見る](https://github.com/Flapflops3/AI-Yearbook/releases/latest)

<details>
<summary>ソースからビルドしてテストする</summary>

Python 3.10 以上を使い、リポジトリのルートで次のコマンドを実行します。テストで圧縮済みのセッションデータを読み込むために `zstandard` が必要です

```sh
python build.py
python -m pip install zstandard
python -m unittest discover -s tests
python gpt-yearbook/scripts/yearbook.py showcase --require-ten --out dist/sample.html
```

コマンドラインで生成する場合は、既定でシステムの言語に従います。ツールキットや `render`、`showcase` コマンドに `--lang ja`、`--lang en` または `--lang zh-CN` を付けると、出力言語を指定できます

`dist` ディレクトリに ZIP ファイルが2つと、インストール不要のウェブページが生成されます。自分でページを作る場合は、次のコマンドで年鑑の内容だけを取り出せます

```sh
python dist/AI-Yearbook.zip conversations.json --facts-out dist/facts.json
```

まず `dist/facts.json` を確認し、年鑑への掲載を許可したデータだけを残します。自作のウェブページにデータを埋め込む場合は、`my.html` に `<!--YEARBOOK:DATA-->` を1か所だけ記述してから、次のコマンドを実行します

```sh
python gpt-yearbook/scripts/author.py --page my.html --facts dist/facts.json --out dist/custom.html
```

スクリプトは HTML の特殊文字をエスケープし、プレースホルダーを ID が `yearbook-data` の JSON データブロックに置き換えます。ブロックより後で `JSON.parse(document.getElementById('yearbook-data').textContent)` を使ってデータを読み取れます。ページの構成は自由です

[ローカルデータと必要なツール](gpt-yearbook/references/run.md) · [フォントの出典とライセンス](gpt-yearbook/assets/fonts/SOURCES.txt) · [Windows WebView2 に関する表記](gpt-yearbook/desktop/WebView2-NOTICES.txt)

</details>
