"""檢查 GitHub 上有沒有新版本（開啟時在背景查一次）。"""

from __future__ import annotations

import re

from . import __version__

REPO = "partner0487/hoyoTTS"
RELEASES_URL = f"https://github.com/{REPO}/releases"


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


def latest_release(timeout: float = 5) -> tuple[str, str] | None:
    """(版本標籤, 下載頁網址)；還沒有發布版本、沒有網路或查詢失敗回傳 None。"""
    import requests

    try:
        r = requests.get(f"https://api.github.com/repos/{REPO}/releases/latest", timeout=timeout,
                         headers={"Accept": "application/vnd.github+json"})
        if r.status_code != 200:
            return None
        data = r.json()
        return data.get("tag_name", ""), data.get("html_url") or RELEASES_URL
    except Exception:
        return None


def check() -> tuple[str, str] | None:
    """有比目前新的版本就回傳 (版本標籤, 下載頁網址)。"""
    rel = latest_release()
    if rel and is_newer(rel[0]):
        return rel
    return None
