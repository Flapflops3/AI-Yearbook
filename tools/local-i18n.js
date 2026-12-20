/* Only the controls and fixed labels are localized. Quoted text, filenames,
   chat exports and numerical summary keys are never sent to a translator. */
const titles=@@TITLES@@;
const locales=['zh-CN','en','ja'];
const browserLanguage=(navigator.language||navigator.languages?.[0]||'en').toLowerCase().split(/[-_]/)[0];
let lang=browserLanguage==='zh'?'zh-CN':browserLanguage==='ja'?'ja':'en';
const say=(zh,en,ja)=>lang==='zh-CN'?zh:lang==='ja'?ja:en;
const phrases={
 title:['这一年 · 本地年报工坊','AI Yearbook · Offline creator','AI 年鑑 · オフライン作成ツール'],
 offline:['离线生成 · 文件留在浏览器里','Offline · Files stay in your browser','オフラインで作成 · ファイルはブラウザー内で処理'],
 language:['界面与年报语言','Interface and yearbook language','画面と年鑑の言語'],
 what:['把 ChatGPT 对话做成有配乐的十页互动年报','Turn your ChatGPT conversations into a ten-page interactive yearbook with music','ChatGPT での会話を、音楽付きで楽しめる全 10 ページの年鑑にまとめます'],
 share:['可以保存海报，也可以录下整个浏览过程','Save a poster or record a video as you browse','ポスターの保存やページ送りの録画もできます'],
 codex:['用 Codex 制作','Create it with Codex','Codex で作る'],
 how:['直接把 AI-Yearbook.zip 拖给 Codex，输入','Drag AI-Yearbook.zip into Codex and type','AI-Yearbook.zip を Codex にドラッグして、次のように入力します'],
 prompt:['用这个做我的年报','Use this to make my yearbook in English','これを使って私の年鑑を日本語で作って'],
 drop:['拖入 ChatGPT 导出的 ZIP 或对话 JSON','Drop your ChatGPT export ZIP or chat JSON','ChatGPT のエクスポート ZIP または会話の JSON をここにドロップ'],
 unpack:['在浏览器自动生成，无需解压','No need to unzip it first','解凍不要でブラウザーから作成できます'],
 choose:['选择 ChatGPT 导出文件','Choose ChatGPT export files','ChatGPT のデータを選択'],
 count:['支持多份 conversations.json · 自动识别年份','Select one or more conversations.json files · Years detected automatically','複数の conversations.json に対応 · 年を自動判定'],
 topics:['显示常聊话题','Show topics I often discuss','よく話したテーマを表示'],
 quotes:['显示重复发过的常用短句，如「继续」「谢谢」','Show short phrases I sent repeatedly, such as “OK” or “Yes”','「はい」「続けて」など、何度も送った短いフレーズを原文で表示'],
 add:['添加封面图','Add a cover image','表紙画像を追加'],
 replace:['更换封面图','Change cover image','表紙画像を変更'],
 art:['选填 · 仅个人版展示这张图片','Optional · Only your personal copy includes this image','任意 · 画像は自分用の年鑑にのみ表示'],
 included:['个人版保留图片，脱敏版不带图','Your personal copy includes the image. The redacted copy leaves it out','自分用には画像を残し、共有用からは除きます'],
 remove:['移除','Remove','削除'],
 years:['有记录的年份','Available years','記録のある年'],
 year:['年份','Year','対象年'],
 make:['生成年报','Create yearbook','年鑑を作成'],
 video:['保存年报后可用浏览器导出视频','Open the saved yearbook in a browser to export a video','保存した年鑑をブラウザーで開くと動画に書き出せます'],
 stats:['也可把统计 JSON 交给 GPT 设计，只含汇总数字','You can also give GPT the statistics JSON for a custom design. It contains aggregate numbers only','集計した数値だけを含む JSON を GPT に渡して、デザインを依頼することもできます'],
 summary:['保存统计 JSON','Save statistics as JSON','統計を JSON で保存'],
 save:['保存年报','Save yearbook','年鑑を保存'],
 preview:['年报预览','Yearbook preview','年鑑のプレビュー'],
 branch:['存在无法定位当前分支的对话，请改用通用包处理','A conversation branch could not be identified. Try the full AI-Yearbook.zip toolkit','現在の会話の分岐を特定できません。AI-Yearbook.zip のツールをお試しください'],
 yearError:['请填写四位年份','Enter a four-digit year','西暦を 4 桁で入力してください'],
 layout:['正在排版','Laying out your yearbook','年鑑のレイアウトを作成中'],
 source:['所给 ChatGPT 记录 · 本机时区','Your ChatGPT export · Local time','取り込んだ ChatGPT の記録 · 端末の現地時刻'],
 chooseError:['请选择一份对话记录','Choose a conversation file','会話ファイルを選んでください'],
 jsonError:['无法解析对话 JSON，请确认文件是否完整','Could not read the conversation JSON. Check that the file is complete','会話の JSON を読み込めません。ファイルに欠損がないかご確認ください'],
 datesError:['文件中没有带有效日期的用户消息，请检查导出记录','No user messages with valid dates were found. Check your export','有効な日付のあるユーザーメッセージが見つかりません。エクスポートした記録をご確認ください'],
 emptyYear:['没有找到这个年份的消息，请从可用年份中选择','No messages for that year. Choose an available year','この年のメッセージはありません。記録のある年を選んでください'],
 imageError:['请选一张 PNG、JPG 或 WebP 图片','Choose a PNG, JPG or WebP image','PNG、JPG、WebP のいずれかの画像を選んでください'],
 imageSize:['封面图请控制在 16 MiB 以内','Choose a cover image of 16 MiB or less','16 MiB 以下の表紙画像を選んでください'],
 imagePixels:['建议选用不超过 4000 万像素的作品','Choose an image of 40 megapixels or less','4,000 万画素以下の画像を選んでください'],
 zipError:['无法读取这个 ZIP，请检查导出文件是否完整','Could not read this ZIP. Check that the export is complete','ZIP を読み込めません。エクスポートしたファイルに欠損がないかご確認ください'],
 jsonSize:['单份对话 JSON 需在 100 MiB 以内，较大的记录可改用通用包','Each conversation JSON must be 100 MiB or smaller. For larger files try the full toolkit','会話の JSON は 1 ファイル 100 MiB までです。大きい場合は AI-Yearbook.zip のツールをお試しください'],
 compression:['暂不支持这种压缩方式，请选择解压后的对话 JSON','This compression format is unsupported. Extract the ZIP and choose the conversation JSON','この圧縮形式には対応していません。解凍して会話の JSON を選んでください'],
 browserZip:['当前浏览器不支持直接解压，请选择解压后的对话 JSON','This browser cannot unpack the ZIP. Extract it and choose the conversation JSON','このブラウザーでは ZIP を直接開けません。解凍して会話の JSON を選んでください'],
 checksum:['ZIP 数据校验未通过，请重新下载导出文件','The ZIP failed its integrity check. Download your export again','ZIP の整合性チェックに失敗しました。エクスポートしたデータをもう一度ダウンロードしてください'],
 tooMany:['导出目录太大，请选择解压后的对话 JSON','The ZIP directory is too large. Extract the conversation JSON and select it directly','ZIP 内のファイル一覧が大きすぎます。解凍して会話の JSON を選んでください'],
 encrypted:['请先解密 ZIP，选取其中的 conversations.json 文件','Decrypt the ZIP first, then select conversations.json','ZIP の暗号化を解除してから conversations.json を選んでください'],
 kit:['这是年报工具包，请直接拖给 Codex 并输入「用这个做我的年报」。本页只导入 ChatGPT 导出 ZIP 或对话 JSON','This is the toolkit. Drag it into Codex and type “Use this to make my yearbook in English”. This page only accepts a ChatGPT export ZIP or conversation JSON','これは年鑑作成用のツールです。Codex にドラッグし「これを使って私の年鑑を日本語で作って」と入力してください。このページには ChatGPT のエクスポート ZIP または会話の JSON を読み込めます'],
 missing:['ZIP 中没有找到 conversations.json 或编号分片','No conversations.json or numbered conversation files were found in the ZIP','ZIP 内に conversations.json または番号付きの分割ファイルが見つかりません'],
 extension:['请选择 ChatGPT 导出的 ZIP 或对话 JSON','Choose a ChatGPT export ZIP or conversation JSON','ChatGPT からエクスポートした ZIP または会話の JSON を選んでください']
};
const t=key=>say(...phrases[key]);
const topicsByName=@@TOPICNAMES@@;
const topicName=name=>say(name,...topicsByName[name]);
const unit=(n,word)=>fmt(n)+' '+word+(n===1?'':'s');
const messages=n=>say(fmt(n)+' 条消息',unit(n,'message'),fmt(n)+' 件のメッセージ');
const dayCount=n=>say(fmt(n)+' 天',unit(n,'day'),fmt(n)+' 日');
const days=()=>say(['周一','周二','周三','周四','周五','周六','周日'],['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],['月曜日','火曜日','水曜日','木曜日','金曜日','土曜日','日曜日']);
const monthName=m=>say((m+1)+' 月',['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m],(m+1)+'月');
function localize(){
 document.documentElement.lang=lang;
 document.title=t('title');
 $('language').value=lang;
 $('heading').textContent=titles[lang];
 for(const el of document.querySelectorAll('[data-text]'))el.textContent=t(el.dataset.text);
 for(const el of document.querySelectorAll('[data-label]'))el.setAttribute('aria-label',t(el.dataset.label));
 $('out').title=t('preview');
 const n=chosen.length;
 $('count').textContent=n?say('已选 '+n+' 份',unit(n,'file')+' selected',n+' 件選択済み'):t('count');
 setRef(ref);
}
