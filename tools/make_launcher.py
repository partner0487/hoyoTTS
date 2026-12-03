"""在原始碼資料夾產生 hoyoTTS.exe（跟整合包同一個啟動器）：雙擊就用 conda 的 hoyoTTS 環境開啟，不用 run.bat。

    python tools/make_launcher.py

hoyoTTS.exe 不放進 git（.gitignore），改了 tools/launcher.cs 之後重新執行一次即可。
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_package import ROOT, build_launcher  # noqa: E402

if __name__ == "__main__":
    exe = os.path.join(ROOT, "hoyoTTS.exe")
    build_launcher(exe)
    print(f"完成：{exe}")
