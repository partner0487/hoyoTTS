"""新版本：檢查 GitHub Release、在程式裡直接更新。

Release 上有兩種東西：
- hoyoTTS-update-v<版本>-r<環境版本>.zip：只有程式檔（幾 MB）。環境版本（RUNTIME_VERSION）跟目前一樣時，
  下載它、核對 SHA256、蓋掉舊的程式檔，重新開啟就好。
- hoyoTTS-Setup-v<版本>.exe：Python 套件或 GPT-SoVITS 有變（環境版本不同）時，下載安裝程式裝到同一個資料夾
  （設定、角色模型、紀錄會留著）。
從原始碼（git）執行的不自動更新，用 git pull。
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass, field
from typing import Callable

from . import RUNTIME_VERSION, __version__

REPO = "partner0487/hoyoTTS"
RELEASES_URL = f"https://github.com/{REPO}/releases"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPDATE_RE = re.compile(r"^hoyoTTS-update-v([\d.]+)-r(\d+)\.zip$")
# 更新時不碰的（使用者的東西、環境）
KEEP = ("config.json", "models/", "logs/", "runtime/", "GPT-SoVITS/", "_update/", ".git/")


def parse_version(v: str) -> tuple[int, ...]:
    """"v1.10.0" → (1, 10, 0)；看不懂的回傳 ()。"""
    m = re.match(r"^\s*v?(\d+(?:\.\d+)*)", v or "")
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def is_newer(remote: str, local: str = __version__) -> bool:
    r, l = parse_version(remote), parse_version(local)
    if not r or not l:
        return False
    n = max(len(r), len(l))
    return r + (0,) * (n - len(r)) > l + (0,) * (n - len(l))


@dataclass
class Asset:
    name: str
    url: str
    size: int
    sha256: str = ""  # GitHub 的 digest（"sha256:..."），舊的 Release 可能沒有


@dataclass
class Release:
    tag: str
    page: str
    notes: str = ""
    assets: dict[str, Asset] = field(default_factory=dict)

    @property
    def version(self) -> str:
        return self.tag.lstrip("v")


def latest_release(timeout: float = 8) -> Release | None:
    """最新的正式版（不含 pre-release）；還沒有、沒網路或查詢失敗回傳 None。"""
    import requests

    try:
        r = requests.get(f"https://api.github.com/repos/{REPO}/releases/latest", timeout=timeout,
                         headers={"Accept": "application/vnd.github+json"})
        if r.status_code != 200:
            return None
        data = r.json()
    except Exception:
        return None
    assets = {}
    for a in data.get("assets") or []:
        digest = a.get("digest") or ""
        assets[a["name"]] = Asset(a["name"], a["browser_download_url"], int(a.get("size") or 0),
                                  digest.split(":", 1)[1].lower() if digest.startswith("sha256:") else "")
    return Release(data.get("tag_name", ""), data.get("html_url") or RELEASES_URL, data.get("body") or "", assets)


def check() -> Release | None:
    """有比目前新的版本就回傳它。"""
    rel = latest_release()
    return rel if rel and is_newer(rel.tag) else None


def is_dev(root: str | None = None) -> bool:
    """從原始碼（git clone）執行：不自動更新，免得蓋掉開發中的檔案。"""
    root = root or ROOT
    return os.path.exists(os.path.join(root, ".git"))


def plan(rel: Release, root: str | None = None) -> tuple[str, Asset | None]:
    """怎麼更新到 rel：
    ("patch", 更新檔)：只換程式檔；("installer", 安裝程式)：環境有變，要重裝；
    ("dev", None)：原始碼版，用 git pull；("page", None)：Release 上沒有可用的檔案，只能開下載頁。"""
    root = root or ROOT
    if is_dev(root):
        return "dev", None
    for a in rel.assets.values():
        m = UPDATE_RE.match(a.name)
        if m and int(m.group(2)) == RUNTIME_VERSION:
            return "patch", a
    setup = rel.assets.get(f"hoyoTTS-Setup-v{rel.version}.exe")
    return ("installer", setup) if setup else ("page", None)


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(asset: Asset, dest: str, progress: Callable[[int, int], None] | None = None,
             stop: Callable[[], bool] | None = None) -> str:
    """下載到 dest（斷掉可以接著下載），核對大小和 SHA256。回傳檔案路徑。"""
    import requests

    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    if asset.size and have > asset.size:
        os.remove(part)
        have = 0
    if not asset.size or have < asset.size:
        headers = {"Range": f"bytes={have}-"} if have else {}
        with requests.get(asset.url, headers=headers, stream=True, timeout=30) as r:
            if r.status_code not in (200, 206):
                raise RuntimeError(f"下載失敗（HTTP {r.status_code}）")
            if r.status_code == 200:
                have = 0  # 伺服器不支援續傳：從頭來
            total = asset.size or have + int(r.headers.get("Content-Length") or 0)
            with open(part, "ab" if have else "wb") as f:
                for chunk in r.iter_content(1 << 16):
                    if stop and stop():
                        raise InterruptedError("已取消")
                    f.write(chunk)
                    have += len(chunk)
                    if progress:
                        progress(have, total)
    if asset.size and os.path.getsize(part) != asset.size:
        raise RuntimeError("下載的檔案大小不對，請再試一次")
    if asset.sha256 and _sha256(part) != asset.sha256:
        os.remove(part)
        raise RuntimeError("下載的檔案核對失敗（SHA256 不符），請再試一次")
    os.replace(part, dest)
    return dest


def _kept(rel: str) -> bool:
    return any(rel == k or rel.startswith(k) for k in KEEP)


def apply_patch(zip_path: str, root: str | None = None) -> int:
    """把更新檔裡的程式檔蓋到 root。檔案清單（files.txt）上舊版有、新版沒有的檔案刪掉。
    途中出錯就把動過的檔案還原。回傳換掉的檔案數。"""
    root = root or ROOT
    with zipfile.ZipFile(zip_path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        for n in names:
            if n.startswith("/") or "\\" in n or ".." in n.split("/") or ":" in n:
                raise RuntimeError(f"更新檔裡有不合法的路徑：{n}")
        if "main.py" not in names or "hoyotts/__init__.py" not in names:
            raise RuntimeError("更新檔不完整")
        names = [n for n in names if not _kept(n)]
        work = os.path.join(root, "_update")
        backup = os.path.join(work, "backup")
        shutil.rmtree(backup, ignore_errors=True)
        old_list = os.path.join(root, "files.txt")
        old = set()
        if os.path.exists(old_list):
            with open(old_list, encoding="utf-8") as f:
                old = {x.strip() for x in f if x.strip()}
        stale = sorted(x for x in old - set(names) if not _kept(x) and ".." not in x.split("/"))
        touched: list[tuple[str, bool]] = []  # (相對路徑, 原本有沒有這個檔)
        try:
            for n in names + stale:
                dst = os.path.join(root, *n.split("/"))
                existed = os.path.exists(dst)
                if existed:
                    b = os.path.join(backup, *n.split("/"))
                    os.makedirs(os.path.dirname(b), exist_ok=True)
                    shutil.copy2(dst, b)
                touched.append((n, existed))
                if n in stale:
                    if existed:
                        os.remove(dst)
                    continue
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with z.open(n) as src, open(dst, "wb") as out:
                    shutil.copyfileobj(src, out)
        except Exception:
            for n, existed in reversed(touched):
                dst = os.path.join(root, *n.split("/"))
                try:
                    if existed:
                        shutil.copy2(os.path.join(backup, *n.split("/")), dst)
                    elif os.path.exists(dst):
                        os.remove(dst)
                except OSError:
                    pass
            raise
    shutil.rmtree(backup, ignore_errors=True)
    return len(names)


def mark_updated(old_version: str, root: str | None = None) -> None:
    """重開後顯示「已更新」用。"""
    root = root or ROOT
    os.makedirs(os.path.join(root, "_update"), exist_ok=True)
    with open(os.path.join(root, "_update", "updated.txt"), "w", encoding="utf-8") as f:
        f.write(old_version)


def pop_updated(root: str | None = None) -> str | None:
    """剛更新完：回傳更新前的版本（只回傳一次），順便清掉下載的更新檔。"""
    root = root or ROOT
    p = os.path.join(root, "_update", "updated.txt")
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as f:
            old = f.read().strip()
    finally:
        shutil.rmtree(os.path.join(root, "_update"), ignore_errors=True)
    return old


def restart(root: str | None = None) -> None:
    """重新開啟 hoyoTTS（啟動器 hoyoTTS.exe；沒有就直接用目前的 Python 開 main.py）。
    呼叫前要先放掉單一執行個體的 mutex、關掉 TTS 伺服器。"""
    root = root or ROOT
    exe = os.path.join(root, "hoyoTTS.exe")
    if os.path.exists(exe):
        subprocess.Popen([exe], cwd=root)
        return
    py = sys.executable
    w = os.path.join(os.path.dirname(py), "pythonw.exe")
    subprocess.Popen([w if os.path.exists(w) else py, os.path.join(root, "main.py")], cwd=root)


def run_installer(setup: str, root: str | None = None) -> None:
    """執行新版安裝程式，裝到目前的資料夾。"""
    root = root or ROOT
    subprocess.Popen([setup, f"/dir={root}"], cwd=os.path.dirname(setup))
