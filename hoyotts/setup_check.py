"""開啟時的環境檢查：顯示卡、驅動、GPT-SoVITS 底模。給第一次用（或剛解壓整合包）的人看哪裡缺。"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass

from .config import ROOT

# PyTorch cu128 需要的 NVIDIA 驅動版本（Windows）
MIN_DRIVER = 570
# 一定要有的底模（相對於 GPT-SoVITS/GPT_SoVITS/pretrained_models）
BASE_MODELS = [
    "s1v3.ckpt",
    "gsv-v4-pretrained/s2Gv4.pth",
    "gsv-v4-pretrained/vocoder.pth",
    "chinese-roberta-wwm-ext-large",
    "chinese-hubert-base",
]
# 沒有任何角色模型時建議先下載的（空／荧＝旅行者哥哥／妹妹，也是後備；旁白；派蒙最常出現）
STARTER_VOICES = ["空", "荧", "旁白", "派蒙"]


@dataclass
class GPU:
    name: str
    driver: str
    vram_gb: float

    @property
    def driver_major(self) -> int:
        try:
            return int(self.driver.split(".")[0])
        except ValueError:
            return 0


def find_gpu() -> GPU | None:
    """用 nvidia-smi 查第一張 NVIDIA 顯示卡；沒有（或沒裝驅動）回傳 None。"""
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout.strip().splitlines()
    except (OSError, subprocess.SubprocessError):
        return None
    if not out:
        return None
    parts = [p.strip() for p in out[0].split(",")]
    if len(parts) < 3:
        return None
    try:
        vram = float(parts[2]) / 1024
    except ValueError:
        vram = 0.0
    return GPU(parts[0], parts[1], vram)


def missing_base_models(gsv_dir: str | None = None) -> list[str]:
    d = os.path.join(gsv_dir or os.path.join(ROOT, "GPT-SoVITS"), "GPT_SoVITS", "pretrained_models")
    return [m for m in BASE_MODELS if not os.path.exists(os.path.join(d, m))]


def check(parallel_options: bool = True) -> list[tuple[str, str]]:
    """回傳 [(等級, 訊息)]，等級是 "error"（不能用）或 "warn"（能用但要注意）。"""
    out: list[tuple[str, str]] = []
    gpu = find_gpu()
    if gpu is None:
        out.append(("error", "找不到 NVIDIA 顯示卡（或沒有安裝顯示卡驅動）。語音合成需要 NVIDIA 顯示卡。"))
    else:
        if gpu.driver_major < MIN_DRIVER:
            out.append(("error", f"顯示卡驅動太舊（{gpu.driver}），需要 {MIN_DRIVER} 版以上，請到 NVIDIA 官網更新驅動。"))
        need = 6 if parallel_options else 4
        if 0 < gpu.vram_gb < need:
            tip = "；可以在 config.json 把 server 的 parallel_options 設成 false 省約 2.6GB" if parallel_options else ""
            out.append(("warn", f"顯示記憶體只有 {gpu.vram_gb:.0f}GB（{gpu.name}），遊戲同時開著可能不夠{tip}。"))
    miss = missing_base_models()
    if miss:
        out.append(("error", "GPT-SoVITS 底模缺少：" + "、".join(miss) + "。請重新下載完整的整合包。"))
    return out
