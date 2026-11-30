"""啟動本機 GPT-SoVITS API（api_v2.py），並關掉 cudnn.benchmark。

GPT-SoVITS 的 GPT_SoVITS/Accel/PyTorch 在 import 時設定 cudnn.benchmark = True，
每遇到新的輸入長度就重新搜尋卷積演算法。遊戲台詞每句長度都不同，
實測 4090 上每句會多花 4–5 秒，所以先 import 那個模組再把它關掉，
之後 api_v2 再 import 時會拿到快取的模組，不會被設回 True。

另外加一個 /stop：中止正在合成的句子（玩家已經點到下一句時用）。

用法（參數直接轉給 api_v2.py）：
    python tts_server.py [-a 127.0.0.1] [-p 9880]
"""

import os
import runpy
import sys

GSV_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "GPT-SoVITS")

os.chdir(GSV_DIR)  # api_v2 與設定檔都用相對於 GPT-SoVITS 根目錄的路徑
sys.path.insert(0, GSV_DIR)

import torch  # noqa: E402
import GPT_SoVITS.Accel.PyTorch  # noqa: E402,F401  在 import 時把 benchmark 設成 True

torch.backends.cudnn.benchmark = False

# 角色模型都是 v4，啟動時直接載 v4 底模（GPT-SoVITS 預設會先載 v2）。
# 設定檔放在專案根目錄、不放進 git。api_v2 切換角色時會把路徑改寫成該角色的權重，
# 所以每次啟動都重寫，免得那個角色的模型被刪掉後伺服器起不來。
CONFIG = os.path.join(os.path.dirname(GSV_DIR), "tts_infer.yaml")
with open(CONFIG, "w", encoding="utf-8") as f:
    f.write(
        "custom:\n"
        "  bert_base_path: GPT_SoVITS/pretrained_models/chinese-roberta-wwm-ext-large\n"
        "  cnhuhbert_base_path: GPT_SoVITS/pretrained_models/chinese-hubert-base\n"
        f"  device: {'cuda' if torch.cuda.is_available() else 'cpu'}\n"
        f"  is_half: {'true' if torch.cuda.is_available() else 'false'}\n"
        "  t2s_weights_path: GPT_SoVITS/pretrained_models/s1v3.ckpt\n"
        "  version: v4\n"
        "  vits_weights_path: GPT_SoVITS/pretrained_models/gsv-v4-pretrained/s2Gv4.pth\n"
    )
args = sys.argv[1:]
if "-c" not in args and "--tts_config" not in args:
    args = ["-c", CONFIG] + args

sys.argv = [os.path.join(GSV_DIR, "api_v2.py")] + args
# 不用 run_name="__main__"，這樣 api_v2 只會建好 APP 與模型、不會自己啟動 uvicorn，
# 讓我們先加上 /stop 再啟動。
g = runpy.run_path(sys.argv[0], run_name="hoyotts_api_v2")
APP, tts_pipeline = g["APP"], g["tts_pipeline"]


def _install_voice_cache(tp, size: int) -> None:
    """換角色時把剛才的模型留在顯示卡上，換回來時直接切回去，不重讀硬碟。

    原本每次 set_gpt_weights／set_sovits_weights 都要：讀 GPT 權重兩次（模型＋加速用的 CUDA graph）、
    讀 SoVITS 底模和角色 LoRA 再合併、重算參考音。劇情常常兩個角色輪流說話，每句因此多 8 秒左右。
    這裡保留最近 size 個角色（每個約 0.6GB 顯示記憶體），超過就丟掉最久沒用的。
    """
    import collections

    from GPT_SoVITS.TTS_infer_pack import TTS as tts_mod  # noqa: F401  確認模組已載入

    cfg = tp.configs
    T2S_CFG = ("t2s_weights_path", "hz", "max_sec", "mute_emb_sim_matrix")
    VITS_CFG = ("vits_weights_path", "filter_length", "segment_size", "sampling_rate", "hop_length",
                "win_length", "n_speakers", "semantic_frame_rate", "version", "languages", "use_vocoder")

    def snap(names):
        return {k: getattr(cfg, k, None) for k in names}

    def restore(d):
        for k, v in d.items():
            setattr(cfg, k, v)

    def key_of(path):
        return os.path.normcase(os.path.abspath(path))

    t2s_cache, vits_cache = collections.OrderedDict(), collections.OrderedDict()
    cur = {"t2s": None, "vits": None}

    def evict(cache, close):
        while len(cache) > size:
            _, e = cache.popitem(last=False)
            close(e)
            torch.cuda.empty_cache()

    def close_t2s(e):
        if e.get("accel") is not None:
            try:
                e["accel"].close()
            except Exception:
                pass
        e.clear()

    orig_t2s, orig_vits = tp.init_t2s_weights, tp.init_vits_weights

    def init_t2s(weights_path):
        k = key_of(weights_path)
        if k == cur["t2s"]:
            return
        if cur["t2s"] in t2s_cache:  # 把目前的（含之後才建好的 CUDA graph）收起來
            t2s_cache[cur["t2s"]]["accel"] = tp.t2s_accel
            tp.t2s_accel = None
        if k in t2s_cache:
            e = t2s_cache[k]
            t2s_cache.move_to_end(k)
            tp.t2s_model, tp.t2s_accel = e["model"], e["accel"]
            restore(e["cfg"])
            print(f"[hoyoTTS] GPT 權重從快取切換：{weights_path}", flush=True)
        else:
            orig_t2s(weights_path)
            t2s_cache[k] = {"model": tp.t2s_model, "accel": None, "cfg": snap(T2S_CFG)}
            evict(t2s_cache, close_t2s)
        cur["t2s"] = k

    def init_vits(weights_path):
        k = key_of(weights_path)
        if k == cur["vits"]:
            return
        if cur["vits"] in vits_cache:  # 參考音的特徵跟著 SoVITS 模型存
            vits_cache[cur["vits"]]["prompt"] = dict(tp.prompt_cache, refer_spec=list(tp.prompt_cache["refer_spec"]))
        if k in vits_cache:
            e = vits_cache[k]
            vits_cache.move_to_end(k)
            tp.vits_model, tp.is_v2pro = e["model"], e["is_v2pro"]
            restore(e["cfg"])
            if e.get("prompt"):
                tp.prompt_cache.update(e["prompt"], refer_spec=list(e["prompt"]["refer_spec"]))
            print(f"[hoyoTTS] SoVITS 權重從快取切換：{weights_path}", flush=True)
        else:
            orig_vits(weights_path)
            # 參考音要用新模型重算
            tp.prompt_cache.update(ref_audio_path=None, prompt_semantic=None, refer_spec=[])
            vits_cache[k] = {"model": tp.vits_model, "is_v2pro": tp.is_v2pro, "cfg": snap(VITS_CFG), "prompt": None}
            evict(vits_cache, lambda e: e.clear())
        cur["vits"] = k

    tp.init_t2s_weights, tp.init_vits_weights = init_t2s, init_vits


