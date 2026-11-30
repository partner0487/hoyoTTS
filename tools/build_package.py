"""產生免安裝整合包資料夾：hoyoTTS.exe + runtime（Python 環境）+ 程式 + GPT-SoVITS（含底模）。

    python tools/build_package.py E:\\hoyoTTS_build

會產生 <輸出>\\hoyoTTS-v<版本>\\。角色模型不放進去（CC-BY-NC，禁止二次散布），使用者開啟後在程式裡下載。
要用 hoyoTTS 的 conda 環境執行：runtime 就是複製執行這個腳本的 Python 環境。
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from hoyotts import __version__  # noqa: E402

# runtime 裡用不到的資料夾
RUNTIME_SKIP_DIRS = ["__pycache__", "conda-meta", "pkgs", "include", "Tools", "Doc"]
# GPT-SoVITS 裡用不到的
GSV_SKIP_DIRS = ["__pycache__", ".git", "docs", "Docker", "logs", "TEMP", "output", "SoVITS_weights",
                 "GPT_weights", "SoVITS_weights_v4", "GPT_weights_v4"]
GSV_SKIP_FILES = ["*.ipynb", "Dockerfile", "docker-compose.yaml", "docker_build.sh", "go-webui.*", "install.*",
                  ".git", "test_*.py"]
# 主程式不放進整合包的（開發用）
APP_SKIP = {"run.bat", ".gitignore", ".gitattributes", ".gitmodules", "GPT-SoVITS"}


def robocopy(src: str, dst: str, skip_dirs=(), skip_files=()) -> None:
    cmd = ["robocopy", src, dst, "/E", "/NFL", "/NDL", "/NJH", "/NP", "/R:1", "/W:1", "/MT:16"]
    if skip_dirs:
        cmd += ["/XD", *skip_dirs]
    if skip_files:
        cmd += ["/XF", *skip_files]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="mbcs", errors="replace")
    if r.returncode >= 8:  # robocopy：0～7 是成功，8 以上是錯誤
        raise RuntimeError(f"robocopy 失敗（{r.returncode}）：{src}\n{r.stdout[-2000:]}")


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
    return [f for f in out.splitlines() if f.split("/")[0] not in APP_SKIP]


def build_launcher(dst_exe: str) -> None:
    csc = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), r"Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    src = os.path.join(ROOT, "tools", "launcher.cs")
    ico = os.path.join(ROOT, "assets", "icon.ico")
    r = subprocess.run([csc, "/nologo", "/target:winexe", "/codepage:65001", "/optimize+", f"/out:{dst_exe}",
                        f"/win32icon:{ico}", "/reference:System.Windows.Forms.dll", src],
                       capture_output=True, text=True, encoding="mbcs", errors="replace")
    if r.returncode != 0 or not os.path.exists(dst_exe):
        raise RuntimeError("編譯啟動器失敗：\n" + r.stdout + r.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", help="輸出資料夾，例如 E:\\hoyoTTS_build")
    ap.add_argument("--skip-runtime", action="store_true", help="不重新複製 runtime（只更新程式，測試用）")
    args = ap.parse_args()

    pkg = os.path.join(args.out, f"hoyoTTS-v{__version__}")
    os.makedirs(pkg, exist_ok=True)
    t0 = time.time()

    print(f"[1/4] 程式 → {pkg}", flush=True)
    for f in tracked_files():
        d = os.path.join(pkg, f)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, f), d)

    print("[2/4] GPT-SoVITS（含底模）", flush=True)
    robocopy(os.path.join(ROOT, "GPT-SoVITS"), os.path.join(pkg, "GPT-SoVITS"), GSV_SKIP_DIRS, GSV_SKIP_FILES)

    if not args.skip_runtime:
        env = sys.prefix
        print(f"[3/4] runtime ← {env}（約 7GB，要幾分鐘）", flush=True)
        robocopy(env, os.path.join(pkg, "runtime"), RUNTIME_SKIP_DIRS, ["*.pyc"])
    else:
        print("[3/4] runtime：略過", flush=True)

    print("[4/4] hoyoTTS.exe", flush=True)
    build_launcher(os.path.join(pkg, "hoyoTTS.exe"))

    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(pkg) for f in fs)
    print(f"完成：{pkg}（{size / 2**30:.1f} GB，{time.time() - t0:.0f} 秒）", flush=True)


if __name__ == "__main__":
    main()
