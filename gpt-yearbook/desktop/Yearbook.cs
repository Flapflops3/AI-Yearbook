using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("GPT Yearbook")]
[assembly: AssemblyProduct("GPT Yearbook")]

static class Program
{
    internal static bool Smoke;
    internal static bool RecordTest;
    internal static bool SilentTest;
    internal static string Cache;
    internal static int Code;
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();

    internal static byte[] Bytes(string name)
    {
        using (Stream src = typeof(Program).Assembly.GetManifestResourceStream(name))
        using (MemoryStream output = new MemoryStream())
        {
            src.CopyTo(output);
            return output.ToArray();
        }
    }

    static Assembly Resolve(object sender, ResolveEventArgs args)
    {
        switch (new AssemblyName(args.Name).Name) {
            case "Microsoft.Web.WebView2.Core": return Assembly.Load(Bytes("Core.dll"));
            case "Microsoft.Web.WebView2.WinForms": return Assembly.Load(Bytes("Forms.dll"));
            default: return null;
        }
    }

    [STAThread]
    static int Main(string[] args)
    {
        SilentTest = args.Length == 1 && args[0] == "--record-test-silent";
        RecordTest = SilentTest || (args.Length == 1 && args[0] == "--record-test");
        Smoke = RecordTest || (args.Length == 1 && args[0] == "--smoke");
        Code = Smoke ? 1 : 0;
        try {
            SetProcessDPIAware();
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
            AppDomain.CurrentDomain.AssemblyResolve += Resolve;
            string root = Smoke ? Environment.CurrentDirectory :
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            Cache = Path.Combine(root, "GPTYearbook", "WebView2-1.0.3179.45-x64");
            Directory.CreateDirectory(Cache);
            string loader = Path.Combine(Cache, "WebView2Loader.dll");
            byte[] expected = Bytes("Loader.dll");
            if (!File.Exists(loader) || !File.ReadAllBytes(loader).SequenceEqual(expected))
                File.WriteAllBytes(loader, expected);
            Run();
            return Code;
        } catch (Exception ex) {
            Error(ex);
            return 2;
        }
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run()
    {
        CoreWebView2Environment.SetLoaderDllFolderPath(Cache);
        Application.Run(new Yearbook());
    }

    internal static void Error(Exception ex)
    {
        if (Smoke) {
            Console.Error.WriteLine(ex.ToString());
        } else {
            MessageBox.Show("请检查 Microsoft Edge WebView2 运行时，或直接打开网页版年报\n\n" + ex.Message,
                            "GPT 年报", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
    }
}

sealed class Yearbook : Form
{
    // No HTTP listener or local HTML file. The browser receives this exact document from memory.
    const string Page = "https://gpt-yearbook.invalid/index.html";
    const string Headers = "Content-Type: text/html; charset=utf-8\r\nCache-Control: no-store\r\n" +
        "Content-Security-Policy: default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; " +
        "img-src data:; media-src data:; font-src data:; base-uri 'none'; form-action 'none'";
    readonly WebView2 view = new WebView2();
    readonly byte[] content = Program.Bytes("Report.html");
    Rectangle normal;
    bool fullscreen;
    string operation;
    Point origin;
    Rectangle initial;
    int phase;
    bool recording, stopping, closeWhenDone, savingAsset;
    readonly Stopwatch clock = new Stopwatch();
    const int Fps = 30;
    const string PosterCommand = "poster-png:", ShareCommand = "share-html:";
    const int MaxAssetBytes = 12 * 1024 * 1024;

    public Yearbook()
    {
        Text = "我的 GPT 年报";
        FormBorderStyle = FormBorderStyle.None;
        AutoScaleMode = AutoScaleMode.None;
        StartPosition = FormStartPosition.Manual;
        BackColor = Color.FromArgb(247, 245, 239);
        Rectangle work = (Program.Smoke ? Screen.PrimaryScreen : Screen.FromPoint(Cursor.Position)).WorkingArea;
        int w = (int)Math.Round(work.Width * .8), h = (int)Math.Round(work.Height * .8);
        MinimumSize = new Size(Math.Min(380, w), Math.Min(380, h));
        Bounds = new Rectangle(work.Left + (work.Width - w) / 2, work.Top + (work.Height - h) / 2, w, h);
        if (Program.Smoke) {
            Opacity = 0;
            ShowInTaskbar = false;
            Location = new Point(-32000, -32000);
        }
        view.Dock = DockStyle.Fill;
        view.DefaultBackgroundColor = BackColor;
        Controls.Add(view);
        Shown += Start;
    }

    protected override bool ShowWithoutActivation { get { return Program.Smoke; } }

    static bool Local(string url)
    {
        return url == Page || (url != null && url.StartsWith(Page + "#", StringComparison.Ordinal));
    }

    async void Start(object sender, EventArgs eventArgs)
    {
        try {
            if (Program.Smoke) {
                Rectangle work = Screen.PrimaryScreen.WorkingArea;
                if (Width >= work.Width || Height >= work.Height || FormBorderStyle != FormBorderStyle.None)
                    throw new InvalidOperationException("Invalid floating bounds");
                VerifyGeometry();
            }
            var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(Program.Cache, "Profile"));
            if (IsDisposed) return;
            var options = env.CreateCoreWebView2ControllerOptions();
            options.IsInPrivateModeEnabled = true;
            await view.EnsureCoreWebView2Async(env, options);
            if (IsDisposed) return;
            var web = view.CoreWebView2;
            var settings = web.Settings;
            settings.IsStatusBarEnabled = false;
            settings.IsSwipeNavigationEnabled = false;
            settings.AreDefaultContextMenusEnabled = false;
            settings.AreBrowserAcceleratorKeysEnabled = false;
            settings.AreDefaultScriptDialogsEnabled = false;
            settings.AreDevToolsEnabled = false;
            settings.AreHostObjectsAllowed = false;
            settings.IsWebMessageEnabled = true;
            web.NewWindowRequested += (s, e) => e.Handled = true;
            web.NavigationStarting += (s, e) => e.Cancel = !Local(e.Uri);
            web.FrameNavigationStarting += (s, e) => e.Cancel = true;
            web.DownloadStarting += (s, e) => e.Cancel = true;
            web.PermissionRequested += (s, e) => e.State = CoreWebView2PermissionState.Deny;
            web.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All, CoreWebView2WebResourceRequestSourceKinds.All);
            web.WebResourceRequested += (s, e) => {
                bool allow = Local(e.Request.Uri) && e.ResourceContext == CoreWebView2WebResourceContext.Document;
                e.Response = allow
                    ? env.CreateWebResourceResponse(new MemoryStream(content, false), 200, "OK", Headers)
                    : env.CreateWebResourceResponse(null, 403, "Blocked", "");
            };
            web.WebMessageReceived += (s, e) => {
                if (!Local(e.Source) || IsDisposed) return;
                string message;
                try { message = e.TryGetWebMessageAsString(); } catch (ArgumentException) { return; }
                // Defer modal actions until after the WebView2 callback has returned.
                BeginInvoke(new Action(() => { if (!IsDisposed) HandleCommand(message); }));
            };
            web.NavigationCompleted += (s, e) => {
                if (!e.IsSuccess) {
                    if (Program.Smoke) Finish(3);
                    return;
                }
                if (Program.Smoke) {
                    web.ExecuteScriptAsync(
                        "if(document.body && document.body.innerText.trim() && document.body.getBoundingClientRect().width > 0)" +
                        "window.chrome.webview.postMessage('smoke-ready');else window.chrome.webview.postMessage('smoke-empty')");
                } else view.Focus();
            };
            web.Navigate(Page);
        } catch (Exception ex) {
            if (IsDisposed) return;
            Program.Error(ex);
            Finish(4);
        }
    }

    void Finish(int code)
    {
        Program.Code = code;
        BeginInvoke(new Action(Close));
    }

    void HandleCommand(string command)
    {
        if (String.IsNullOrEmpty(command)) return;
        if (!Program.Smoke && (command.StartsWith(PosterCommand, StringComparison.Ordinal) ||
                               command.StartsWith(ShareCommand, StringComparison.Ordinal))) {
            SaveAsset(command);
            return;
        }
        if (Program.RecordTest && command == "smoke-ready" && phase == 0) {
            phase = 1;
            // Exercise the same bridge and capture path without ever touching the desktop.
            view.CoreWebView2.ExecuteScriptAsync(Program.SilentTest
                ? "window.chrome.webview.postMessage('record-start-silent')"
                : "window.chrome.webview.postMessage('record-start')");
            return;
        }
        if (!Program.Smoke || Program.RecordTest) {
            if (command == "record-start" || command == "record-start-silent") {
                if (savingAsset) { Status("cancelled"); return; }
                StartRecording(command == "record-start");
                return;
            }
            if (command == "record-stop") { StopRecording(); return; }
        }
        if (Program.Smoke) {
            if (command == "smoke-empty") { Finish(5); return; }
            if (command == "smoke-ready") {
                phase = 1;
                view.CoreWebView2.ExecuteScriptAsync("window.chrome.webview.postMessage('fullscreen')");
                return;
            }
            if (phase == 1 && command == "fullscreen") {
                Expand(true);
                if (!fullscreen || Size != Screen.PrimaryScreen.Bounds.Size) { Finish(6); return; }
                phase = 2;
                view.CoreWebView2.ExecuteScriptAsync("window.chrome.webview.postMessage('restore')");
            } else if (phase == 2 && command == "restore") {
                Expand(false);
                Finish(!fullscreen && Bounds == normal ? 0 : 7);
            }
            return;
        }
        switch (command) {
            case "close": Close(); break;
            case "minimize": WindowState = FormWindowState.Minimized; break;
            case "fullscreen": Expand(!fullscreen); break;
            case "restore": if (fullscreen) Expand(false); break;
            case "print": view.CoreWebView2.ShowPrintUI(); break;
            case "notices":
                using (var dialog = new Form { Text = "Microsoft WebView2", Width = 680, Height = 520, StartPosition = FormStartPosition.CenterParent }) {
                    string text = System.Text.Encoding.UTF8.GetString(Program.Bytes("Notices.txt"));
                    dialog.Controls.Add(new TextBox { Text = text.Replace("\r\n", "\n").Replace("\n", "\r\n"),
                        Dock = DockStyle.Fill, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Vertical });
                    dialog.ShowDialog(this);
                }
                break;
            case "drag": case "resize-n": case "resize-s": case "resize-w": case "resize-e":
            case "resize-nw": case "resize-ne": case "resize-sw": case "resize-se":
                if (!fullscreen && (Control.MouseButtons & MouseButtons.Left) != 0) {
                    origin = Cursor.Position;
                    initial = Bounds;
                    operation = command;
                    Capture = true;
                }
                break;
        }
    }

    static byte[] ReadAsset(string message, bool poster)
    {
        string prefix = poster ? PosterCommand : ShareCommand;
        int length = message.Length - prefix.Length;
        if (!message.StartsWith(prefix, StringComparison.Ordinal) || length <= 0 ||
            length > ((MaxAssetBytes + 2) / 3) * 4) throw new InvalidDataException();
        byte[] data = Convert.FromBase64String(message.Substring(prefix.Length));
        if (data.Length > MaxAssetBytes) throw new InvalidDataException();
        if (poster) {
            byte[] signature = { 137, 80, 78, 71, 13, 10, 26, 10 };
            if (!data.Take(signature.Length).SequenceEqual(signature)) throw new InvalidDataException();
        } else {
            const string doctype = "<!doctype html>";
            if (data.Length < doctype.Length ||
                !String.Equals(System.Text.Encoding.ASCII.GetString(data, 0, doctype.Length),
                               doctype, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException();
            new System.Text.UTF8Encoding(false, true).GetCharCount(data);
        }
        return data;
    }

    // Only the native picker supplies a destination. Publish the complete file
    // in a single move so that a failed write never truncates an existing export.
    static void WriteAsset(string destination, string extension, byte[] data)
    {
        if (!String.Equals(Path.GetExtension(destination), extension, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException();
        bool overwrite = File.Exists(destination);
        string temp = Path.Combine(Path.GetDirectoryName(destination), ".yearbook-" + Guid.NewGuid().ToString("N") + ".tmp");
        bool created = false;
        try {
            using (var output = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None)) {
                created = true;
                output.Write(data, 0, data.Length);
            }
            if (overwrite) File.Replace(temp, destination, null);
            else File.Move(temp, destination);
        } finally {
            if (created && File.Exists(temp)) File.Delete(temp);
        }
    }

    void SaveAsset(string message)
    {
        if (recording || savingAsset) { Status("asset-error"); return; }
        savingAsset = true;
        try {
            bool poster = message.StartsWith(PosterCommand, StringComparison.Ordinal);
            byte[] data = ReadAsset(message, poster);
            string extension = poster ? ".png" : ".html";
            using (var dialog = new SaveFileDialog {
                Title = poster ? "保存年度海报" : "保存脱敏版年报",
                Filter = poster ? "PNG 图片 (*.png)|*.png" : "HTML 网页 (*.html)|*.html",
                FileName = poster ? "Yearbook-Poster.png" : "Yearbook-Share.html",
                DefaultExt = extension.Substring(1), AddExtension = true, OverwritePrompt = true,
                CheckPathExists = true, ValidateNames = true, RestoreDirectory = true
            }) {
                if (dialog.ShowDialog(this) != DialogResult.OK) { Status("asset-cancelled"); return; }
                WriteAsset(Path.GetFullPath(dialog.FileName), extension, data);
                Status("asset-saved");
            }
        } catch (Exception) {
            Status("asset-error");
        } finally {
            savingAsset = false;
        }
    }

    static string FindEncoder()
    {
        // Do not search the folder that happened to contain the downloaded report.
        foreach (string raw in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';')) {
            string dir = Environment.ExpandEnvironmentVariables(raw.Trim().Trim('"'));
            if (dir.Length < 3 || dir[1] != ':' || (dir[2] != '\\' && dir[2] != '/')) continue;
            try {
                string path = Path.Combine(dir, "ffmpeg.exe");
                if (File.Exists(path)) return path;
            } catch (ArgumentException) { }
        }
        return null;
    }

    void Status(string value)
    {
        if (!IsDisposed && view.CoreWebView2 != null) {
            try { view.CoreWebView2.PostWebMessageAsString(value); }
            catch (InvalidOperationException) { }
            catch (COMException) { }
        }
    }

    void StopRecording()
    {
        if (!recording || stopping) return;
        stopping = true;
        clock.Stop();
        Status("saving");
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        if (recording) {
            e.Cancel = true;
            closeWhenDone = true;
            StopRecording();
        }
        base.OnFormClosing(e);
    }

    // Read only the packaged, inert score element. Never accept a filename, URL
    // or sound supplied in a web message. Avoid decoding the entire media gallery.
    byte[] EmbeddedScore()
    {
        const string tag = "<script id=\"yearbook-score\" type=\"application/octet-stream\">";
        for (int i = 0; i <= content.Length - tag.Length; ++i) {
            i = Array.IndexOf(content, (byte)'<', i);
            if (i < 0 || i > content.Length - tag.Length) break;
            if (content[i + 1] != (byte)'s' || System.Text.Encoding.ASCII.GetString(content, i, tag.Length) != tag)
                continue;
            int begin = i + tag.Length;
            int end = Array.IndexOf(content, (byte)'<', begin);
            if (end == begin) return null;
            if (end < 0 || end + 9 > content.Length || System.Text.Encoding.ASCII.GetString(content, end, 9) != "</script>")
                throw new InvalidDataException("年报内置配乐不完整");
            return Convert.FromBase64String(System.Text.Encoding.ASCII.GetString(content, begin, end - begin));
        }
        return null; // Reports generated before the score feature.
    }

    string AddScore(string encoder, string stage, long frames, string original)
    {
        byte[] score = EmbeddedScore();
        if (score == null || score.Length == 0) return original;
        File.WriteAllBytes(Path.Combine(stage, "score.ogg"), score);
        string mixed = Path.Combine(stage, "scored.mp4");
        // Cut on the exact frame boundary, even when stopped on the very first
        // frame. Regenerate continuous timestamps across Ogg loop boundaries.
        long samples = frames * 48000 / Fps;
        long fade = Math.Min(57600L, samples / 3);
        string audio = "aresample=48000,asetpts=N/SR/TB,atrim=end_sample=" + samples +
            ",afade=t=out:ss=" + (samples - fade) + ":ns=" + fade;
        var start = new ProcessStartInfo {
            FileName = encoder, WorkingDirectory = stage, UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardError = true,
            Arguments = "-nostdin -hide_banner -loglevel error -n -i capture.mp4 -stream_loop -1 -f ogg -i score.ogg" +
                " -map 0:v:0 -map 1:a:0 -map_metadata -1 -af " + audio +
                " -c:v copy -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart scored.mp4"
        };
        using (Process proc = Process.Start(start)) {
            try {
                var errors = proc.StandardError.ReadToEndAsync();
                if (!proc.WaitForExit(30000 + (int)Math.Min(frames * 200 / Fps, 1800000L)))
                    throw new TimeoutException("配乐合成超时");
                if (proc.ExitCode != 0 || !File.Exists(mixed) || new FileInfo(mixed).Length < 512) {
                    if (Program.RecordTest) Console.Error.WriteLine(errors.Result);
                    throw new IOException("无法合成配乐，请检查磁盘空间和 FFmpeg 的 Vorbis、AAC 支持");
                }
            } finally {
                if (!proc.HasExited) {
                    proc.Kill();
                    proc.WaitForExit(3000);
                }
            }
        }
        return mixed;
    }

    async void StartRecording(bool includeScore)
    {
        if (recording) return;
        string encoder = FindEncoder();
        if (encoder == null) {
            Status("no-ffmpeg");
            if (Program.RecordTest) Finish(10);
            return;
        }
        recording = true;
        stopping = false;
        string stage = null, temp = null;
        try {
            string dest;
            if (Program.RecordTest) {
                dest = Path.Combine(Environment.CurrentDirectory, "capture-" + Guid.NewGuid().ToString("N") + ".mp4");
                Size = new Size(1280, 800);
                await Task.Delay(250);
            } else {
                using (var dialog = new SaveFileDialog {
                    Title = "选择保存位置后开始录制年报",
                    Filter = "MP4 视频 (*.mp4)|*.mp4", DefaultExt = "mp4",
                    FileName = "年报回顾-" + DateTime.Now.ToString("yyyyMMdd-HHmmss") + ".mp4",
                    AddExtension = true, OverwritePrompt = true, RestoreDirectory = true
                }) {
                    if (dialog.ShowDialog(this) != DialogResult.OK) { Status("cancelled"); return; }
                    dest = Path.GetFullPath(dialog.FileName);
                    if (!dest.EndsWith(".mp4", StringComparison.OrdinalIgnoreCase))
                        throw new IOException("请使用 .mp4 文件名");
                }
            }
            bool overwrite = File.Exists(dest);
            stage = Path.Combine(Path.GetDirectoryName(dest), ".yearbook-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(stage);
            temp = Path.Combine(stage, "capture.mp4");
            double ratio = Math.Min(1, Math.Min(1920.0 / view.Width, 1920.0 / view.Height));
            int w = Math.Max(2, ((int)(view.Width * ratio)) & ~1);
            int h = Math.Max(2, ((int)(view.Height * ratio)) & ~1);
            string size = w + ":" + h;
            string filter = "scale=" + size + ":force_original_aspect_ratio=decrease:force_divisible_by=2" +
                ":in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709," +
                "pad=" + size + ":(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p";
            var start = new ProcessStartInfo {
                FileName = encoder, WorkingDirectory = stage, UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardInput = true, RedirectStandardError = true,
                Arguments = "-nostdin -hide_banner -loglevel error -n -f image2pipe -framerate " + Fps +
                    " -probesize 32 -analyzeduration 1 -fpsprobesize 0 -threads 1 -vcodec mjpeg -i pipe:0 -an -vf " + filter +
                    " -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709" +
                    " -c:v libx264 -threads 4 -preset veryfast -crf 17 -movflags +faststart capture.mp4"
            };
            long frames;
            using (Process proc = Process.Start(start)) {
                try {
                    // Drain diagnostic output concurrently to avoid blocking the pipe.
                    var errors = proc.StandardError.ReadToEndAsync();
                    using (var input = proc.StandardInput.BaseStream) frames = await RecordFrames(input);
                    bool done = await Task.Run(() => proc.WaitForExit(30000));
                    if (!done) throw new TimeoutException("视频编码超时");
                    if (proc.ExitCode != 0 || !File.Exists(temp) || new FileInfo(temp).Length < 512) {
                        if (Program.RecordTest) Console.Error.WriteLine(await errors);
                        throw new IOException("无法完成视频编码，请检查磁盘空间和 FFmpeg 的 libx264 支持");
                    }
                } finally {
                    if (!proc.HasExited) {
                        proc.Kill();
                        proc.WaitForExit(3000);
                    }
                }
            }
            if (includeScore) temp = await Task.Run(() => AddScore(encoder, stage, frames, temp));
            if (overwrite && File.Exists(dest)) File.Replace(temp, dest, null);
            else File.Move(temp, dest);
            Status("recorded");
            if (Program.RecordTest) Finish(0);
        } catch (Exception err) {
            Status("record-error");
            if (Program.RecordTest) {
                Program.Error(err);
                Finish(11);
            } else MessageBox.Show(this, "视频未保存，请检查编码器和保存位置\n\n" + err.Message,
                "录制年报", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        } finally {
            clock.Reset();
            recording = stopping = false;
            if (stage != null) {
                foreach (string name in new[] { "score.ogg", "scored.mp4", "capture.mp4" }) {
                    try { File.Delete(Path.Combine(stage, name)); }
                    catch (IOException) { } catch (UnauthorizedAccessException) { }
                }
                try { if (Directory.Exists(stage)) Directory.Delete(stage, false); }
                catch (IOException) { } catch (UnauthorizedAccessException) { }
            }
            if (closeWhenDone && !IsDisposed) BeginInvoke(new Action(Close));
        }
    }

    async Task<long> RecordFrames(Stream input)
    {
        long sent = 0;
        byte[] previous = null;
        int failures = 0;
        double captureCostMs = 1000.0 / Fps;
        // Only WebView2 contributes pixels. No microphone, OS screen capture, browser
        // profile, save dialog, cursor outside the app, or unrelated window is involved.
        while (!stopping || previous == null) {
            if (Program.RecordTest) {
                long t = clock.ElapsedMilliseconds;
                if (t >= 850 && phase == 1) {
                    phase = 2;
                    await view.CoreWebView2.ExecuteScriptAsync(
                        "document.querySelector('.start')?.click();window.scrollBy(0,350)");
                }
                if (t >= 1700 && phase == 2) { phase = 3; Size = new Size(990, 705); }
                if (t >= 2700 && phase == 3) {
                    phase = 4;
                    await view.CoreWebView2.ExecuteScriptAsync("window.chrome.webview.postMessage('record-stop')");
                }
                if (t > 5000) throw new TimeoutException("Stop command not received");
            }
            int delay = (int)Math.Round(sent * 1000.0 / Fps - clock.Elapsed.TotalMilliseconds - captureCostMs);
            if (delay > 3) await Task.Delay(delay);
            if (stopping && previous != null) break;
            byte[] current = null;
            if (WindowState != FormWindowState.Minimized || previous == null) {
                using (var buffer = new MemoryStream()) {
                    try {
                        double startMs = clock.Elapsed.TotalMilliseconds;
                        Task capture = view.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Jpeg, buffer);
                        if (await Task.WhenAny(capture, Task.Delay(5000)) != capture) throw new TimeoutException("获取窗口画面超时");
                        await capture;
                        if (clock.IsRunning)
                            captureCostMs = .35 * captureCostMs + .65 * Math.Min(1000.0 / Fps, clock.Elapsed.TotalMilliseconds - startMs);
                        if (buffer.Length > 0) current = buffer.ToArray();
                    } catch (COMException) { } // A resize may invalidate one in-flight frame.
                }
                if (current == null) {
                    if (++failures >= 12) throw new IOException("无法读取年报窗口画面");
                    await Task.Delay(30);
                    if (previous == null) continue;
                } else failures = 0;
            } else {
                captureCostMs = 0;
                await Task.Delay(40);
            }
            // Warm up the WebView before arming the clock. Its first compositor snapshot
            // can take several times as long as subsequent frames on some hardware.
            if (sent == 0 && !stopping) { Status("recording"); clock.Restart(); }
            // Wall-clock slots preserve timing when rendering a frame takes longer than 1/fps.
            long due = Math.Max(sent + 1, (long)(clock.Elapsed.TotalSeconds * Fps) + 1);
            long gap = due - sent;
            if (gap > Fps * 10) throw new IOException("视频编码速度跟不上，请试试缩小窗口后重新录制");
            byte[] latest = current ?? previous;
            byte[] hold = previous ?? latest;
            var write = Task.Run(() => {
                for (long i = 1; i < gap; ++i) input.Write(hold, 0, hold.Length);
                input.Write(latest, 0, latest.Length);
            });
            if (await Task.WhenAny(write, Task.Delay(10000)) != write) throw new TimeoutException("写入视频超时");
            await write;
            sent = due;
            previous = latest;
        }
        return sent;
    }

    void Expand(bool value)
    {
        Capture = false;
        fullscreen = value;
        if (value) {
            normal = Bounds;
            Rectangle area = Program.Smoke ? Screen.PrimaryScreen.Bounds : Screen.FromControl(this).Bounds;
            if (Program.Smoke) area.Location = normal.Location;
            Bounds = area;
        } else {
            Bounds = normal;
        }
        view.CoreWebView2.PostWebMessageAsString(value ? "fullscreen" : "restored");
    }

    protected override void OnMouseMove(MouseEventArgs e)
    {
        base.OnMouseMove(e);
        if (operation == null || !Capture) return;
        if ((Control.MouseButtons & MouseButtons.Left) == 0) { Capture = false; return; }
        Point current = Cursor.Position;
        int dx = current.X - origin.X, dy = current.Y - origin.Y;
        Bounds = DragBounds(initial, operation, dx, dy);
    }

    Rectangle DragBounds(Rectangle start, string action, int dx, int dy)
    {
        if (action == "drag") {
            start.Offset(dx, dy);
            return start;
        }
        string edges = action.Substring(7);
        int left = start.Left, top = start.Top, right = start.Right, bottom = start.Bottom;
        if (edges.Contains("n")) top = Math.Min(top + dy, bottom - MinimumSize.Height);
        if (edges.Contains("s")) bottom = Math.Max(bottom + dy, top + MinimumSize.Height);
        if (edges.Contains("w")) left = Math.Min(left + dx, right - MinimumSize.Width);
        if (edges.Contains("e")) right = Math.Max(right + dx, left + MinimumSize.Width);
        return Rectangle.FromLTRB(left, top, right, bottom);
    }

    void VerifyGeometry()
    {
        var start = new Rectangle(10, 20, 900, 600);
        if (DragBounds(start, "drag", 17, -13) != new Rectangle(27, 7, 900, 600))
            throw new InvalidOperationException("Move geometry failed");
        foreach (var edges in new[] { "n", "s", "e", "w", "ne", "nw", "se", "sw" }) {
            var rect = DragBounds(start, "resize-" + edges, 17, -13);
            var expected = Rectangle.FromLTRB(edges.Contains("w") ? 27 : 10, edges.Contains("n") ? 7 : 20,
                edges.Contains("e") ? 927 : 910, edges.Contains("s") ? 607 : 620);
            if (rect != expected) throw new InvalidOperationException("Resize geometry failed");
        }
        if (DragBounds(start, "resize-nw", 2000, 2000).Size != MinimumSize)
            throw new InvalidOperationException("Minimum size failed");
    }

    protected override void OnMouseUp(MouseEventArgs e)
    {
        Capture = false;
        base.OnMouseUp(e);
    }

    protected override void OnMouseCaptureChanged(EventArgs e)
    {
        if (!Capture) operation = null;
        base.OnMouseCaptureChanged(e);
    }
}
