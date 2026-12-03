// hoyoTTS-Setup.exe：下載整合包的分割檔、核對 SHA256、解壓縮、建立捷徑。
// 由 tools/build_installer.py 用 Windows 內建的 csc.exe 編譯；7-Zip（7z.exe、7z.dll，LGPL）和分割檔清單（manifest.txt）
// 以資源的形式包在裡面。下載中斷可以續傳；重新安裝到同一個資料夾會保留 config.json、models、logs。
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

class Part
{
    public string Name, Sha256;
    public long Size;
}

class Installer : Form
{
    const long NEED_EXTRA = 1L << 30;  // 解壓後再多留 1GB 空間
    string version, baseUrl;
    long unpackedSize;
    List<Part> parts = new List<Part>();

    TextBox txtDir;
    Label lblSpace, lblStatus;
    ProgressBar bar;
    CheckBox chkShortcut, chkRun, chkClean;
    Button btnInstall, btnBrowse;
    volatile bool cancel;

    // hoyoTTS 程式裡更新（環境有變、要重裝）時會帶 /dir=<目前的資料夾>，裝回同一個地方
    static string argDir;

    [STAThread]
    static void Main(string[] args)
    {
        foreach (string a in args)
            if (a.StartsWith("/dir=", StringComparison.OrdinalIgnoreCase)) argDir = a.Substring(5).Trim('"');
        ServicePointManager.SecurityProtocol = (SecurityProtocolType)3072;  // TLS 1.2（GitHub 需要）
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Installer());
    }

    Installer()
    {
        LoadManifest();
        Text = "hoyoTTS 安裝程式 v" + version;
        Font = new Font("Microsoft JhengHei UI", 10f);
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        AutoScaleMode = AutoScaleMode.Dpi;
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

        var root = new TableLayoutPanel { Dock = DockStyle.Fill, Padding = new Padding(16), ColumnCount = 1, AutoSize = true };
        Controls.Add(root);
        var title = new Label { Text = "hoyoTTS v" + version, AutoSize = true, Font = new Font(Font.FontFamily, 15f, FontStyle.Bold) };
        root.Controls.Add(title);
        root.Controls.Add(new Label {
            AutoSize = true, MaximumSize = new Size(520, 0), Margin = new Padding(3, 4, 3, 12),
            Text = "原神劇情語音朗讀。會從 GitHub 下載約 " + Gb(TotalDownload()) + " 的整合包（Python、PyTorch、GPT-SoVITS），"
                 + "解壓後約 " + Gb(unpackedSize) + "。需要 NVIDIA 顯示卡。建議裝在 SSD。" });

        root.Controls.Add(new Label { Text = "安裝位置", AutoSize = true });
        var row = new FlowLayoutPanel { AutoSize = true, WrapContents = false, Margin = new Padding(0) };
        txtDir = new TextBox { Width = 400, Text = string.IsNullOrEmpty(argDir) ? DefaultDir() : argDir };
        txtDir.TextChanged += delegate { UpdateSpace(); };
        btnBrowse = new Button { Text = "瀏覽…", AutoSize = true };
        btnBrowse.Click += delegate {
            using (var d = new FolderBrowserDialog { Description = "選擇安裝位置（會放在這個資料夾裡）", SelectedPath = txtDir.Text })
                if (d.ShowDialog(this) == DialogResult.OK) txtDir.Text = d.SelectedPath;
        };
        row.Controls.Add(txtDir);
        row.Controls.Add(btnBrowse);
        root.Controls.Add(row);
        lblSpace = new Label { AutoSize = true, ForeColor = Color.DimGray, Margin = new Padding(3, 2, 3, 10) };
        root.Controls.Add(lblSpace);

        chkShortcut = new CheckBox { Text = "建立桌面捷徑", Checked = true, AutoSize = true };
        chkRun = new CheckBox { Text = "完成後開啟 hoyoTTS", Checked = true, AutoSize = true };
        chkClean = new CheckBox { Text = "完成後刪除下載的分割檔（約 " + Gb(TotalDownload()) + "）", Checked = true, AutoSize = true };
        root.Controls.Add(chkShortcut);
        root.Controls.Add(chkRun);
        root.Controls.Add(chkClean);

        bar = new ProgressBar { Width = 520, Height = 18, Margin = new Padding(3, 14, 3, 4), Maximum = 1000 };
        root.Controls.Add(bar);
        lblStatus = new Label { AutoSize = true, MaximumSize = new Size(520, 0), Text = "按「安裝」開始。" };
        root.Controls.Add(lblStatus);
        btnInstall = new Button { Text = "安裝", AutoSize = true, Anchor = AnchorStyles.Right, Margin = new Padding(3, 12, 3, 3) };
        btnInstall.Click += delegate { Start(); };
        root.Controls.Add(btnInstall);
        AcceptButton = btnInstall;
        AutoSize = true;
        AutoSizeMode = AutoSizeMode.GrowAndShrink;
        FormClosing += (s, e) => {
            if (worker != null && worker.IsAlive)
            {
                if (MessageBox.Show(this, "正在安裝，要中止嗎？（下載到一半的檔案會留著，下次可以接著下載）", "hoyoTTS",
                                    MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes) { e.Cancel = true; return; }
                cancel = true;
            }
        };
        UpdateSpace();
    }

    // ---------- 資料 ----------
    Stream Res(string name)
    {
        return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    }

    void LoadManifest()
    {
        // manifest.txt：version=、url=（下載網址的前綴）、unpacked=、之後每行「檔名 大小 sha256」
        using (var r = new StreamReader(Res("manifest.txt"), Encoding.UTF8))
        {
            string line;
            while ((line = r.ReadLine()) != null)
            {
                line = line.Trim();
                if (line.Length == 0) continue;
                if (line.StartsWith("version=")) version = line.Substring(8);
                else if (line.StartsWith("url=")) baseUrl = line.Substring(4);
                else if (line.StartsWith("unpacked=")) unpackedSize = long.Parse(line.Substring(9));
                else
                {
                    var f = line.Split(' ');
                    parts.Add(new Part { Name = f[0], Size = long.Parse(f[1]), Sha256 = f[2].ToLowerInvariant() });
                }
            }
        }
    }

    long TotalDownload()
    {
        long t = 0;
        foreach (var p in parts) t += p.Size;
        return t;
    }

    static string Gb(long b) { return (b / 1073741824.0).ToString("0.0") + "GB"; }

    string DefaultDir()
    {
        // 剩餘空間最多的本機硬碟（通常是遊戲／資料用的 SSD），不放 C:\Program Files（要系統管理員權限）
        DriveInfo best = null;
        foreach (var d in DriveInfo.GetDrives())
        {
            try { if (d.DriveType == DriveType.Fixed && d.IsReady && (best == null || d.AvailableFreeSpace > best.AvailableFreeSpace)) best = d; }
            catch { }
        }
        return Path.Combine(best != null ? best.RootDirectory.FullName : "C:\\", "hoyoTTS");
    }

    long NeedSpace(string dir)
    {
        // 已經下載好的分割檔不用再算
        long need = unpackedSize + NEED_EXTRA;
        foreach (var p in parts)
        {
            var f = Path.Combine(DownloadDir(dir), p.Name);
            need += p.Size - (File.Exists(f) ? Math.Min(new FileInfo(f).Length, p.Size) : 0);
        }
        return need;
    }

    void UpdateSpace()
    {
        try
        {
            var dir = Path.GetFullPath(txtDir.Text.Trim());
            var drive = new DriveInfo(Path.GetPathRoot(dir));
            long need = NeedSpace(dir), free = drive.AvailableFreeSpace;
            lblSpace.Text = "需要約 " + Gb(need) + "，" + drive.Name + " 剩 " + Gb(free) + (free < need ? "　空間不夠！" : "");
            lblSpace.ForeColor = free < need ? Color.Firebrick : Color.DimGray;
        }
        catch { lblSpace.Text = "請輸入有效的資料夾路徑"; lblSpace.ForeColor = Color.Firebrick; }
    }

    static string DownloadDir(string dir) { return Path.Combine(dir, "_download"); }

    // ---------- 安裝 ----------
    Thread worker;

    void Start()
    {
        string dir;
        try { dir = Path.GetFullPath(txtDir.Text.Trim()); }
        catch { MessageBox.Show(this, "安裝位置不是有效的路徑。", "hoyoTTS"); return; }
        var drive = new DriveInfo(Path.GetPathRoot(dir));
        if (drive.AvailableFreeSpace < NeedSpace(dir) &&
            MessageBox.Show(this, "空間可能不夠，仍要繼續嗎？", "hoyoTTS", MessageBoxButtons.YesNo, MessageBoxIcon.Warning) != DialogResult.Yes)
            return;
        SetBusy(true);
        bool shortcut = chkShortcut.Checked, run = chkRun.Checked, clean = chkClean.Checked;
        cancel = false;
        worker = new Thread(() => {
            try
            {
                Install(dir, shortcut, clean);
                Ui(() => {
                    bar.Value = bar.Maximum;
                    Status("安裝完成：" + dir);
                    SetBusy(false);
                    btnInstall.Text = "關閉";
                    btnInstall.Click += delegate { Close(); };
                    if (run) RunApp(dir);
                    MessageBox.Show(this, "安裝完成！\n\n位置：" + dir + (run ? "\n\nhoyoTTS 正在開啟（會跳出 UAC，請按「是」）。" : ""),
                                    "hoyoTTS", MessageBoxButtons.OK, MessageBoxIcon.Information);
                });
            }
            catch (OperationCanceledException) { }
            catch (Exception e)
            {
                Ui(() => {
                    Status("失敗：" + e.Message);
                    SetBusy(false);
                    MessageBox.Show(this, e.Message + "\n\n再按一次「安裝」會從中斷的地方繼續。", "hoyoTTS 安裝失敗",
                                    MessageBoxButtons.OK, MessageBoxIcon.Error);
                });
            }
        });
        worker.IsBackground = true;
        worker.Start();
    }

    void Install(string dir, bool shortcut, bool clean)
    {
        Directory.CreateDirectory(dir);
        string dl = DownloadDir(dir);
        Directory.CreateDirectory(dl);
        long total = TotalDownload(), before = 0;
        for (int i = 0; i < parts.Count; i++)
        {
            Download(parts[i], dl, i, before, total);
            before += parts[i].Size;
        }
        Extract(dir, dl);
        if (shortcut) MakeShortcut(dir);
        if (clean)
        {
            foreach (var p in parts) TryDelete(Path.Combine(dl, p.Name));
            try { Directory.Delete(dl); } catch { }
        }
    }

    void Download(Part p, string dl, int idx, long before, long total)
    {
        string path = Path.Combine(dl, p.Name), tag = "（" + (idx + 1) + "/" + parts.Count + "）";
        long have = File.Exists(path) ? new FileInfo(path).Length : 0;
        if (have > p.Size) { File.Delete(path); have = 0; }
        if (have < p.Size)
        {
            var req = (HttpWebRequest)WebRequest.Create(baseUrl + p.Name);
            req.UserAgent = "hoyoTTS-Setup";
            req.Timeout = 30000;
            req.ReadWriteTimeout = 60000;
            if (have > 0) req.AddRange(have);
            using (var resp = (HttpWebResponse)req.GetResponse())
            {
                if (have > 0 && resp.StatusCode != HttpStatusCode.PartialContent) have = 0;  // 伺服器不支援續傳：重新下載
                using (var src = resp.GetResponseStream())
                using (var dst = new FileStream(path, have > 0 ? FileMode.Append : FileMode.Create, FileAccess.Write))
                {
                    var buf = new byte[1 << 20];
                    var sw = Stopwatch.StartNew();
                    long done = have, start = have;
                    int n;
                    while ((n = src.Read(buf, 0, buf.Length)) > 0)
                    {
                        if (cancel) throw new OperationCanceledException();
                        dst.Write(buf, 0, n);
                        done += n;
                        double sec = Math.Max(0.5, sw.Elapsed.TotalSeconds), speed = (done - start) / sec;
                        long d0 = done;
                        Ui(() => {
                            bar.Value = (int)Math.Min(bar.Maximum, 900.0 * (before + d0) / total);
                            Status("下載中" + tag + "：" + Gb(d0) + " / " + Gb(p.Size) + "　" + (speed / 1048576).ToString("0.0") + " MB/s"
                                   + (speed > 0 ? "　約剩 " + Math.Ceiling((total - before - d0) / speed / 60) + " 分鐘" : ""));
                        });
                    }
                }
            }
        }
        if (new FileInfo(path).Length != p.Size) throw new Exception(p.Name + " 下載不完整（網路中斷？）");
        Ui(() => Status("核對檔案" + tag + "…"));
        string sha;
        using (var f = File.OpenRead(path))
        using (var h = SHA256.Create())
            sha = BitConverter.ToString(h.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
        if (sha != p.Sha256)
        {
            TryDelete(path);
            throw new Exception(p.Name + " 內容不正確（SHA256 不符），已刪除，請重新安裝。");
        }
    }

    void Extract(string dir, string dl)
    {
        // 7-Zip 從資源解到暫存資料夾
        string tmp = Path.Combine(Path.GetTempPath(), "hoyoTTS-setup-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(tmp);
        try
        {
            foreach (var name in new[] { "7z.exe", "7z.dll" })
                using (var s = Res(name))
                using (var f = File.Create(Path.Combine(tmp, name)))
                    s.CopyTo(f);
            // 壓縮檔裡最上層是 hoyoTTS-vX.Y.Z\，先解到 dir\_extract，再把內容搬到 dir（保留使用者的設定、模型、紀錄）
            string ex = Path.Combine(dir, "_extract");
            if (Directory.Exists(ex)) Directory.Delete(ex, true);
            var psi = new ProcessStartInfo(Path.Combine(tmp, "7z.exe"),
                "x -y -bso0 -bsp1 \"-o" + ex + "\" \"" + Path.Combine(dl, parts[0].Name) + "\"");
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            psi.RedirectStandardOutput = true;
            psi.RedirectStandardError = true;
            psi.StandardOutputEncoding = Encoding.UTF8;
            Ui(() => Status("解壓縮中…"));
            using (var p = Process.Start(psi))
            {
                var err = new StringBuilder();
                p.ErrorDataReceived += (s, e) => { if (e.Data != null) err.AppendLine(e.Data); };
                p.BeginErrorReadLine();
                var sb = new StringBuilder();
                int c;
                while ((c = p.StandardOutput.Read()) >= 0)  // 進度用退格覆蓋，一個字一個字讀
                {
                    if (cancel) { try { p.Kill(); } catch { } throw new OperationCanceledException(); }
                    sb.Append((char)c);
                    if (c == '%')
                    {
                        var m = Regex.Match(sb.ToString(), @"(\d+)%$");
                        if (m.Success)
                        {
                            int pct = int.Parse(m.Groups[1].Value);
                            Ui(() => { bar.Value = 900 + pct; Status("解壓縮中… " + pct + "%"); });
                        }
                        sb.Clear();
                    }
                    if (sb.Length > 4096) sb.Clear();
                }
                p.WaitForExit();
                if (p.ExitCode != 0) throw new Exception("解壓縮失敗（7-Zip 結束碼 " + p.ExitCode + "）：" + err.ToString().Trim());
            }
            string[] tops = Directory.GetDirectories(ex);
            string src = tops.Length == 1 && Directory.GetFiles(ex).Length == 0 ? tops[0] : ex;
            Ui(() => Status("整理檔案…"));
            MoveInto(src, dir);
            Directory.Delete(ex, true);
        }
        finally
        {
            try { Directory.Delete(tmp, true); } catch { }
        }
    }

    // 把 src 的內容搬進 dst，同名檔案覆蓋（同一顆硬碟上是改名，很快）
    static void MoveInto(string src, string dst)
    {
        Directory.CreateDirectory(dst);
        foreach (var f in Directory.GetFiles(src))
        {
            string t = Path.Combine(dst, Path.GetFileName(f));
            if (File.Exists(t)) File.Delete(t);
            File.Move(f, t);
        }
        foreach (var d in Directory.GetDirectories(src))
        {
            string t = Path.Combine(dst, Path.GetFileName(d));
            if (!Directory.Exists(t)) Directory.Move(d, t);
            else MoveInto(d, t);
        }
    }

    static void TryDelete(string p) { try { File.Delete(p); } catch { } }

    static void MakeShortcut(string dir)
    {
        try
        {
            var shellType = Type.GetTypeFromProgID("WScript.Shell");
            object shell = Activator.CreateInstance(shellType);
            string lnk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "hoyoTTS.lnk");
            object sc = shellType.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnk });
            Type t = sc.GetType();
            string exe = Path.Combine(dir, "hoyoTTS.exe");
            t.InvokeMember("TargetPath", BindingFlags.SetProperty, null, sc, new object[] { exe });
            t.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, sc, new object[] { dir });
            t.InvokeMember("IconLocation", BindingFlags.SetProperty, null, sc, new object[] { exe + ",0" });
            t.InvokeMember("Description", BindingFlags.SetProperty, null, sc, new object[] { "原神劇情語音朗讀" });
            t.InvokeMember("Save", BindingFlags.InvokeMethod, null, sc, null);
        }
        catch { }  // 捷徑建不起來不影響安裝
    }

    static void RunApp(string dir)
    {
        try { Process.Start(new ProcessStartInfo(Path.Combine(dir, "hoyoTTS.exe")) { WorkingDirectory = dir }); }
        catch { }
    }

    // ---------- 介面 ----------
    void Ui(Action a)
    {
        if (IsDisposed) return;
        try { if (InvokeRequired) BeginInvoke(a); else a(); } catch (ObjectDisposedException) { } catch (InvalidOperationException) { }
    }

    void Status(string s) { lblStatus.Text = s; }

    void SetBusy(bool busy)
    {
        btnInstall.Enabled = btnBrowse.Enabled = txtDir.Enabled = !busy;
        chkShortcut.Enabled = chkRun.Enabled = chkClean.Enabled = !busy;
        if (!busy) UpdateSpace();
    }
}
