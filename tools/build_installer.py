"""產生安裝程式 hoyoTTS-Setup-v<版本>.exe：使用者只要下載這一個小檔，它會從 GitHub Release 下載分割檔、核對、解壓縮。

    python tools/build_installer.py E:\\hoyoTTS_build            # 用 <資料夾>\\hoyoTTS-v<版本>.7z.001…
    python tools/build_installer.py E:\\hoyoTTS_build --version 1.0.0

分割檔清單（檔名、大小、SHA256）和 7-Zip（7z.exe、7z.dll，LGPL，可以自由散布）包進安裝程式裡。
安裝程式要跟同一版本的分割檔一起放在 Release（下載網址是 releases/download/v<版本>/<檔名>）。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from hoyotts import __version__  # noqa: E402
from hoyotts.update import REPO  # noqa: E402

SEVEN_ZIP_DIR = r"C:\Program Files\7-Zip"


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def unpacked_size(first_part: str) -> int:
    """7-Zip 列表最後一行的解壓後總大小。"""
    r = subprocess.run([os.path.join(SEVEN_ZIP_DIR, "7z.exe"), "l", first_part], capture_output=True, text=True,
                       encoding="mbcs", errors="replace")
    sizes = [int(m.group(1)) for m in re.finditer(r"(\d+)\s+\d+\s+\d+ files", r.stdout)]  # 前面有日期
    if r.returncode != 0 or not sizes:
        raise RuntimeError("讀不到壓縮檔內容：\n" + r.stdout[-1000:] + r.stderr[-1000:])
    return sizes[-1]


def build(out_dir: str, version: str = __version__) -> str:
    name = f"hoyoTTS-v{version}.7z."
    parts = sorted(f for f in os.listdir(out_dir) if f.startswith(name) and f[len(name):].isdigit())
    if not parts:
        raise SystemExit(f"錯誤：{out_dir} 裡沒有 {name}001…，請先執行 build_package.py --archive")
    for exe in ("7z.exe", "7z.dll"):
        if not os.path.exists(os.path.join(SEVEN_ZIP_DIR, exe)):
            raise SystemExit(f"錯誤：找不到 {SEVEN_ZIP_DIR}\\{exe}，請先安裝 7-Zip：winget install 7zip.7zip")
    print(f"核對 {len(parts)} 個分割檔…", flush=True)
    lines = [f"version={version}", f"url=https://github.com/{REPO}/releases/download/v{version}/",
             f"unpacked={unpacked_size(os.path.join(out_dir, parts[0]))}"]
    for p in parts:
        path = os.path.join(out_dir, p)
        lines.append(f"{p} {os.path.getsize(path)} {sha256(path)}")
        print(f"  {lines[-1][:80]}", flush=True)
    exe = os.path.join(out_dir, f"hoyoTTS-Setup-v{version}.exe")
    csc = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), r"Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    with tempfile.TemporaryDirectory() as tmp:
        manifest = os.path.join(tmp, "manifest.txt")
        with open(manifest, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        r = subprocess.run([
            csc, "/nologo", "/target:winexe", "/codepage:65001", "/optimize+", f"/out:{exe}",
            f"/win32icon:{os.path.join(ROOT, 'assets', 'icon.ico')}",
            f"/win32manifest:{os.path.join(ROOT, 'tools', 'installer.manifest')}",
            "/reference:System.Windows.Forms.dll", "/reference:System.Drawing.dll",
            f"/resource:{manifest},manifest.txt",
            f"/resource:{os.path.join(SEVEN_ZIP_DIR, '7z.exe')},7z.exe",
            f"/resource:{os.path.join(SEVEN_ZIP_DIR, '7z.dll')},7z.dll",
            os.path.join(ROOT, "tools", "installer.cs"),
        ], capture_output=True, text=True, encoding="mbcs", errors="replace")
    if r.returncode != 0 or not os.path.exists(exe):
        raise RuntimeError("編譯安裝程式失敗：\n" + r.stdout + r.stderr)
    print(f"完成：{exe}（{os.path.getsize(exe) / 1e6:.1f} MB）")
    return exe


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", help="分割檔所在的資料夾，例如 E:\\hoyoTTS_build")
    ap.add_argument("--version", default=__version__, help=f"版本（預設 {__version__}）")
    a = ap.parse_args()
    build(a.out, a.version)
