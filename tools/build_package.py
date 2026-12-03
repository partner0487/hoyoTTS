"""產生免安裝整合包資料夾：hoyoTTS.exe + runtime（Python 環境）+ 程式 + GPT-SoVITS（含底模）。

    python tools/build_package.py E:\\hoyoTTS_build [--archive]
    python tools/build_package.py E:\\hoyoTTS_build --update-only   # 只做程式更新檔（環境沒變的小改版）

會產生 <輸出>\\hoyoTTS-v<版本>\\；--archive 再用 7-Zip 壓成每份 1.9GB 的分割壓縮檔
（GitHub Release 單一檔案上限 2GB），使用者用 7-Zip／WinRAR 開 .7z.001 解壓。
同時產生安裝程式 hoyoTTS-Setup-v<版本>.exe（tools/build_installer.py），跟分割檔一起放上 Release。
每次都會產生程式更新檔 hoyoTTS-update-v<版本>-r<RUNTIME_VERSION>.zip（只有程式檔），也要放上 Release：
已經安裝的使用者在程式裡按更新就是下載它（hoyotts/update.py）。runtime 或 GPT-SoVITS 有變時
要先把 hoyotts/__init__.py 的 RUNTIME_VERSION 加 1，舊版才會改下載安裝程式重裝。角色模型不放進去（CC-BY-NC，禁止二次散布），使用者開啟後在程式裡下載。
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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # build_installer
from hoyotts import RUNTIME_VERSION, __version__  # noqa: E402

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


def make_update_zip(out_dir: str, files: list[str]) -> str:
    """程式更新檔：程式檔 + files.txt（檔案清單，下次更新時刪掉新版沒有的舊檔用）。"""
    import zipfile

    path = os.path.join(out_dir, f"hoyoTTS-update-v{__version__}-r{RUNTIME_VERSION}.zip")
    for f in os.listdir(out_dir):  # 舊的更新檔刪掉，免得上傳錯
        if f.startswith("hoyoTTS-update-") and f.endswith(".zip"):
            os.remove(os.path.join(out_dir, f))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files:
            z.write(os.path.join(ROOT, f), f)
        z.writestr("files.txt", "\n".join(files) + "\n")
    return path


def build_launcher(dst_exe: str) -> None:
    csc = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), r"Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    src = os.path.join(ROOT, "tools", "launcher.cs")
    ico = os.path.join(ROOT, "assets", "icon.ico")
    r = subprocess.run([csc, "/nologo", "/target:winexe", "/codepage:65001", "/optimize+", f"/out:{dst_exe}",
                        f"/win32icon:{ico}", "/reference:System.Windows.Forms.dll", src],
                       capture_output=True, text=True, encoding="mbcs", errors="replace")
    if r.returncode != 0 or not os.path.exists(dst_exe):
        raise RuntimeError("編譯啟動器失敗：\n" + r.stdout + r.stderr)


SEVEN_ZIP = r"C:\Program Files\7-Zip\7z.exe"
VOLUME = "1900m"  # GitHub Release 單一檔案上限 2GB


def make_archive(pkg: str) -> list[str]:
    """把整合包資料夾壓成 <資料夾>.7z.001、.002…（舊的分割檔先刪掉，免得混到上一次的）。"""
    if not os.path.exists(SEVEN_ZIP):
        raise RuntimeError(f"找不到 7-Zip（{SEVEN_ZIP}），請先安裝：winget install 7zip.7zip")
    out_dir, name = os.path.dirname(pkg), os.path.basename(pkg)
    for f in os.listdir(out_dir):
        if f.startswith(name + ".7z."):
            os.remove(os.path.join(out_dir, f))
    r = subprocess.run([SEVEN_ZIP, "a", "-t7z", "-mx=7", "-mmt=on", f"-v{VOLUME}", "-bso0", "-bsp0",
                        os.path.join(out_dir, name + ".7z"), pkg],
                       capture_output=True, text=True, encoding="mbcs", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("7-Zip 壓縮失敗：\n" + r.stdout[-2000:] + r.stderr[-2000:])
    return sorted(os.path.join(out_dir, f) for f in os.listdir(out_dir) if f.startswith(name + ".7z."))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", help="輸出資料夾，例如 E:\\hoyoTTS_build")
    ap.add_argument("--skip-runtime", action="store_true", help="不重新複製 runtime（只更新程式，測試用）")
    ap.add_argument("--archive", action="store_true", help="再用 7-Zip 壓成分割壓縮檔（發布用）")
    ap.add_argument("--update-only", action="store_true", help="只產生程式更新檔（.zip）")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    files = tracked_files()
    upd = make_update_zip(args.out, files)
    print(f"程式更新檔：{upd}（{os.path.getsize(upd) / 1e6:.1f} MB）", flush=True)
    if args.update_only:
        return

    pkg = os.path.join(args.out, f"hoyoTTS-v{__version__}")
    os.makedirs(pkg, exist_ok=True)
    t0 = time.time()

    print(f"[1/4] 程式 → {pkg}", flush=True)
    for f in files:
        d = os.path.join(pkg, f)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, f), d)
    with open(os.path.join(pkg, "files.txt"), "w", encoding="utf-8", newline="\n") as fp:
        fp.write("\n".join(files) + "\n")

    print("[2/4] GPT-SoVITS（含底模）", flush=True)
    robocopy(os.path.join(ROOT, "GPT-SoVITS"), os.path.join(pkg, "GPT-SoVITS"), GSV_SKIP_DIRS, GSV_SKIP_FILES)

    if not args.skip_runtime:
        env = sys.prefix
        print(f"[3/4] runtime ← {env}（約 7GB，要幾分鐘）", flush=True)
        robocopy(env, os.path.join(pkg, "runtime"), RUNTIME_SKIP_DIRS, ["*.pyc"])
    else:
        print("[3/4] runtime：略過", flush=True)
    # runtime 不完整就停：不然會做出（甚至壓縮出）一個開不起來的整合包
    if not os.path.exists(os.path.join(pkg, "runtime", "pythonw.exe")):
        raise SystemExit(f"錯誤：{pkg}\\runtime 不存在或不完整。請拿掉 --skip-runtime 重新建置。")

    print("[4/4] hoyoTTS.exe", flush=True)
    build_launcher(os.path.join(pkg, "hoyoTTS.exe"))

    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(pkg) for f in fs)
    print(f"完成：{pkg}（{size / 2**30:.1f} GB，{time.time() - t0:.0f} 秒）", flush=True)
    if args.archive:
        print("[壓縮] 7-Zip 分割壓縮（要十幾分鐘）", flush=True)
        t1 = time.time()
        vols = make_archive(pkg)
        for v in vols:
            print(f"  {os.path.basename(v)}  {os.path.getsize(v) / 2**30:.2f} GB", flush=True)
        print(f"壓縮完成：{len(vols)} 份，共 {sum(map(os.path.getsize, vols)) / 2**30:.2f} GB"
              f"（{time.time() - t1:.0f} 秒）", flush=True)
        print("[安裝程式]", flush=True)
        from build_installer import build as build_installer

        build_installer(args.out)


if __name__ == "__main__":
    main()
