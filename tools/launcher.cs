// hoyoTTS.exe：啟動器。用 runtime\pythonw.exe（整合包）或 conda 的 hoyoTTS 環境（從原始碼安裝）執行 main.py。
// 由 tools/build_package.py（整合包）或 tools/make_launcher.py（原始碼資料夾）用 Windows 內建的 csc.exe 編譯。
// 系統管理員權限由 main.py 自己要求（UAC 按「否」也能用一般權限繼續）。
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class Launcher
{
    // 整合包的 runtime\，沒有的話找 conda 的 hoyoTTS 環境（跟 run.bat 找的地方一樣）
    static string FindPython(string dir)
    {
        string rt = Path.Combine(dir, "runtime");
        if (File.Exists(Path.Combine(rt, "pythonw.exe"))) return rt;
        string home = Environment.GetEnvironmentVariable("USERPROFILE") ?? "";
        string data = Environment.GetEnvironmentVariable("ProgramData") ?? "";
        string[] roots = {
            Path.Combine(home, "anaconda3"), Path.Combine(home, "miniconda3"),
            Path.Combine(data, "anaconda3"), Path.Combine(data, "miniconda3"),
        };
        foreach (string r in roots)
        {
            string env = Path.Combine(r, "envs\\hoyoTTS");
            if (File.Exists(Path.Combine(env, "pythonw.exe"))) return env;
        }
        return null;
    }

    [STAThread]
    static void Main(string[] args)
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        string main = Path.Combine(dir, "main.py");
        string env = FindPython(dir);
        if (env == null || !File.Exists(main))
        {
            MessageBox.Show("找不到 Python 環境或 main.py。\n\n整合包：請把整合包完整解壓縮後，再執行裡面的 hoyoTTS.exe。\n"
                            + "從原始碼安裝：請先照 README 建立 conda 環境「hoyoTTS」。",
                            "hoyoTTS", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }
        string py = Path.Combine(env, "pythonw.exe");
        string extra = "";
        foreach (string a in args) extra += " \"" + a.Replace("\"", "\\\"") + "\"";
        ProcessStartInfo p = new ProcessStartInfo(py, "\"" + main + "\"" + extra);
        p.WorkingDirectory = dir;
        p.UseShellExecute = false;
        // DLL（ffmpeg 等）在 Library\bin；不要讓使用者電腦上其他 Python 的設定混進來
        p.EnvironmentVariables["PATH"] = env + ";" + Path.Combine(env, "Library\\bin") + ";" + Path.Combine(env, "Scripts")
                                         + ";" + Environment.GetEnvironmentVariable("PATH");
        p.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
        p.EnvironmentVariables.Remove("PYTHONHOME");
        p.EnvironmentVariables.Remove("PYTHONPATH");
        try
        {
            Process.Start(p);
        }
        catch (Exception e)
        {
            MessageBox.Show("無法啟動 hoyoTTS：" + e.Message, "hoyoTTS", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
