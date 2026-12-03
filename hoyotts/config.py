"""設定：預設值寫在這裡，使用者改過的存到專案根目錄的 config.json。"""

from __future__ import annotations

import copy
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "config.json")

# 區域座標以 1920×1080 為基準，實際會依遊戲畫面大小等比換算。
DEFAULTS: dict = {
    # 角色模型資料夾：預設放在程式旁邊的 models\（整合包解壓到哪都能用；可以在「設定」改到別的 SSD）
    "models_dir": os.path.join(ROOT, "models"),
    "game": "原神",
    "lang": "中文",
    "process_name": "GenshinImpact.exe",
    # parallel_options：另開一個伺服器（port+1）只念選項，選項跟台詞同時合成（多用約 2～3GB 顯示記憶體）
    "server": {"host": "127.0.0.1", "port": 9880, "autostart": True, "parallel_options": True},
    "voices": {
        "fallback": "空",   # 找不到對應模型的 NPC
        "options": "空",    # 旅行者的對話選項
        "narrator": "旁白",  # 沒有角色名的旁白
        # 找不到模型的 NPC 判斷得出男女時用（判斷不出來才用 fallback）
        "male": "空",
        "female": "荧",
    },
    # 旅行者選哥哥還是妹妹（模型名）："空" 或 "荧"。決定選項和「旅行者」台詞的聲音
    "traveler": "空",
    "aliases": {},
    # 玩家手動指定的 NPC 男女（簡體、正規化的名字 → "m"／"f"），優先於自動判斷
    "npc_gender": {},  # OCR 角色名（簡體）→ 模型名，例如 {"旅行者": "空"}
    "read_options": True,
    # 文字辨識："rapid"＝RapidOCR（PaddleOCR 模型，較準，讀不到時才用 Windows OCR）；"windows"＝只用 Windows OCR
    "ocr_engine": "rapid",
    "volume": 1.0,
    "speed": 1.0,
    # SoVITS v4 解碼步數：16 跟 32 聽不出差別，合成約快 30–40%；想要最好的音質可以改回 32
    "sample_steps": 16,
    # 一句台詞切成幾段後，最多幾段一起合成（同時算比一段一段快，4090 上長句約快一半；音質一樣）
    "batch_size": 4,
    # 邊合成邊念：一句的第一小段先合成先念，念的時候再合成剩下的（開口不用等整句合成完）
    "stream": True,
    # 台詞還在打字時就先載入該角色的聲音（伺服器空著才會做），台詞完整時不用再等載入
    "preload": True,
    "poll_interval": 0.15,  # 秒
    "stable_frames": 2,     # 文字連續幾次不變才開始念（等打字動畫結束）
    # 念到剩不到這麼多秒時點下一段：先念完這句，下一句在背景合成好接著念。
    # 剩更多才點就當作要跳過，立刻打斷。0＝一律打斷。
    "finish_tail": 3.0,
    # 自動過劇情：台詞念完按空白鍵（line_action="click" 改成點對話框），選項念完按 F 選第一個。
    # method="window" 直接送給原神視窗（不動滑鼠、遊戲在背景也可以）；"screen" 模擬真的鍵盤滑鼠（遊戲要在前景）。
    # 都要以系統管理員身分執行（原神是系統管理員身分）。
    "auto_play": {"enabled": False, "delay": 0.6, "method": "window", "line_action": "space",
                  "click": [960, 950], "option_key": "F"},
    # 各角色模型音量不一：統一到差不多的音量（每個角色各自記平均音量，句子裡的輕重照舊）
    "normalize": True,
    # 按視窗的 X："ask"＝每次詢問，"tray"＝縮到右下角系統匣（從系統匣選單結束），"exit"＝結束程式
    "close_action": "ask",
    # 遇到沒有語音包的角色：先查下載清單有沒有；True＝有就自動在背景下載，False＝只提示
    "auto_download_missing": False,
    # 開啟時查 GitHub 有沒有新版本（有的話標題列會出現提示）
    "check_update": True,
    # 介面大小（1.0＝100%）：字和視窗一起放大縮小，重開程式後生效
    "ui_scale": 1.0,
    # 迷你視窗（開啟時放在遊戲螢幕右上角）：open＝下次開啟時直接用迷你視窗；
    # alpha＝不透明度（0.3～1，在迷你視窗上滾滑鼠滾輪調整）
    # auto_hide＝沒有對話時自動隱藏，有對話才出現（不擋遊戲畫面）
    "mini": {"open": False, "alpha": 0.8, "auto_hide": True},
    "hotkeys": {"stop": "Ctrl+F7", "pause": "Ctrl+F8", "replay": "Ctrl+F9"},  # 單獨 F7–F9 常被其他程式占用，F1–F5 是遊戲的
    "regions": {
        "name": [560, 845, 1360, 895],
        "text": [260, 903, 1660, 1000],
        "options": [1318, 380, 1830, 845],
    },
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: str = CONFIG_PATH) -> dict:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return _merge(DEFAULTS, json.load(f))
    return copy.deepcopy(DEFAULTS)


def save_config(cfg: dict, path: str = CONFIG_PATH) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)