def _default_cache_size() -> int:
    """依顯示記憶體決定留幾個角色：遊戲本身也要用顯示卡，小卡少留一點。"""
    if not torch.cuda.is_available():
        return 0
    gb = torch.cuda.get_device_properties(0).total_memory / 2**30
    return 4 if gb >= 16 else 2 if gb >= 10 else 1


def _speed_up_sovits_load(tp) -> None:
    """角色不在快取時，載入 SoVITS 從約 2 秒縮到 0.8 秒左右。

    角色的 SoVITS 是 LoRA，每次載入都要先讀底模（s2Gv4.pth，約 770MB）再合併。
    這裡把底模留在記憶體（load_state_dict 是把數值複製進模型，不會改到這份字典，可以重複用），
    並跳過建模型時用不到的隨機初始化。
    """
    from GPT_SoVITS.TTS_infer_pack import TTS as tts_mod

    def key_of(path):
        return os.path.normcase(os.path.abspath(path))

    bases = {key_of(c["vits_weights_path"]) for c in tp.configs.default_configs.values()
             if c.get("vits_weights_path")}
    kept = {}
    orig = tts_mod.load_sovits_new

    def load(path):
        k = key_of(path)
        if k not in bases:
            return orig(path)
        if k not in kept:
            kept.clear()  # 只留一份底模
            kept[k] = orig(path)
        return kept[k]

    tts_mod.load_sovits_new = load

    # 建 SoVITS 模型時 PyTorch 會先把每層權重隨機初始化（約 1 秒），
    # 但接著就會被底模整份蓋掉（底模涵蓋所有參數），所以建模型時跳過初始化。
    import contextlib

    @contextlib.contextmanager
    def no_init():
        names = ("uniform_", "normal_", "kaiming_uniform_", "kaiming_normal_", "xavier_uniform_",
                 "xavier_normal_", "trunc_normal_", "orthogonal_")
        saved = {n: getattr(torch.nn.init, n) for n in names}
        for n in names:
            setattr(torch.nn.init, n, lambda tensor, *a, **k: tensor)
        try:
            yield
        finally:
            for n, f in saved.items():
                setattr(torch.nn.init, n, f)

    real_v3 = tts_mod.SynthesizerTrnV3

    def build_v3(*args, **kwargs):
        with no_init():
            return real_v3(*args, **kwargs)

    tts_mod.SynthesizerTrnV3 = build_v3


_speed_up_sovits_load(tts_pipeline)

VOICE_CACHE = int(os.environ.get("HOYOTTS_VOICE_CACHE") or _default_cache_size())
if VOICE_CACHE > 0 and torch.cuda.is_available():
    _install_voice_cache(tts_pipeline, VOICE_CACHE)


# hoyoTTS 用來確認伺服器是不是這一版（舊版留在背景的伺服器沒有快取，要重開）
SERVER_VERSION = 3


@APP.get("/hoyotts")
async def hoyotts_info():
    return {"version": SERVER_VERSION, "voice_cache": VOICE_CACHE}


@APP.get("/stop")
async def stop_current():
    """中止正在合成的句子（在句子切段之間生效）。玩家點到下一句時用。"""
    tts_pipeline.stop()
    return {"message": "stopping"}


if __name__ == "__main__":
    import uvicorn

    host = g["host"]
    uvicorn.run(app=APP, host=None if host == "None" else host, port=g["port"], workers=1)
