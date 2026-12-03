"""產生 hoyotts/data/npc_gender.json：NPC 名字（簡體、正規化）→ "m"／"f"。

資料來源：社群整理的公開資料集 DimbreathBot/AnimeGameData（https://github.com/DimbreathBot/AnimeGameData）。
NpcExcelConfigData 的 bodyType（體型）只到 6.7 版還有，7.0 起沒有了，所以固定用 6.7 那個 commit；
名字用同一個 commit 的繁中文字表（TextMapCHT + TextMap_MediumCHT）。

同一個名字可能有好幾筆 NPC（不同場景、不同時期），用多數決：男女其中一邊至少是另一邊的兩倍才算。
小孩、老人、其他體型分不出男女，不採用。

    python tools/build_npc_gender.py
"""

from __future__ import annotations

import collections
import json
import os
import sys
import tempfile

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from hoyotts.engine import t2s  # noqa: E402
from hoyotts.voices import normalize  # noqa: E402

REPO = "DimbreathBot/AnimeGameData"
COMMIT = "82e74382e7788e318ad41fca926739a752c0bed6"  # CNRELWin6.7.0：最後一個有 bodyType 的版本
FILES = ["ExcelBinOutput/NpcExcelConfigData.json", "TextMap/TextMapCHT.json", "TextMap/TextMap_MediumCHT.json"]
OUT = os.path.join(ROOT, "hoyotts", "data", "npc_gender.json")

MALE = {"NPC_MALE", "NPC_MUSCLEMAN", "NPC_BOY", "AVATAR_BOY", "AVATAR_MALE", "Chongyun", "Bennett"}
FEMALE = {"NPC_FEMALE", "NPC_GIRL", "AVATAR_GIRL", "AVATAR_LADY", "AVATAR_LOLI",
          "Ningguang", "Barbara", "Diona", "Noel", "Collei"}


def fetch(path: str, tmp: str):
    """用 GitHub API 給的下載網址（raw 網址偶爾會拿到舊的快取）。"""
    meta = requests.get(f"https://api.github.com/repos/{REPO}/contents/{path}", params={"ref": COMMIT}, timeout=60)
    meta.raise_for_status()
    info = meta.json()
    dst = os.path.join(tmp, os.path.basename(path))
    with requests.get(info["download_url"], stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(dst, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    if os.path.getsize(dst) != info["size"]:
        raise RuntimeError(f"{path} 下載不完整（{os.path.getsize(dst)} / {info['size']}）")
    print(f"  {path}  {info['size'] / 1e6:.1f} MB", flush=True)
    with open(dst, encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    print(f"下載 {REPO}@{COMMIT[:10]}", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        npc, *maps = [fetch(p, tmp) for p in FILES]
    names: dict[str, str] = {}
    for m in maps:
        names.update(m)
    votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for e in npc:
        name = names.get(str(e.get("nameTextMapHash")), "").strip()
        key = normalize(t2s(name))
        if not key or key.lower().startswith("beyond") or any(c.isdigit() for c in key):
            continue  # 沒名字、測試用、編號 NPC
        body = e.get("bodyType", "")
        if body in MALE:
            votes[key]["m"] += 1
        elif body in FEMALE:
            votes[key]["f"] += 1
    table = {}
    for key, c in sorted(votes.items()):
        if c["m"] >= 2 * c["f"] and c["m"]:
            table[key] = "m"
        elif c["f"] >= 2 * c["m"] and c["f"]:
            table[key] = "f"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"source": f"https://github.com/{REPO}/tree/{COMMIT}", "version": "6.7", "names": table},
                  f, ensure_ascii=False, indent=0, sort_keys=False)
        f.write("\n")
    print(f"完成：{OUT}（{len(table)} 個名字，男 {sum(v == 'm' for v in table.values())}、"
          f"女 {sum(v == 'f' for v in table.values())}，{os.path.getsize(OUT) / 1e3:.0f} KB）")


if __name__ == "__main__":
    main()
