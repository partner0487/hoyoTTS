// hoyoTTS.exe：整合包的啟動器。用整合包裡的 runtime\pythonw.exe 執行 main.py。
// 由 tools/build_package.py 用 Windows 內建的 csc.exe 編譯，不用另外裝工具。
// 系統管理員權限由 main.py 自己要求（UAC 按「否」也能用一般權限繼續）。
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class Launcher
{
    [STAThread]
    static void Main(string[] args)
    {
        string dir = AppDomain.CurrentDomain.BaseDirectory;
        string rt = Path.Combine(dir, "runtime");
        string py = Path.Combine(rt, "pythonw.exe");
        string main = Path.Combine(dir, "main.py");
        if (!File.Exists(py) || !File.Exists(main))
        {
            MessageBox.Show("找不到 runtime\\pythonw.exe 或 main.py。\n請把整合包完整解壓縮後，再執行裡面的 hoyoTTS.exe。",
                            "hoyoTTS", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return;
        }
        string extra = "";
        foreach (string a in args) extra += " \"" + a.Replace("\"", "\\\"") + "\"";
        ProcessStartInfo p = new ProcessStartInfo(py, "\"" + main + "\"" + extra);
        p.WorkingDirectory = dir;
        p.UseShellExecute = false;
        // runtime 的 DLL（ffmpeg 等）在 Library\bin；不要讓使用者電腦上其他 Python 的設定混進來
        p.EnvironmentVariables["PATH"] = rt + ";" + Path.Combine(rt, "Library\\bin") + ";" + Path.Combine(rt, "Scripts")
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
