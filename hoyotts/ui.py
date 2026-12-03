"""hoyoTTS 圖形介面（tkinter，藍粉主題）。"""

from __future__ import annotations

import os
import queue
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from . import __version__
from . import voices as V
from .config import ROOT, load_config, save_config
from .engine import Engine, t2s
from .hotkeys import GlobalHotkeys

UI_FONT = "Microsoft JhengHei UI"
FONT = (UI_FONT, 10)
FONT_BOLD = (UI_FONT, 10, "bold")
FONT_BIG = (UI_FONT, 13)
FONT_NAME = (UI_FONT, 13, "bold")
FONT_TITLE = (UI_FONT, 16, "bold")

# 藍粉主題：藍色為主，粉色點綴（開始按鈕、對話色帶、選項、朗讀中、勾選框）
BG = "#eef3fb"          # 視窗底色
CARD = "#ffffff"        # 卡片、分頁內容
FG = "#1c2a40"          # 主要文字
MUTED = "#5f6f88"       # 次要文字
BORDER = "#cdd9ee"
BLUE = "#3b6fd8"        # 主色
BLUE_DARK = "#24418a"   # 標題列、按下
BLUE_HOVER = "#4f82e6"
BLUE_SOFT = "#dce6f8"   # 一般按鈕、分頁標籤
BLUE_SOFT_HOVER = "#c8d8f4"
HEADER_MUTED = "#b8c9ee"
PINK = "#e8739e"        # 點綴色
PINK_DARK = "#c4507b"
PINK_HOVER = "#f08bb0"
PINK_SOFT = "#fbe1ea"

# 旅行者：顯示文字 → 模型名
TRAVELERS = {"空（哥哥）": "空", "熒（妹妹）": "荧"}

# 按 X 時：顯示文字 → 設定值
CLOSE_ACTIONS = {"每次詢問": "ask", "縮到系統匣": "tray", "結束程式": "exit"}

# 介面大小：顯示文字 → 倍率
UI_SCALES = {"90%": 0.9, "100%": 1.0, "115%": 1.15, "130%": 1.3, "150%": 1.5}
_SCALE = 1.0  # 開啟時依設定決定（tk scaling 只能在建立元件前設）


def px(n: float) -> int:
    """以 100% 介面設計的像素，換成目前介面大小的像素。"""
    return int(round(n * _SCALE))


def _apply_scale(root: tk.Tk, scale) -> None:
    global _SCALE
    try:
        scale = min(2.0, max(0.75, float(scale)))
    except (TypeError, ValueError):
        scale = 1.0
    _SCALE = scale
    if scale != 1.0:
        # 字型是用「點」指定的，tk scaling 一改就整體放大縮小
        root.tk.call("tk", "scaling", float(root.tk.call("tk", "scaling")) * scale)


# 自動過劇情的選項：顯示文字 → 設定值
LINE_ACTIONS = {"空白鍵": "space", "滑鼠點擊": "click"}
INPUT_METHODS = {"送到原神視窗（不動滑鼠，遊戲可在背景）": "window", "模擬鍵盤滑鼠（遊戲要在前景）": "screen"}

# 標題列上的狀態燈（深藍底）
OK, WARN, BAD, OFF = "#7ee0b0", "#ffd45c", "#ff7b7b", "#8a9cc0"

# 狀態膠囊：狀態 → (底色, 字色, 說明)
PHASES = {
    "未啟動": ("#5f6f88", "#ffffff", "按「開始」監聽遊戲"),
    "待機中": ("#3557a8", "#e4ecfb", "等待下一段劇情對話"),
    "對話中": (BLUE_SOFT, BLUE_DARK, "辨識台詞中"),
    "合成中": ("#b9cdf3", BLUE_DARK, "語音合成中…"),
    "朗讀中": ("#f7a8c4", "#5a1530", "快念完時就可以點下一段"),
    "已暫停": ("#ffd45c", "#4a3a00", "朗讀已暫停"),
}


def _setup_style(root: tk.Tk) -> None:
    root.configure(bg=BG)
    # 不用 "*Font"：它會蓋掉 ttk 樣式裡設的字型（標題、大字）。ttk 的字型在下面的 "." 樣式設。
    for cls in ("Listbox", "Text", "Entry", "Label", "Button"):
        root.option_add(f"*{cls}.Font", FONT)
    root.option_add("*TCombobox*Listbox.Font", FONT)
    root.option_add("*TCombobox*Listbox.selectBackground", BLUE)
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
    st = ttk.Style(root)
    st.theme_use("clam")  # clam 才能自訂顏色
    st.configure(".", background=BG, foreground=FG, font=FONT, bordercolor=BORDER, lightcolor=BG,
                 darkcolor=BG, troughcolor=BLUE_SOFT, focuscolor=BLUE, fieldbackground=CARD,
                 selectbackground=BLUE, selectforeground="#ffffff")
    st.configure("TFrame", background=BG)
    st.configure("Card.TFrame", background=CARD)
    st.configure("Header.TFrame", background=BLUE_DARK)
    st.configure("TLabel", background=CARD, foreground=FG)
    st.configure("Muted.TLabel", background=CARD, foreground=MUTED)
    st.configure("Header.TLabel", background=BLUE_DARK, foreground="#ffffff")
    st.configure("HeaderMuted.TLabel", background=BLUE_DARK, foreground=HEADER_MUTED)
    st.configure("Title.TLabel", background=BLUE_DARK, foreground="#ffffff", font=FONT_TITLE)

    st.configure("TButton", background=BLUE_SOFT, foreground=BLUE_DARK, bordercolor=BORDER,
                 lightcolor=BLUE_SOFT, darkcolor=BLUE_SOFT, padding=(12, 6), relief="flat")
    st.map("TButton", background=[("pressed", BORDER), ("active", BLUE_SOFT_HOVER)],
           lightcolor=[("active", BLUE_SOFT_HOVER)], darkcolor=[("active", BLUE_SOFT_HOVER)])
    st.configure("Accent.TButton", background=PINK, foreground="#ffffff", bordercolor=PINK_DARK,
                 lightcolor=PINK, darkcolor=PINK, font=(UI_FONT, 11, "bold"), padding=(18, 7))
    st.map("Accent.TButton", background=[("pressed", PINK_DARK), ("active", PINK_HOVER)],
           lightcolor=[("active", PINK_HOVER)], darkcolor=[("active", PINK_HOVER)])

    st.configure("TNotebook", background=BG, borderwidth=0, bordercolor=BORDER)
    st.configure("TNotebook.Tab", background=BLUE_SOFT, foreground=BLUE_DARK, padding=(16, 6),
                 bordercolor=BORDER, lightcolor=BLUE_SOFT)
    st.map("TNotebook.Tab", background=[("selected", CARD), ("active", BLUE_SOFT_HOVER)],
           foreground=[("selected", BLUE)], lightcolor=[("selected", CARD)])
    st.configure("TLabelframe", background=CARD, bordercolor=BORDER, lightcolor=CARD, darkcolor=CARD)
    st.configure("TLabelframe.Label", background=CARD, foreground=BLUE_DARK, font=FONT_BOLD)
    st.configure("TCheckbutton", background=CARD, foreground=FG, indicatorbackground=CARD,
                 indicatorforeground="#ffffff")
    st.map("TCheckbutton", background=[("active", CARD)],
           indicatorbackground=[("selected", PINK), ("active", PINK_SOFT)])
    st.configure("Bar.TCheckbutton", background=BG, foreground=BLUE_DARK, font=FONT_BOLD)
    st.map("Bar.TCheckbutton", background=[("active", BG)])
    st.configure("TEntry", fieldbackground=CARD, bordercolor=BORDER, lightcolor=CARD, padding=4)
    st.map("TEntry", bordercolor=[("focus", BLUE)], lightcolor=[("focus", BLUE)])
    for w in ("TCombobox", "TSpinbox"):
        st.configure(w, fieldbackground=CARD, background=BLUE_SOFT, arrowcolor=BLUE_DARK,
                     bordercolor=BORDER, lightcolor=CARD, padding=3)
        st.map(w, bordercolor=[("focus", BLUE)], lightcolor=[("focus", BLUE)],
               fieldbackground=[("readonly", CARD)], selectbackground=[("readonly", CARD)],
               selectforeground=[("readonly", FG)])
    st.configure("Horizontal.TProgressbar", background=BLUE, troughcolor=BLUE_SOFT, bordercolor=BORDER,
                 lightcolor=BLUE, darkcolor=BLUE)
    st.configure("Horizontal.TScale", background=BLUE, troughcolor=BLUE_SOFT, bordercolor=BORDER,
                 lightcolor=BLUE, darkcolor=BLUE)
    st.map("Horizontal.TScale", background=[("active", BLUE_HOVER)])
    st.configure("Vertical.TScrollbar", background=BLUE_SOFT, troughcolor=CARD, bordercolor=CARD,
                 arrowcolor=BLUE_DARK, lightcolor=BLUE_SOFT, darkcolor=BLUE_SOFT)


def _style_tk(w: tk.Widget) -> None:
    """tk 原生元件（Listbox、Text）配色。"""
    w.configure(bg=CARD, fg=FG, relief="flat", borderwidth=0, highlightthickness=1,
                highlightbackground=BORDER, highlightcolor=BLUE, selectbackground=BLUE,
                selectforeground="#ffffff")


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.cfg = load_config()
        self.logq: queue.Queue[str] = queue.Queue()
        self._log_lock = threading.Lock()
        self._log_dir = os.path.join(ROOT, "logs")
        _prune_logs(self._log_dir)
        self._tray_hint = False
        self.engine = Engine(self.cfg, log=self.log)
        self.hotkeys = GlobalHotkeys(log=self.log)
        self.dl_stop = threading.Event()
        self.dl_thread: threading.Thread | None = None
        self.dl_progress: dict[str, tuple[int, int]] = {}
        self.dl_total = self.dl_done = 0
        self.remote_count = 0
        self._preview_win: tk.Toplevel | None = None
        self.mini: MiniWindow | None = None
        self._phase: str | None = None

        root.title(f"hoyoTTS v{__version__}")
        ico = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "icon.ico")
        if os.path.exists(ico):
            try:
                root.iconbitmap(default=ico)
            except tk.TclError:
                pass
            set_window_icon(root, ico)
        _apply_scale(root, self.cfg.get("ui_scale", 1.0))
        # 放大後不要超出螢幕（主螢幕 1080 高、150% 時會超過）
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{min(px(1000), sw - 40)}x{min(px(780), sh - 80)}")
        root.minsize(min(px(840), sw - 40), min(px(640), sh - 80))
        _setup_style(root)

        self._build_header()
        self._build_controls()
        self._build_current()
        self._build_tabs()

        self._bind_hotkeys()
        self.tray = self._start_tray(ico)
        self._dl_pending: list[str] = []  # 等著自動下載的角色（模型名）
        self.engine.on_downloadable = lambda name, m: root.after(0, lambda: self._on_downloadable(name, m))
        root.protocol("WM_DELETE_WINDOW", self._on_x)
        # 介面和背景執行緒沒接住的錯誤也寫進紀錄（紀錄檔才查得到）
        root.report_callback_exception = lambda *exc: self.log(
            "介面錯誤：\n" + "".join(__import__("traceback").format_exception(*exc)).rstrip())
        threading.excepthook = lambda a: self.log(
            f"背景錯誤（{a.thread.name if a.thread else '?'}）：\n"
            + "".join(__import__("traceback").format_exception(a.exc_type, a.exc_value, a.exc_traceback)).rstrip())
        root.after(200, self._tick)
        self.log(f"模型資料夾：{self.cfg['models_dir']}（已下載 {len(self.engine.library.names())} 個角色）")
        from .gameinput import is_admin

        if not is_admin():
            # main.py 開啟時已經要求過系統管理員（UAC 按了「否」才會到這裡），不再問一次
            self.log("⚠ 不是以系統管理員身分執行：遊戲裡的快捷鍵和自動過劇情的點擊會被原神擋掉")
        if self.cfg.get("auto_start", True):
            root.after(300, self.toggle_run)
        if self.cfg["mini"].get("open"):
            root.after(400, self.open_mini)
        root.after(1000, self._startup_checks)
        from . import update

        old = update.pop_updated()
        if old:
            self.log(f"已更新：v{old} → v{__version__}")
        if self.cfg.get("check_update", True):
            root.after(3000, self._check_update)

    # ---------- 版面 ----------
    def _light(self, parent, text):
        f = ttk.Frame(parent, style="Header.TFrame")
        c = tk.Canvas(f, width=px(12), height=px(12), highlightthickness=0, bg=BLUE_DARK)
        dot = c.create_oval(1, 1, px(12) - 1, px(12) - 1, fill=OFF, outline="")
        c.pack(side="left", padx=(0, 6))
        ttk.Label(f, text=text, style="HeaderMuted.TLabel").pack(side="left")
        val = ttk.Label(f, text="—", style="Header.TLabel")
        val.pack(side="left", padx=(6, 0))
        f.pack(side="left", padx=(0, 28))
        return c, dot, val

    def _build_header(self):
        """深藍標題列：名稱、目前狀態、三個狀態燈。"""
        head = ttk.Frame(self.root, style="Header.TFrame", padding=(18, 12, 18, 10))
        head.pack(fill="x")
        top = ttk.Frame(head, style="Header.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="hoyoTTS", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="原神劇情語音朗讀", style="HeaderMuted.TLabel").pack(side="left", padx=(10, 0), pady=(5, 0))
        ttk.Label(top, text=f"v{__version__}", style="Header.TLabel").pack(side="left", padx=(8, 0), pady=(5, 0))
        self.l_check = ttk.Label(top, text="檢查更新", style="HeaderMuted.TLabel", cursor="hand2",
                                 font=(UI_FONT, 10, "underline"))
        self.l_check.pack(side="left", padx=(8, 0), pady=(5, 0))
        self.l_check.bind("<Button-1>", lambda e: self._check_update(manual=True))
        # 有新版本時才顯示（點了開更新視窗）
        self.l_update = tk.Label(top, text="", font=FONT_BOLD, bg=PINK, fg="#ffffff", padx=10, pady=2, bd=0,
                                 cursor="hand2")
        self.l_phase = tk.Label(top, text="", font=FONT_BOLD, padx=14, pady=3, bd=0)
        self.l_phase.pack(side="right")
        self.l_phase_hint = ttk.Label(top, text="", style="HeaderMuted.TLabel")
        self.l_phase_hint.pack(side="right", padx=(0, 10))
        lights = ttk.Frame(head, style="Header.TFrame")
        lights.pack(fill="x", pady=(10, 0))
        self.l_cap = self._light(lights, "遊戲擷取")
        self.l_srv = self._light(lights, "TTS 伺服器")
        self.l_mod = self._light(lights, "角色模型")

    def _build_controls(self):
        bar = ttk.Frame(self.root, padding=(16, 12, 16, 4))
        bar.pack(fill="x")
        hk = self.cfg["hotkeys"]
        self.b_run = ttk.Button(bar, text="▶  開始", style="Accent.TButton", width=8, command=self.toggle_run)
        self.b_run.pack(side="left")
        self.b_pause = ttk.Button(bar, text=f"⏸ 暫停朗讀  {hk['pause']}", command=self.toggle_pause)
        self.b_pause.pack(side="left", padx=(12, 0))
        ttk.Button(bar, text=f"⏹ 停止這句  {hk['stop']}", command=self.engine.interrupt).pack(side="left", padx=(6, 0))
        ttk.Button(bar, text=f"↻ 重念  {hk['replay']}", command=self.engine.replay).pack(side="left", padx=(6, 0))
        ttk.Button(bar, text="▣ 迷你視窗", command=self.open_mini).pack(side="right")
        ttk.Button(bar, text="擷取預覽", command=self.show_preview).pack(side="right", padx=(0, 6))
        self.var_auto_play = tk.BooleanVar(value=self.cfg["auto_play"].get("enabled", False))
        ttk.Checkbutton(bar, text="自動過劇情", style="Bar.TCheckbutton", variable=self.var_auto_play,
                        command=self._toggle_auto_play).pack(side="right", padx=(0, 14))

    def _build_current(self):
        """目前對話卡片，左邊一條粉色色帶。"""
        outer = tk.Frame(self.root, bg=BORDER)
        outer.pack(fill="x", padx=16, pady=(8, 4))
        tk.Frame(outer, bg=PINK, width=px(5)).pack(side="left", fill="y")
        box = ttk.Frame(outer, style="Card.TFrame", padding=(14, 10, 14, 12))
        box.pack(side="left", fill="both", expand=True, padx=(0, 1), pady=1)
        top = ttk.Frame(box, style="Card.TFrame")
        top.pack(fill="x")
        self.v_name = ttk.Label(top, text="—", font=FONT_NAME, foreground=BLUE_DARK)
        self.v_name.pack(side="left")
        self.v_voice = ttk.Label(top, text="", style="Muted.TLabel")
        self.v_voice.pack(side="left", padx=(10, 0))
        self.v_text = ttk.Label(box, text="", font=FONT_BIG, wraplength=px(900), justify="left")
        self.v_text.pack(fill="x", pady=(6, 0))
        self.v_opts = ttk.Label(box, text="", foreground=PINK_DARK, wraplength=px(900), justify="left")
        self.v_opts.pack(fill="x", pady=(4, 0))
        self.v_speaking = ttk.Label(box, text="", style="Muted.TLabel")
        self.v_speaking.pack(fill="x", pady=(6, 0))

        def rewrap(e):
            for w in (self.v_text, self.v_opts, self.v_speaking):
                w.config(wraplength=max(px(300), e.width - px(40)))

        box.bind("<Configure>", rewrap)

    def _build_tabs(self):
        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=16, pady=(8, 16))
        self.nb = nb
        self._tab_log(nb)
        self._tab_settings(nb)
        self._tab_alias(nb)
        self._tab_download(nb)
        self._tab_test(nb)

    def _tab(self, nb, text, padding=14):
        f = ttk.Frame(nb, padding=padding, style="Card.TFrame")
        nb.add(f, text=text)
        return f

    def _tab_log(self, nb):
        f = self._tab(nb, "紀錄", 8)
        bar = ttk.Frame(f, style="Card.TFrame")
        bar.pack(fill="x", pady=(0, 6))
        self.l_stats = ttk.Label(bar, text="", style="Muted.TLabel")
        self.l_stats.pack(side="left")
        ttk.Button(bar, text="清除紀錄", command=self._clear_log).pack(side="right")
        self._stats_key = None
        self.t_log = ScrolledText(f, height=12, font=FONT, state="disabled", wrap="word", padx=10, pady=6)
        _style_tk(self.t_log)
        small = (UI_FONT, 9)
        tc = self.t_log.tag_configure
        tc("time", foreground="#9aa6bb", font=small)
        tc("line", spacing1=px(7), lmargin2=px(62))          # 每句台詞前空一點，一句一段；換行對齊台詞開頭
        tc("name", foreground=BLUE_DARK, font=FONT_BOLD)
        tc("voice", foreground="#8a97ad", font=small)
        tc("synth", foreground="#8a97ad", font=small, lmargin1=px(62), lmargin2=px(62))
        tc("opt", foreground=PINK_DARK, spacing1=px(7), lmargin2=px(62))
        tc("auto", foreground="#7d8aa3")
        tc("warn", foreground="#c0392b", lmargin2=px(62))
        self.t_log.pack(fill="both", expand=True)

    def _clear_log(self):
        self.t_log.config(state="normal")
        self.t_log.delete("1.0", "end")
        self.t_log.config(state="disabled")

    def _voice_combo(self, parent, value):
        cb = ttk.Combobox(parent, values=self.engine.library.names(), width=18)
        cb.set(value)
        return cb

    def _tab_settings(self, nb):
        f = self._tab(nb, "設定")
        v = self.cfg["voices"]
        g = ttk.Labelframe(f, text="聲音", padding=12)
        g.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        # 旅行者（哥哥／妹妹）：決定選項和「旅行者」台詞的聲音
        ttk.Label(g, text="旅行者（選項的聲音）").grid(row=0, column=0, sticky="w", pady=4)
        self.cb_traveler = ttk.Combobox(g, values=list(TRAVELERS), state="readonly", width=18)
        self.cb_traveler.set(next((k for k, x in TRAVELERS.items() if x == self.cfg.get("traveler", "空")),
                                  "空（哥哥）"))
        self.cb_traveler.grid(row=0, column=1, sticky="w", padx=(10, 0))
        rows = [(1, "找不到模型的角色", "fallback"), (2, "旁白（沒有角色名）", "narrator")]
        self.voice_combos = {}
        for i, label, key in rows:
            ttk.Label(g, text=label).grid(row=i, column=0, sticky="w", pady=4)
            cb = self._voice_combo(g, v[key])
            cb.grid(row=i, column=1, sticky="w", padx=(10, 0))
            self.voice_combos[key] = cb
        self.var_opts = tk.BooleanVar(value=self.cfg.get("read_options", True))
        ttk.Checkbutton(g, text="念對話選項", variable=self.var_opts).grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 0))
        self.var_auto = tk.BooleanVar(value=self.cfg.get("auto_start", True))
        ttk.Checkbutton(g, text="開啟程式時自動開始", variable=self.var_auto).grid(row=4, column=0, columnspan=2, sticky="w", pady=(2, 0))
        ttk.Label(g, text="按 X 時").grid(row=7, column=0, sticky="w", pady=(4, 0))
        self.cb_close = ttk.Combobox(g, values=list(CLOSE_ACTIONS), state="readonly", width=12)
        self.cb_close.set(next((k for k, v in CLOSE_ACTIONS.items() if v == self.cfg.get("close_action", "ask")),
                               "每次詢問"))
        self.cb_close.grid(row=7, column=1, sticky="w", padx=(10, 0), pady=(4, 0))
        self.var_check_update = tk.BooleanVar(value=self.cfg.get("check_update", True))
        ttk.Checkbutton(g, text="開啟時檢查新版本", variable=self.var_check_update).grid(
            row=6, column=0, columnspan=2, sticky="w", pady=(2, 0))
        self.var_auto_dl = tk.BooleanVar(value=self.cfg.get("auto_download_missing", False))
        ttk.Checkbutton(g, text="遇到沒有語音包的角色時自動下載", variable=self.var_auto_dl).grid(
            row=9, column=0, columnspan=2, sticky="w", pady=(2, 0))
        self.var_mini_hide = tk.BooleanVar(value=self.cfg["mini"].get("auto_hide", True))
        ttk.Checkbutton(g, text="迷你視窗只在對話時出現", variable=self.var_mini_hide).grid(
            row=8, column=0, columnspan=2, sticky="w", pady=(2, 0))
        ttk.Label(g, text="介面大小").grid(row=5, column=0, sticky="w", pady=(8, 0))
        sc = ttk.Frame(g, style="Card.TFrame")  # 說明放在選單右邊，少佔一列（不然「儲存設定」會被擠出視窗）
        sc.grid(row=5, column=1, sticky="w", padx=(10, 0), pady=(8, 0))
        self.cb_scale = ttk.Combobox(sc, values=list(UI_SCALES), state="readonly", width=8)
        cur = float(self.cfg.get("ui_scale", 1.0) or 1.0)
        self.cb_scale.set(min(UI_SCALES, key=lambda k: abs(UI_SCALES[k] - cur)))
        self.cb_scale.pack(side="left")
        ttk.Label(sc, text="重開後生效", style="Muted.TLabel").pack(side="left", padx=(6, 0))

        p = ttk.Labelframe(f, text="播放", padding=12)
        p.grid(row=0, column=1, sticky="nsew")
        self.var_vol = tk.DoubleVar(value=self.cfg["volume"])
        self.var_speed = tk.DoubleVar(value=self.cfg["speed"])
        for i, (label, var, lo, hi) in enumerate([("音量", self.var_vol, 0, 1.5), ("語速", self.var_speed, 0.6, 1.6)]):
            ttk.Label(p, text=label).grid(row=i, column=0, sticky="w", pady=4)
            ttk.Scale(p, from_=lo, to=hi, variable=var, length=200,
                      command=lambda _=None: self._apply_live()).grid(row=i, column=1, padx=10)
            lab = ttk.Label(p, width=5, style="Muted.TLabel")
            lab.grid(row=i, column=2)
            var.trace_add("write", lambda *_, l=lab, vv=var: l.config(text=f"{vv.get():.2f}"))
            var.set(var.get())
        ttk.Label(p, text="點下一段時").grid(row=2, column=0, sticky="w", pady=4)
        tail = ttk.Frame(p, style="Card.TFrame")
        tail.grid(row=2, column=1, columnspan=2, sticky="w", padx=10)
        ttk.Label(tail, text="剩不到").pack(side="left")
        self.var_tail = tk.StringVar(value=f"{self.cfg.get('finish_tail', 3.0):g}")
        ttk.Spinbox(tail, from_=0, to=10, increment=0.5, width=5, textvariable=self.var_tail,
                    command=self._apply_live).pack(side="left", padx=4)
        ttk.Label(tail, text="秒就先念完這句").pack(side="left")
        ttk.Label(p, text="（0＝一律立刻打斷；剩比較多才點會當作跳過）", style="Muted.TLabel").grid(
            row=3, column=1, columnspan=2, sticky="w", padx=10)
        ttk.Label(p, text="自動過劇情").grid(row=4, column=0, sticky="w", pady=4)
        auto = ttk.Frame(p, style="Card.TFrame")
        auto.grid(row=4, column=1, columnspan=2, sticky="w", padx=10)
        ttk.Label(auto, text="念完後等").pack(side="left")
        self.var_auto_delay = tk.StringVar(value=f"{self.cfg['auto_play'].get('delay', 0.6):g}")
        ttk.Spinbox(auto, from_=0, to=5, increment=0.1, width=5, textvariable=self.var_auto_delay,
                    command=self._apply_live).pack(side="left", padx=4)
        ttk.Label(auto, text="秒，台詞按").pack(side="left")
        ap = self.cfg["auto_play"]
        self.cb_line_action = ttk.Combobox(auto, values=list(LINE_ACTIONS), state="readonly", width=8)
        self.cb_line_action.set(next((k for k, v in LINE_ACTIONS.items() if v == ap.get("line_action", "space")),
                                     "空白鍵"))
        self.cb_line_action.pack(side="left", padx=4)
        ttk.Label(auto, text="、選項按 F").pack(side="left")
        ttk.Label(p, text="送出方式").grid(row=5, column=0, sticky="w", pady=4)
        self.cb_method = ttk.Combobox(p, values=list(INPUT_METHODS), state="readonly", width=34)
        self.cb_method.set(next((k for k, v in INPUT_METHODS.items() if v == ap.get("method", "window")),
                                list(INPUT_METHODS)[0]))
        self.cb_method.grid(row=5, column=1, columnspan=2, sticky="w", padx=10)
        for cb in (self.cb_line_action, self.cb_method):
            cb.bind("<<ComboboxSelected>>", lambda e: self._apply_live())
        hk = self.cfg["hotkeys"]
        self.hk_entries = {}
        for i, (label, key) in enumerate([("停止這句", "stop"), ("暫停／繼續", "pause"), ("重念", "replay")], start=6):
            ttk.Label(p, text=f"快捷鍵：{label}").grid(row=i, column=0, sticky="w", pady=4)
            e = ttk.Entry(p, width=12)
            e.insert(0, hk[key])
            e.grid(row=i, column=1, sticky="w", padx=10)
            self.hk_entries[key] = e

        m = ttk.Labelframe(f, text="模型資料夾", padding=12)
        m.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.e_dir = ttk.Entry(m, width=60)
        self.e_dir.insert(0, self.cfg["models_dir"])
        self.e_dir.pack(side="left", fill="x", expand=True)
        ttk.Button(m, text="瀏覽…", command=self._browse_dir).pack(side="left", padx=6)
        ttk.Button(m, text="重新載入模型", command=lambda: self._reload_voices(True)).pack(side="left")
        # 儲存放在同一列：視窗高度 780 時另起一列會被切掉
        ttk.Button(m, text="儲存設定", style="Accent.TButton", command=self.save_settings).pack(
            side="left", padx=(16, 0))
        f.columnconfigure(0, weight=1)
        f.columnconfigure(1, weight=1)

    def _tab_alias(self, nb):
        f = self._tab(nb, "角色對應")
        ttk.Label(f, text="找不到模型的角色會用後備聲音。在這裡把角色名指定給某個模型，例如把你的旅行者名字對到「空」。",
                  style="Muted.TLabel", wraplength=px(880)).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        left = ttk.Labelframe(f, text="最近沒對應到的角色（雙擊帶入）", padding=8)
        left.grid(row=1, column=0, sticky="nsew")
        self.lb_unmatched = tk.Listbox(left, height=12, activestyle="none")
        _style_tk(self.lb_unmatched)
        self.lb_unmatched.pack(fill="both", expand=True)
        self.lb_unmatched.bind("<Double-1>", self._pick_unmatched)
        ttk.Button(left, text="下載選取的語音包", command=self._download_selected_unmatched).pack(fill="x", pady=(6, 0))

        mid = ttk.Frame(f, padding=(14, 0), style="Card.TFrame")
        mid.grid(row=1, column=1, sticky="n")
        ttk.Label(mid, text="遊戲裡的角色名").pack(anchor="w")
        self.e_alias = ttk.Entry(mid, width=18)
        self.e_alias.pack(anchor="w", pady=(2, 10))
        ttk.Label(mid, text="使用模型").pack(anchor="w")
        self.cb_alias = self._voice_combo(mid, "")
        self.cb_alias.pack(anchor="w", pady=(2, 10))
        ttk.Button(mid, text="新增／更新 →", style="Accent.TButton", command=self._add_alias).pack(anchor="w", fill="x")
        ttk.Button(mid, text="← 刪除選取", command=self._del_alias).pack(anchor="w", fill="x", pady=(6, 0))

        # 找不到模型的 NPC：自動判斷男女（資料表、稱謂、名字），猜錯可以在這裡改
        g = ttk.Labelframe(mid, text="NPC 男女聲", padding=8)
        g.pack(anchor="w", fill="x", pady=(16, 0))
        self.npc_voice_combos = {}
        for i, (label, key) in enumerate((("男聲", "male"), ("女聲", "female"))):
            ttk.Label(g, text=label).grid(row=i, column=0, sticky="w", pady=2)
            cb = self._voice_combo(g, self.cfg["voices"].get(key, ""))
            cb.config(width=10)
            cb.grid(row=i, column=1, sticky="w", padx=(6, 0), pady=2)
            cb.bind("<<ComboboxSelected>>", lambda e, k=key: self._set_npc_voice(k))
            cb.bind("<FocusOut>", lambda e, k=key: self._set_npc_voice(k))
            self.npc_voice_combos[key] = cb
        ttk.Label(g, text="左邊選取的角色：", style="Muted.TLabel").grid(row=2, column=0, columnspan=2, sticky="w",
                                                                     pady=(8, 2))
        row = ttk.Frame(g, style="Card.TFrame")
        row.grid(row=3, column=0, columnspan=2, sticky="w")
        ttk.Button(row, text="男聲", width=5, command=lambda: self._set_npc_gender("m")).pack(side="left")
        ttk.Button(row, text="女聲", width=5, command=lambda: self._set_npc_gender("f")).pack(side="left", padx=(4, 0))
        ttk.Button(row, text="自動", width=5, command=lambda: self._set_npc_gender(None)).pack(side="left",
                                                                                             padx=(4, 0))

        right = ttk.Labelframe(f, text="已設定的對應", padding=8)
        right.grid(row=1, column=2, sticky="nsew")
        self.lb_alias = tk.Listbox(right, height=12, activestyle="none")
        _style_tk(self.lb_alias)
        self.lb_alias.pack(fill="both", expand=True)
        f.columnconfigure(0, weight=1)
        f.columnconfigure(2, weight=1)
        f.rowconfigure(1, weight=1)
        self._refresh_alias()

    def _tab_download(self, nb):
        f = self._tab(nb, "模型下載")
        self.tab_download = f
        ttk.Label(f, text="來源：ModelScope aihobbyist/GPT-SoVITS_Model_Collection（中文，CC-BY-NC，禁止商用與二次散布）。"
                          "每個角色約 200–300MB；原神全部約 56GB、星穹鐵道約 36GB。已下載的會跳過，中斷後可以續傳。",
                  style="Muted.TLabel", wraplength=px(880)).pack(anchor="w")
        row = ttk.Frame(f, style="Card.TFrame")
        row.pack(fill="x", pady=12)
        ttk.Label(row, text="遊戲：").pack(side="left")
        self.cb_dl_game = ttk.Combobox(row, values=[V.GAME_LABELS[g] for g in V.GAMES], width=14, state="readonly")
        self.cb_dl_game.set(V.GAME_LABELS.get(self.cfg["game"], self.cfg["game"]))
        self.cb_dl_game.pack(side="left", padx=(0, 14))
        self.b_dl_all = ttk.Button(row, text="下載全部", style="Accent.TButton", command=self.download_all)
        self.b_dl_all.pack(side="left")
        ttk.Button(row, text="停止下載", command=self.dl_stop.set).pack(side="left", padx=6)
        ttk.Label(row, text="或只下載：").pack(side="left", padx=(20, 4))
        self.e_dl_one = ttk.Entry(row, width=14)
        self.e_dl_one.pack(side="left")
        ttk.Button(row, text="下載", command=self.download_one).pack(side="left", padx=4)
        self.pb = ttk.Progressbar(f, mode="determinate")
        self.pb.pack(fill="x")
        self.l_dl = ttk.Label(f, text="", style="Muted.TLabel")
        self.l_dl.pack(anchor="w", pady=(6, 0))

    def _tab_test(self, nb):
        f = self._tab(nb, "試聽")
        ttk.Label(f, text="輸入文字（繁簡都可以），選一個角色念念看：").pack(anchor="w")
        self.t_test = tk.Text(f, height=4, wrap="word", font=FONT_BIG, padx=8, pady=6, insertbackground=BLUE)
        _style_tk(self.t_test)
        self.t_test.insert("1.0", "旅行者，我們快走吧！前面好像有寶箱哦。")
        self.t_test.pack(fill="x", pady=8)
        row = ttk.Frame(f, style="Card.TFrame")
        row.pack(fill="x")
        self.cb_test = self._voice_combo(row, "派蒙" if self.engine.library.get("派蒙") else self.cfg["voices"]["fallback"])
        self.cb_test.pack(side="left")
        ttk.Button(row, text="念出來", style="Accent.TButton", command=self._test_speak).pack(side="left", padx=8)
        ttk.Label(f, text="需要先按「開始」讓 TTS 伺服器啟動。", style="Muted.TLabel").pack(anchor="w", pady=(10, 0))

    # ---------- 動作 ----------
    def log(self, msg: str) -> None:  # 任何執行緒都能呼叫
        line = f"{time.strftime('%H:%M:%S')}  {msg}"
        self.logq.put(line)
        # 同時寫進 logs/日期.log（出問題時才查得到；只留最近 7 天）
        try:
            with self._log_lock:
                os.makedirs(self._log_dir, exist_ok=True)
                with open(os.path.join(self._log_dir, time.strftime("%Y-%m-%d") + ".log"), "a",
                          encoding="utf-8") as f:
                    f.write(line + "\n")
        except OSError:
            pass

    def toggle_run(self):
        if self.engine.state.running:
            threading.Thread(target=self.engine.stop, daemon=True).start()
            self.b_run.config(text="▶  開始")
        else:
            self.engine.start()
            self.b_run.config(text="■  停止")

    def toggle_pause(self):
        self.engine.set_paused(not self.engine.state.paused)

    def _bind_hotkeys(self):
        hk = self.cfg["hotkeys"]
        ui = lambda fn: (lambda: self.root.after(0, fn))  # noqa: E731  回到 UI 執行緒
        self.hotkeys.start({hk["stop"]: ui(self.engine.interrupt), hk["pause"]: ui(self.toggle_pause),
                            hk["replay"]: ui(self.engine.replay)})

    def _toggle_auto_play(self):
        on = self.var_auto_play.get()
        self.cfg["auto_play"]["enabled"] = on
        save_config(self.cfg)
        if on:
            ap = self.cfg["auto_play"]
            line = "點擊對話框" if ap.get("line_action") == "click" else "按空白鍵"
            where = "（遊戲要在前景）" if ap.get("method") == "screen" else "（直接送給原神視窗）"
            self.log(f"自動過劇情：開啟。台詞念完{line}，選項念完按 {ap.get('option_key', 'F')} 選第一個{where}")
            self._offer_admin(running=self.engine.state.running)
        else:
            self.log("自動過劇情：關閉")

    def _offer_admin(self, running: bool) -> bool:
        """不是系統管理員時，問要不要以系統管理員身分重開（原神會擋掉一般權限程式的點擊）。
        回傳 True 表示已經重開、這個視窗要關掉。"""
        from .gameinput import is_admin, relaunch_as_admin, release_instance

        if is_admin():
            return False
        if not messagebox.askyesno(
                "hoyoTTS", "自動過劇情需要以系統管理員身分執行（原神會擋掉一般權限程式的點擊）。\n\n"
                           "要以系統管理員身分重新開啟 hoyoTTS 嗎？", parent=self.root):
            self.log("⚠ 不是以系統管理員身分執行，自動過劇情的點擊會被原神擋掉")
            return False
        # 先放掉快捷鍵和 TTS 伺服器，新開的才拿得到
        self.hotkeys.stop()
        if running:
            self.engine.shutdown()
        release_instance()
        if relaunch_as_admin():
            self.dl_stop.set()
            if not running:
                self.engine.shutdown()
            self.root.after(0, self.root.destroy)
            return True
        self.log("沒有取得系統管理員權限，繼續用一般權限執行")
        self._bind_hotkeys()
        if running:
            self.engine.start()
        return False

    def _apply_live(self):
        self.cfg["volume"] = round(self.var_vol.get(), 2)
        self.cfg["speed"] = round(self.var_speed.get(), 2)
        try:
            self.cfg["finish_tail"] = min(10.0, max(0.0, round(float(self.var_tail.get()), 1)))
        except ValueError:
            pass
        try:
            self.cfg["auto_play"]["delay"] = min(5.0, max(0.0, round(float(self.var_auto_delay.get()), 1)))
        except ValueError:
            pass
        self.cfg["auto_play"]["line_action"] = LINE_ACTIONS.get(self.cb_line_action.get(), "space")
        self.cfg["auto_play"]["method"] = INPUT_METHODS.get(self.cb_method.get(), "window")

    def save_settings(self):
        for key, cb in self.voice_combos.items():
            name = cb.get().strip()
            if name and not self.engine.library.get(name):
                if not messagebox.askyesno("hoyoTTS", f"「{name}」的模型還沒下載，仍要儲存嗎？"):
                    return
            self.cfg["voices"][key] = name
        traveler = TRAVELERS.get(self.cb_traveler.get(), "空")
        download_traveler = False
        if traveler != self.cfg.get("traveler", "空") and not self.engine.library.get(traveler):
            shown = self.cb_traveler.get().split("（")[0]
            download_traveler = messagebox.askyesno(
                "hoyoTTS", f"「{shown}」的語音包還沒下載（約 220MB），要現在下載嗎？\n\n沒下載之前選項會用後備聲音。",
                parent=self.root)
        self.cfg["traveler"] = traveler
        self.cfg["voices"]["options"] = traveler
        self.engine.library.traveler = traveler
        self.cfg["read_options"] = self.var_opts.get()
        self.cfg["auto_start"] = self.var_auto.get()
        self.cfg["close_action"] = CLOSE_ACTIONS.get(self.cb_close.get(), "ask")
        self.cfg["auto_download_missing"] = self.var_auto_dl.get()
        self.cfg["check_update"] = self.var_check_update.get()
        self.cfg["mini"]["auto_hide"] = self.var_mini_hide.get()
        new_scale = UI_SCALES.get(self.cb_scale.get(), 1.0)
        scale_changed = abs(new_scale - float(self.cfg.get("ui_scale", 1.0) or 1.0)) > 1e-6
        self.cfg["ui_scale"] = new_scale
        self._apply_live()
        old_hk = dict(self.cfg["hotkeys"])
        for key, e in self.hk_entries.items():
            self.cfg["hotkeys"][key] = e.get().strip()
        new_dir = self.e_dir.get().strip()
        dir_changed = new_dir != self.cfg["models_dir"]
        self.cfg["models_dir"] = new_dir
        save_config(self.cfg)
        if dir_changed:
            self._reload_voices()
        if old_hk != self.cfg["hotkeys"]:
            self._bind_hotkeys()
            self.log("快捷鍵已更新（按鈕上的文字要重開程式才會更新）")
        self.log("設定已儲存")
        if download_traveler:
            self._queue_download(traveler)
        if scale_changed:
            self.log(f"介面大小改成 {self.cb_scale.get()}，重新開啟 hoyoTTS 後生效")
            messagebox.showinfo("hoyoTTS", f"介面大小改成 {self.cb_scale.get()}，重新開啟 hoyoTTS 後生效。")

    def _browse_dir(self):
        d = filedialog.askdirectory(initialdir=self.e_dir.get() or ROOT)
        if d:
            self.e_dir.delete(0, "end")
            self.e_dir.insert(0, os.path.normpath(d))

    def _reload_voices(self, from_entry: bool = False, quiet: bool = False):
        if from_entry:  # 「重新載入模型」按鈕：套用輸入框裡的資料夾
            self.cfg["models_dir"] = self.e_dir.get().strip()
        self.engine.reload_voices(quiet=quiet)
        names = self.engine.library.names()
        for cb in [*self.voice_combos.values(), self.cb_alias, self.cb_test]:
            cb.config(values=names)

    def _refresh_alias(self):
        self.lb_alias.delete(0, "end")
        for k, v in sorted(self.cfg["aliases"].items()):
            self.lb_alias.insert("end", f"{k} → {v}")

    def _pick_unmatched(self, _):
        sel = self.lb_unmatched.curselection()
        if sel:
            name = self.lb_unmatched.get(sel[0]).split("（")[0]
            self.e_alias.delete(0, "end")
            self.e_alias.insert(0, name)

    def _set_npc_voice(self, key: str):
        cb = self.npc_voice_combos[key]
        name = cb.get().strip()
        if name == self.cfg["voices"].get(key):
            return
        if not name or not self.engine.library.get(name):  # 沒有這個模型：改回原本的，不要看起來像設好了
            cb.set(self.cfg["voices"].get(key, ""))
            return
        self.cfg["voices"][key] = name
        save_config(self.cfg)
        self.log(f"NPC {'男' if key == 'male' else '女'}聲：{name}")

    def _set_npc_gender(self, g):
        """左邊清單選取的 NPC 手動指定男聲／女聲；None＝改回自動判斷。"""
        sel = self.lb_unmatched.curselection()
        if not sel:
            messagebox.showinfo("hoyoTTS", "先在左邊的清單選一個角色", parent=self.root)
            return
        name = self.lb_unmatched.get(sel[0]).split("（")[0]
        key = V.normalize(t2s(name))
        table = self.cfg.setdefault("npc_gender", {})
        if g is None:
            table.pop(key, None)
        else:
            table[key] = g
        save_config(self.cfg)
        self._refresh_unmatched()
        auto, src = self.engine.npc_gender(name)
        shown = {"m": "男聲", "f": "女聲"}.get(auto, "後備聲音")
        self.log(f"{name}：{'改回自動判斷，' if g is None else ''}用{shown}" + (f"（{src}）" if src else ""))

    def _add_alias(self):
        name, model = self.e_alias.get().strip(), self.cb_alias.get().strip()
        if not name or not model:
            return
        if not self.engine.library.get(model):
            messagebox.showwarning("hoyoTTS", f"沒有「{model}」這個模型")
            return
        self.cfg["aliases"][t2s(name)] = model  # 比對時角色名會先轉簡體
        self.engine.library.aliases = {V.normalize(k): v for k, v in self.cfg["aliases"].items()}
        self.engine.unmatched.pop(name, None)
        save_config(self.cfg)
        self._refresh_alias()
        self.log(f"角色對應：{name} → {model}")

    def _del_alias(self):
        sel = self.lb_alias.curselection()
        if not sel:
            return
        key = self.lb_alias.get(sel[0]).split(" → ")[0]
        self.cfg["aliases"].pop(key, None)
        self.engine.library.aliases = {V.normalize(k): v for k, v in self.cfg["aliases"].items()}
        save_config(self.cfg)
        self._refresh_alias()

    def _test_speak(self):
        text = self.t_test.get("1.0", "end").strip()
        if text:
            self.engine.speak_test(text, self.cb_test.get().strip())

    def _dl_game(self) -> str:
        label = self.cb_dl_game.get()
        return next((g for g, l in V.GAME_LABELS.items() if l == label), self.cfg["game"])

    def download_all(self, names: list[str] | None = None):
        if self.dl_thread and self.dl_thread.is_alive():
            self.log("已經在下載中")
            return
        self.dl_stop.clear()
        models_dir = self.cfg["models_dir"]
        game, lang = self._dl_game(), self.cfg["lang"]

        def run():
            try:
                remote = V.list_remote(game, lang)
            except Exception as e:
                self.log(f"取得模型清單失敗：{e}")
                return
            if game == self.cfg["game"]:
                self.remote_count = len(remote)
            if names:
                remote = [m for m in remote if m.name in names]
                if not remote:
                    self.log(f"找不到模型：{'、'.join(names)}")
                    return
            dest = V.lang_dir(models_dir, game, lang)
            todo = [m for m in remote if not V.find_local(dest, m.name)]
            self.log(f"{V.GAME_LABELS.get(game, game)}：要下載 {len(todo)} 個角色（{sum(m.size for m in todo) / 1e9:.1f} GB）")
            self.dl_total = len(todo)
            self.dl_done = 0

            def logdone(s):
                if s.startswith("完成"):
                    self.dl_done += 1
                    self.dl_progress.pop(s[3:], None)
                self.log("下載" + s)

            failed = V.download_many(todo, models_dir, workers=3, log=logdone, stop=self.dl_stop, game=game, lang=lang,
                                     progress=lambda n, a, b: self.dl_progress.__setitem__(n, (a, b)))
            self.dl_progress.clear()
            self.log("下載停止" if self.dl_stop.is_set() else ("下載失敗：" + "、".join(failed) if failed else "下載完成"))
            self.root.after(0, self._after_download)

        self.dl_total, self.dl_done = 0, 0
        self.dl_thread = threading.Thread(target=run, daemon=True)
        self.dl_thread.start()

    def download_one(self):
        name = t2s(self.e_dl_one.get().strip())
        if name:
            self.download_all([name])

    def show_preview(self):
        frame = self.engine.capture.latest() if self.engine.state.running else None
        if frame is None:
            from .capture import GameCapture

            cap = GameCapture()
            cap.start()
            for _ in range(20):
                frame = cap.latest()
                if frame is not None:
                    break
                time.sleep(0.15)
            cap.stop()
        if frame is None:
            messagebox.showinfo("hoyoTTS", f"拍不到遊戲畫面（{self.engine.capture.status}）。遊戲最小化時拍不到。")
            return
        from PIL import ImageTk

        from .dialogue import DialogueReader

        reader = self.engine.reader or DialogueReader(self.cfg["regions"], engine=self.cfg.get("ocr_engine", "rapid"))
        self.engine.reader = reader
        st = reader.read(frame)
        img = reader.debug_image(frame)
        img.thumbnail((960, 540))
        if self._preview_win and self._preview_win.winfo_exists():
            self._preview_win.destroy()
        w = tk.Toplevel(self.root, bg=CARD)
        w.title("擷取預覽")
        self._preview_win = w
        photo = ImageTk.PhotoImage(img)
        lab = ttk.Label(w, image=photo)
        lab.image = photo
        lab.pack()
        info = (f"在對話中：{'是' if st.in_dialogue else '否'}（綠線＝偵測到對話分隔線）\n"
                f"角色：{st.name or '—'}\n台詞：{st.text or '—'}\n選項：{' ／ '.join(st.options) or '—'}")
        ttk.Label(w, text=info, padding=10, wraplength=px(940), justify="left").pack(anchor="w")

    # ---------- 沒有語音包的角色 ----------
    def _on_downloadable(self, name: str, m):
        size = f"約 {m.size / 1e6:.0f}MB"
        if self.cfg.get("auto_download_missing", False):
            self.log(f"「{name}」有語音包可以下載（{size}），自動下載中…")
            self._queue_download(m.name)
        else:
            self.log(f"「{name}」有語音包可以下載（{size}）：到「角色對應」選取後按「下載選取的語音包」，"
                     f"或在「設定」開啟自動下載")

    def _queue_download(self, model_name: str):
        """一次只跑一個下載；正在下載就排隊，下載完再接著下載。"""
        if model_name not in self._dl_pending:
            self._dl_pending.append(model_name)
        self._next_download()

    def _next_download(self):
        if not self._dl_pending:
            return
        if self.dl_thread and self.dl_thread.is_alive():
            self.root.after(2000, self._next_download)
            return
        names, self._dl_pending = self._dl_pending, []
        self.download_all(names)

    def _after_download(self):
        """重新載入模型；第一次下載的話順便暖機、開選項伺服器（開啟時沒有模型就沒做）。"""
        self._reload_voices()
        self.engine.models_added()

    def _download_selected_unmatched(self):
        sel = self.lb_unmatched.curselection()
        if not sel:
            messagebox.showinfo("hoyoTTS", "先在左邊的清單選一個角色", parent=self.root)
            return
        name = self.lb_unmatched.get(sel[0]).split("（")[0]
        m = self.engine.downloadable.get(name)
        if m is None:
            messagebox.showinfo("hoyoTTS", f"下載清單上沒有「{name}」的語音包。\n可以在中間把它對應到現有的模型。",
                                parent=self.root)
            return
        self.log(f"下載「{name}」的語音包…")
        self._queue_download(m.name)

    # ---------- 新版本 ----------
    def _check_update(self, manual: bool = False):
        """在背景查 GitHub 有沒有新版本。manual：使用者按了「檢查更新」，沒有新版本也要告訴他。"""
        from . import update

        if manual:
            self.l_check.config(text="檢查中…")

        def run():
            rel = update.latest_release()
            self.root.after(0, lambda: done(rel))

        def done(rel):
            self.l_check.config(text="檢查更新")
            if rel and update.is_newer(rel.tag):
                self._show_update(rel)
                if manual:
                    self._update_dialog(rel)
            elif manual and rel:
                # 已經是最新版：直接顯示在連結的位置，幾秒後換回「檢查更新」
                self.l_check.config(text="✓ 已是最新版")
                self.root.after(5000, lambda: self.l_check.config(text="檢查更新"))
            elif manual:
                messagebox.showinfo("hoyoTTS", "查不到新版本資訊（可能沒有網路，或 GitHub 暫時連不上）。",
                                    parent=self.root)

        threading.Thread(target=run, name="update-check", daemon=True).start()

    def _show_update(self, rel):
        if getattr(self, "_update_shown", None) != rel.tag:
            self._update_shown = rel.tag
            self.log(f"有新版本 {rel.tag}（目前 v{__version__}），點上方的「有新版本」更新")
        self.l_update.config(text=f"有新版本 {rel.tag}，點這裡更新")
        self.l_update.bind("<Button-1>", lambda e: self._update_dialog(rel))
        self.l_update.pack(side="left", padx=(12, 0), pady=(4, 0))

    def _update_dialog(self, rel):
        """新版本說明 → 按「立即更新」在程式裡下載、換檔、重新開啟（不用自己到 GitHub 下載）。"""
        from . import update

        if getattr(self, "_update_win", None) and self._update_win.winfo_exists():
            self._update_win.lift()
            return
        kind, asset = update.plan(rel)
        d = self._update_win = tk.Toplevel(self.root)
        d.title("hoyoTTS 更新")
        d.configure(bg=CARD)
        d.resizable(False, False)
        d.transient(self.root)
        body = ttk.Frame(d, style="Card.TFrame", padding=(px(20), px(16)))
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=f"有新版本 {rel.tag}（目前 v{__version__}）", font=FONT_BOLD).pack(anchor="w")
        if kind == "patch":
            how = f"會下載更新檔（{asset.size / 1e6:.1f} MB），換好後自動重新開啟 hoyoTTS。設定和角色模型都會留著。"
        elif kind == "installer":
            how = ("這個版本的執行環境（Python 套件、GPT-SoVITS）有更新，要重新安裝：會下載新的安裝程式，"
                   "裝到目前的資料夾（約 5GB 下載）。設定和角色模型都會留著。")
        elif kind == "dev":
            how = "你是從原始碼（git）執行的，請用 git pull 更新。"
        else:
            how = "這個版本沒有可以自動更新的檔案，請到下載頁下載。"
        ttk.Label(body, text=how, style="Muted.TLabel", wraplength=px(460)).pack(anchor="w", pady=(4, 8))
        notes = rel.notes.strip()
        if notes:
            t = ScrolledText(body, height=10, width=60, font=FONT, wrap="word", padx=8, pady=6)
            _style_tk(t)
            t.insert("1.0", notes)
            t.config(state="disabled")
            t.pack(fill="both", expand=True)
        bar = ttk.Progressbar(body, length=px(460), maximum=1000)
        status = ttk.Label(body, text="", style="Muted.TLabel")
        row = ttk.Frame(body, style="Card.TFrame")
        row.pack(fill="x", pady=(12, 0))
        cancel = threading.Event()

        def close():
            cancel.set()
            d.destroy()

        ttk.Button(row, text="之後再說", command=close).pack(side="right")
        if kind in ("patch", "installer"):
            go = ttk.Button(row, text="立即更新", style="Accent.TButton",
                            command=lambda: start())
        else:
            import webbrowser

            go = ttk.Button(row, text="開啟下載頁", style="Accent.TButton",
                            command=lambda: (webbrowser.open(rel.page), close()))
        go.pack(side="right", padx=(0, 6))
        d.protocol("WM_DELETE_WINDOW", close)

        def start():
            go.config(state="disabled")
            bar.pack(fill="x", pady=(10, 0), before=row)
            status.pack(anchor="w", pady=(4, 0), before=row)
            status.config(text="下載中…")
            if kind == "patch":
                dest = os.path.join(update.ROOT, "_update", asset.name)
            else:
                import tempfile

                dest = os.path.join(tempfile.gettempdir(), asset.name)

            def progress(have, total):
                if total:
                    self.root.after(0, lambda: (bar.config(value=have * 1000 // total),
                                                status.config(text=f"下載中… {have / 1e6:.1f} / {total / 1e6:.1f} MB")))

            def run():
                try:
                    path = update.download(asset, dest, progress, cancel.is_set)
                except InterruptedError:
                    return
                except Exception as e:
                    self.log(f"更新失敗：{e}")
                    self.root.after(0, lambda: (status.config(text=f"更新失敗：{e}"), go.config(state="normal")))
                    return
                self.root.after(0, lambda: self._finish_update(kind, path, d))

            threading.Thread(target=run, name="update-download", daemon=True).start()

        d.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - d.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - d.winfo_height()) // 3
        d.geometry(f"+{max(0, x)}+{max(0, y)}")

    def _finish_update(self, kind: str, path: str, dialog=None):
        """下載好了：關掉 TTS 伺服器，換檔（或開安裝程式），重新開啟。"""
        from . import update
        from .gameinput import release_instance

        self.log("更新：關閉中…")
        if dialog is not None and dialog.winfo_exists():
            dialog.destroy()
        if self.tray:
            self.tray.stop()
        self.dl_stop.set()
        self.hotkeys.stop()
        self.close_mini()
        self.root.withdraw()
        try:
            self.engine.shutdown()
            if kind == "patch":
                n = update.apply_patch(path)
                self.log(f"更新：已換好 {n} 個檔案")
                update.mark_updated(__version__)
                release_instance()
                update.restart()
            else:
                update.mark_updated(__version__)
                release_instance()
                update.run_installer(path)
        except Exception as e:
            self.log(f"更新失敗：{e}")
            messagebox.showerror("hoyoTTS", f"更新失敗：{e}\n\n已經還原成原本的版本，請重新開啟 hoyoTTS 再試一次。")
            release_instance()
            try:
                update.restart()
            except Exception:
                pass
        finally:
            self.root.destroy()

    # ---------- 開啟時的檢查 ----------
    def _startup_checks(self):
        """顯示卡、驅動、底模有問題就提示；一個角色模型都沒有就問要不要下載基本的幾個。
        nvidia-smi 要一點時間，在背景跑。"""
        from . import setup_check

        def run():
            try:
                problems = setup_check.check(self.cfg["server"].get("parallel_options", True))
            except Exception as e:
                problems = [("warn", f"環境檢查失敗：{e}")]
            self.root.after(0, lambda: self._show_checks(problems))

        threading.Thread(target=run, name="setup-check", daemon=True).start()

    def _show_checks(self, problems):
        from . import setup_check

        for level, msg in problems:
            self.log(("❌ " if level == "error" else "⚠ ") + msg)
        errors = [m for lv, m in problems if lv == "error"]
        if errors:
            messagebox.showerror("hoyoTTS", "\n\n".join(errors), parent=self.root)
        if not self.engine.library.names() and not (self.dl_thread and self.dl_thread.is_alive()):
            names = "、".join(setup_check.STARTER_VOICES)
            if messagebox.askyesno(
                    "hoyoTTS",
                    f"還沒有任何角色模型。\n\n要先下載基本的「{names}」嗎？（約 880MB）\n"
                    f"空、荧＝旅行者哥哥、妹妹（選妹妹的話到「設定」把旅行者改成熒），"
                    f"旁白＝沒有名字的旁白。\n\n"
                    f"其他角色可以之後在「模型下載」分頁下載。\n模型資料夾：{self.cfg['models_dir']}",
                    parent=self.root):
                self.download_all(setup_check.STARTER_VOICES)
                self.nb.select(self.tab_download)

    # ---------- 系統匣 ----------
    TRAY_SHOW, TRAY_MINI, TRAY_PAUSE, TRAY_EXIT = 1, 2, 3, 9

    def _start_tray(self, ico: str):
        """右下角常駐圖示：視窗被遊戲蓋住、或用迷你視窗時，隨時可以叫出主視窗。"""
        if not os.path.exists(ico):
            return None
        try:
            from .tray import TrayIcon

            try:
                size = round(16 * _taskbar_dpi(("Shell_TrayWnd",)) / 96)
            except Exception:
                size = 16
            ui = lambda fn: self.root.after(0, fn)  # noqa: E731  回到 UI 執行緒
            tray = TrayIcon(
                "hoyoTTS", ico, on_click=lambda: ui(self.show_main),
                menu=[(self.TRAY_SHOW, "顯示主視窗"), (self.TRAY_MINI, "迷你視窗"),
                      (self.TRAY_PAUSE, lambda: "繼續朗讀" if self.engine.state.paused else "暫停朗讀"),
                      None, (self.TRAY_EXIT, "結束 hoyoTTS")],
                on_menu=lambda i: ui(lambda: self._tray_command(i)), default_id=self.TRAY_SHOW, icon_size=size)
            return tray if tray.start() else None
        except Exception as e:
            self.log(f"系統匣圖示建立失敗：{e}")
            return None

    def _tray_command(self, cmd: int):
        if cmd == self.TRAY_SHOW:
            self.show_main()
        elif cmd == self.TRAY_MINI:
            if self.mini:
                self.mini.raise_()
            else:
                self.open_mini()
        elif cmd == self.TRAY_PAUSE:
            self.toggle_pause()
        elif cmd == self.TRAY_EXIT:
            self.on_close()

    def _on_x(self):
        """按視窗的 X：依設定詢問、縮到系統匣或結束。"""
        action = self.cfg.get("close_action", "ask")
        if not self.tray:  # 系統匣圖示沒建起來：縮下去就叫不回來了，只能結束
            action = "exit"
        elif action not in ("tray", "exit"):
            action = self._ask_close()
        if action == "tray":
            self.root.withdraw()
            if not self._tray_hint:
                self._tray_hint = True
                self.log("已縮到右下角系統匣；要結束請在系統匣圖示按右鍵 →「結束 hoyoTTS」")
        elif action == "exit":
            self.on_close()

    def _ask_close(self) -> str | None:
        """問要縮到系統匣還是結束；可以記住選擇。回傳 "tray"、"exit" 或 None（取消）。"""
        d = tk.Toplevel(self.root)
        d.title("hoyoTTS")
        d.configure(bg=CARD)
        d.resizable(False, False)
        d.transient(self.root)
        result = {"v": None}
        body = ttk.Frame(d, style="Card.TFrame", padding=(px(20), px(16)))
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="要縮到右下角的系統匣，還是結束 hoyoTTS？", font=FONT_BOLD).pack(anchor="w")
        ttk.Label(body, text="縮到系統匣時會繼續念台詞，點右下角的圖示可以叫回視窗。",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 10))
        remember = tk.BooleanVar(value=False)
        ttk.Checkbutton(body, text="記住我的選擇（之後可以在「設定」改）", variable=remember).pack(anchor="w")
        row = ttk.Frame(body, style="Card.TFrame")
        row.pack(fill="x", pady=(14, 0))

        def pick(v):
            result["v"] = v
            if v and remember.get():
                self.cfg["close_action"] = v
                save_config(self.cfg)
                if hasattr(self, "cb_close"):
                    self.cb_close.set(next(k for k, x in CLOSE_ACTIONS.items() if x == v))
            d.destroy()

        ttk.Button(row, text="取消", command=lambda: pick(None)).pack(side="right")
        ttk.Button(row, text="結束程式", command=lambda: pick("exit")).pack(side="right", padx=(0, 6))
        b = ttk.Button(row, text="縮到系統匣", style="Accent.TButton", command=lambda: pick("tray"))
        b.pack(side="right", padx=(0, 6))
        d.protocol("WM_DELETE_WINDOW", lambda: pick(None))
        d.bind("<Escape>", lambda e: pick(None))
        d.bind("<Return>", lambda e: pick("tray"))
        d.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - d.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - d.winfo_height()) // 3
        d.geometry(f"+{max(0, x)}+{max(0, y)}")
        b.focus_set()
        d.grab_set()
        self.root.wait_window(d)
        return result["v"]

    def show_main(self):
        self.close_mini(show_main=True)
        self.root.deiconify()
        self.root.lift()
        self.root.attributes("-topmost", True)  # 被全螢幕遊戲蓋住時也要跳到最上面，跳上來後取消
        self.root.after(200, lambda: self.root.attributes("-topmost", False))
        self.root.focus_force()

    def open_mini(self):
        """主視窗整個藏起來（工作列、Alt+Tab 都看不到），改用一個小小的、永遠在最上層的視窗。
        要回主視窗按迷你視窗的 ⤢。"""
        if self.mini:
            return
        self.mini = MiniWindow(self, _top_right())
        self._set_mini_open(True)
        self.root.withdraw()

    def close_mini(self, show_main: bool = False):
        if self.mini:
            self.mini.destroy()
            self.mini = None
            self._set_mini_open(False)
        if show_main:
            self.root.deiconify()
            self.root.lift()

    def _set_mini_open(self, on: bool):
        if self.cfg["mini"].get("open") != on:
            self.cfg["mini"]["open"] = on
            save_config(self.cfg)

    def on_close(self):
        if self.tray:
            self.tray.stop()
        self.dl_stop.set()
        self.hotkeys.stop()
        self.root.withdraw()
        try:
            self.engine.shutdown()
        finally:
            self.root.destroy()

    # ---------- 定時更新 ----------
    def _set_light(self, light, color, text):
        c, dot, val = light
        c.itemconfig(dot, fill=color)
        val.config(text=text)

    def _append_log(self, lines: list[str]) -> None:
        self.t_log.config(state="normal")
        for line in lines:
            ts, _, msg = line.partition("  ")
            if msg.startswith("  ▶"):  # 合成時間：接在台詞下面，不用時間
                self.t_log.insert("end", msg.strip() + "\n", "synth")
                continue
            m = _LOG_LINE.match(msg)
            if m:  # 台詞：「角色：台詞  [聲音]」
                self.t_log.insert("end", ts + "  ", ("time", "line"))
                self.t_log.insert("end", m["who"] + "：", ("name", "line"))
                self.t_log.insert("end", m["text"], "line")
                self.t_log.insert("end", f"  {m['voice']}\n", ("voice", "line"))
                continue
            if msg.startswith("選項："):
                tag = "opt"
            elif msg.startswith("自動過劇情："):
                tag = "auto"
            elif any(k in msg for k in _WARN_WORDS):
                tag = "warn"
            else:
                tag = ""
            self.t_log.insert("end", ts + "  ", ("time", "line") if tag == "opt" else "time")
            self.t_log.insert("end", msg + "\n", tag)
        n = int(self.t_log.index("end-1c").split(".")[0])
        if n > 2000:
            self.t_log.delete("1.0", f"{n - 2000}.0")
        self.t_log.see("end")
        self.t_log.config(state="disabled")

    def _tick(self):
        lines = []
        try:
            while True:
                lines.append(self.logq.get_nowait())
        except queue.Empty:
            pass
        if lines:
            self._append_log(lines)

        s = self.engine.state
        phase = s.phase
        if phase != self._phase:
            self._phase = phase
            bg, fg, hint = PHASES[phase]
            self.l_phase.config(text=f"● {phase}", bg=bg, fg=fg)
            self.l_phase_hint.config(text=hint)

        cap = s.capture if s.running else "未啟動"
        self._set_light(self.l_cap, OK if "擷取中" in cap else (WARN if s.running else OFF), cap)
        srv = s.server
        self._set_light(self.l_srv, OK if srv == "就緒" else (BAD if "失敗" in srv else (WARN if s.running else OFF)), srv)
        n = len(self.engine.library.names())
        total = self.remote_count or 263
        dl = f"（下載中 {self.dl_done}/{self.dl_total}）" if self.dl_thread and self.dl_thread.is_alive() else ""
        self._set_light(self.l_mod, OK if n else BAD, f"{n}/{total} {dl}")
        self.b_pause.config(text=("▶ 繼續朗讀" if s.paused else "⏸ 暫停朗讀") + f"  {self.cfg['hotkeys']['pause']}")

        if s.running and s.in_dialogue:
            self.v_name.config(text=s.name or "（旁白）")
            v, note = self.engine.resolve_voice(s.name) if s.text else (None, "")
            self.v_voice.config(text=f"→ {v.name}{'（' + note + '）' if note else ''}" if v else "")
            self.v_text.config(text=s.text)
            self.v_opts.config(text=("選項：" + " ／ ".join(s.options)) if s.options else "")
        elif s.running:
            self.v_name.config(text="待機中")
            self.v_voice.config(text="進入劇情對話後會自動開始念")
            self.v_text.config(text="")
            self.v_opts.config(text="")
        else:
            self.v_name.config(text="—")
            self.v_voice.config(text="按「開始」監聽遊戲畫面")
        self.v_speaking.config(text=("🔊 正在念　" + s.speaking[:80]) if s.speaking else "")
        if self.mini:
            self.mini.update(s)
        key = (s.synth_count, round(s.last_synth, 1))
        if key != self._stats_key:
            self._stats_key = key
            n = s.synth_count
            self.l_stats.config(text=(
                f"已念 {n} 句　平均合成 {s.synth_total / n:.1f} 秒　平均開口 {s.first_total / n:.1f} 秒　"
                f"上一句 {s.last_synth:.1f} 秒（{s.last_first:.1f} 秒開口）") if n else "還沒有念過的句子")

        if self.dl_progress:
            got = sum(a for a, _ in self.dl_progress.values())
            tot = sum(b for _, b in self.dl_progress.values())
            self.pb.config(maximum=max(tot, 1), value=got)
            self.l_dl.config(text=f"已完成 {self.dl_done}/{self.dl_total}，進行中：" + "、".join(self.dl_progress))
        elif not (self.dl_thread and self.dl_thread.is_alive()):
            self.l_dl.config(text=f"本機已有 {n} 個角色模型")
        # 每 10 秒看一下模型資料夾，有新下載完的就重新載入（例如另外用指令列下載）
        self._scan_tick = getattr(self, "_scan_tick", 0) + 1
        if self._scan_tick % 50 == 0:
            try:
                d = self.engine.library.dir
                on_disk = sum(1 for x in os.listdir(d) if not x.startswith(".")) if os.path.isdir(d) else 0
            except OSError:
                on_disk = -1
            # 跟上次掃描比（不是跟可用模型數比：少數上游模型缺檔，資料夾數會一直比可用數多）
            if on_disk != getattr(self, "_last_on_disk", on_disk):
                self._reload_voices(quiet=True)
            self._last_on_disk = on_disk
        self._refresh_unmatched()
        self.root.after(200, self._tick)

    def _refresh_unmatched(self):
        """「角色對應」左邊的清單：沒對應到的角色、判斷出的男女、能不能下載。選取的項目保留。"""
        dl = self.engine.downloadable

        def npc_label(k):
            g, src = self.engine.npc_gender(k)
            return f"，{'男聲' if g == 'm' else '女聲'}·{src}" if g else "，性別不明"

        unmatched = [f"{k}（{c} 次{npc_label(k)}{'，可下載' if k in dl else ''}）"
                     for k, c in sorted(self.engine.unmatched.items(), key=lambda x: -x[1])]
        if list(self.lb_unmatched.get(0, "end")) != unmatched:
            sel = self.lb_unmatched.curselection()
            self.lb_unmatched.delete(0, "end")
            for u in unmatched:
                self.lb_unmatched.insert("end", u)
            if sel and sel[0] < len(unmatched):
                self.lb_unmatched.selection_set(sel[0])


# 紀錄裡的台詞：「角色：台詞  [聲音]」或「角色（接續）：…」
_LOG_LINE = __import__("re").compile(r"^(?P<who>[^：\s][^：]{0,20})：(?P<text>.*)  (?P<voice>\[[^\[\]]+\])$")
_WARN_WORDS = ("⚠", "失敗", "錯誤", "沒有可用", "斷線", "逾時", "沒有作用")


class MiniWindow:
    """迷你浮動視窗：狀態、角色名、正在念的台詞，加上暫停／停止／重念。

    沒有標題列、永遠在最上層、半透明（滑鼠滾輪調整），按住任何地方都能拖。
    點它不會搶走焦點（WS_EX_NOACTIVATE），全螢幕的原神不會因為點了按鈕被縮小。
    """

    WIDTH = 400

    def __init__(self, app: "App", anchor: tuple[int, int]):
        self.app = app
        self._phase = None
        self._shown = True
        self._want_at = time.time() + 1  # 剛開啟先顯示約 3 秒（再加隱藏前的 2 秒），讓人知道它在哪
        self._raised_at = 0.0
        w = self.win = tk.Toplevel(app.root)
        w.withdraw()
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.attributes("-alpha", self._alpha())
        w.configure(bg=BORDER)

        tk.Frame(w, bg=PINK, width=px(4)).pack(side="left", fill="y", pady=1, padx=(1, 0))
        body = tk.Frame(w, bg=CARD, padx=px(10), pady=px(8))
        body.pack(side="left", fill="both", expand=True, padx=(0, 1), pady=1)
        top = tk.Frame(body, bg=CARD)
        top.pack(fill="x")
        self.l_phase = tk.Label(top, text="", font=(UI_FONT, 9, "bold"), padx=8, pady=1, bd=0)
        self.l_phase.pack(side="left")
        self.l_name = tk.Label(top, text="", font=FONT_BOLD, bg=CARD, fg=BLUE_DARK)
        self.l_name.pack(side="left", padx=(8, 0))
        hk = app.cfg["hotkeys"]
        self._button(top, "⤢", lambda: app.close_mini(show_main=True), "回到主視窗")
        self._button(top, "↻", app.engine.replay, f"重念（{hk['replay']}）")
        self._button(top, "⏹", app.engine.interrupt, f"停止這句（{hk['stop']}）")
        self.b_pause = self._button(top, "⏸", app.toggle_pause, f"暫停／繼續朗讀（{hk['pause']}）")
        self.l_text = tk.Label(body, text="", font=FONT, bg=CARD, fg=FG, justify="left", anchor="w",
                               wraplength=px(self.WIDTH - 40))
        self.l_text.pack(fill="x", pady=(6, 0))
        tk.Frame(body, bg=CARD, width=px(self.WIDTH - 26), height=0).pack()  # 撐住固定寬度
        self.l_tip = tk.Label(body, text="", font=(UI_FONT, 9), bg=CARD, fg=MUTED, anchor="w")

        for wid in (w, body, top, self.l_phase, self.l_name, self.l_text):
            wid.bind("<ButtonPress-1>", self._drag_start)
            wid.bind("<B1-Motion>", self._drag)
        w.bind("<MouseWheel>", self._wheel)  # 綁在視窗上，滑鼠在任何子元件上都有效
        self._tip_job = None

        w.update_idletasks()
        _no_activate(w)
        w.geometry(f"+{anchor[0] - px(self.WIDTH) - 8}+{anchor[1] + 8}")
        self.update(app.engine.state)
        w.deiconify()
        # 由 Tk 顯示過之後才開始自動顯示／隱藏：在這之前用 SetWindowPos 顯示，Tk 排好的位置會被跳過，
        # 視窗跑到 (0, 0)
        w.update_idletasks()
        self._hwnd = int(w.wm_frame(), 16)
        self._raised_at = time.time()

    def _button(self, parent, text, command, tip):
        b = tk.Label(parent, text=text, font=(UI_FONT, 11), width=2, bg=BLUE_SOFT, fg=BLUE_DARK, cursor="hand2")
        b.pack(side="right", padx=(4, 0))

        def enter(_):
            b.config(bg=BLUE_SOFT_HOVER)
            self.l_tip.config(text=tip)
            self.l_tip.pack(fill="x", pady=(4, 0))

        def leave(_):
            b.config(bg=BLUE_SOFT)
            self.l_tip.pack_forget()

        b.bind("<Enter>", enter)
        b.bind("<Leave>", leave)
        b.bind("<ButtonRelease-1>", lambda e: command())
        return b

    def _alpha(self) -> float:
        try:
            return min(1.0, max(0.3, float(self.app.cfg["mini"].get("alpha", 0.8))))
        except (TypeError, ValueError):
            return 0.8

    def _wheel(self, e):
        a = round(min(1.0, max(0.3, self._alpha() + (0.05 if e.delta > 0 else -0.05))), 2)
        self.app.cfg["mini"]["alpha"] = a
        self.win.attributes("-alpha", a)
        self.l_tip.config(text=f"不透明度 {a:.0%}（滑鼠滾輪調整）")
        self.l_tip.pack(fill="x", pady=(4, 0))
        if self._tip_job:
            self.win.after_cancel(self._tip_job)
        self._tip_job = self.win.after(1200, self._wheel_done)

    def _wheel_done(self):
        self._tip_job = None
        self.l_tip.pack_forget()
        save_config(self.app.cfg)  # 停下來才存，不要每格都寫檔

    def _drag_start(self, e):
        self._off = (e.x_root - self.win.winfo_x(), e.y_root - self.win.winfo_y())

    def _drag(self, e):
        self.win.geometry(f"+{e.x_root - self._off[0]}+{e.y_root - self._off[1]}")

    def update(self, s) -> None:
        if s.phase != self._phase:
            self._phase = s.phase
            bg, fg, _ = PHASES[s.phase]
            self.l_phase.config(text=f"● {s.phase}", bg=bg, fg=fg)
        self.b_pause.config(text="▶" if s.paused else "⏸")
        if not s.running:
            name, text = "hoyoTTS", "按 ⤢ 回到主視窗，再按「開始」"
        else:
            name = (s.name or "旁白") if s.in_dialogue else ""
            if s.speaking:
                # speaking 是「聲音：台詞」；聲音跟角色名一樣時不重複顯示。
                # 🔊 後面不留空白：Tk 只在空白處換行，留了長句會在喇叭後面先斷行
                voice, _, said = s.speaking.partition("：")
                text = "🔊" + (said if said and voice == name else s.speaking)
            else:
                text = s.text if s.in_dialogue else (
                    "等待劇情對話（沒有對話時會自動隱藏）" if self.app.cfg["mini"].get("auto_hide", True)
                    else "等待下一段劇情對話")
        if len(text) > 70:
            text = text[:69] + "…"
        if self.l_name.cget("text") != name:
            self.l_name.config(text=name)
        if self.l_text.cget("text") != text:
            self.l_text.config(text=text)
        self._auto_show(s)

    def _auto_show(self, s) -> None:
        """只在對話時出現（對話結束 2 秒後隱藏；滑鼠在上面時不隱藏）。顯示中每 2 秒重新推到最上層：
        遊戲回到前景時 Windows 有時會把它壓下去。顯示／推上去都不會搶走遊戲的焦點。"""
        now = time.time()
        if not hasattr(self, "_hwnd"):
            return
        busy = s.running and (s.in_dialogue or bool(s.speaking) or s.synthesizing)
        if busy or not self.app.cfg["mini"].get("auto_hide", True) or self._hovered():
            self._want_at = max(self._want_at, now)
        show = now - self._want_at < 2.0
        if show != self._shown:
            self._shown = show
            _show_no_activate(self._hwnd, show)
            self._raised_at = now
        elif show and now - self._raised_at > 2.0:
            self._raised_at = now
            _show_no_activate(self._hwnd, True)

    def _hovered(self) -> bool:
        if not self._shown:
            return False
        x, y = self.win.winfo_pointerxy()
        wx, wy = self.win.winfo_rootx(), self.win.winfo_rooty()
        return wx <= x < wx + self.win.winfo_width() and wy <= y < wy + self.win.winfo_height()

    def raise_(self) -> None:
        """叫出來並放到最上層（系統匣選單用；沒有對話時也顯示幾秒）。"""
        self._want_at = time.time() + 1
        self._shown = True
        _show_no_activate(self._hwnd, True)

    def destroy(self) -> None:
        if self._tip_job:  # 剛調完透明度還沒存
            self.win.after_cancel(self._tip_job)
            self._tip_job = None
            save_config(self.app.cfg)
        self.win.destroy()


def _show_no_activate(hwnd: int, show: bool) -> None:
    """顯示（放到最上層，不搶焦點）或隱藏。不用 Tk 的 deiconify：它會把視窗設成前景，全螢幕的原神會被縮小。"""
    try:
        import ctypes

        u = ctypes.windll.user32
        u.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_uint]
        if show:
            # HWND_TOPMOST；SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE | SWP_SHOWWINDOW
            u.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x40)
        else:
            u.ShowWindow(ctypes.c_void_p(hwnd), 0)  # SW_HIDE
    except Exception:
        pass


def _prune_logs(d: str, keep_days: int = 7) -> None:
    """刪掉 keep_days 天以前的紀錄檔。"""
    try:
        cutoff = time.time() - keep_days * 86400
        for name in os.listdir(d):
            p = os.path.join(d, name)
            if name.endswith(".log") and os.path.getmtime(p) < cutoff:
                os.remove(p)
    except OSError:
        pass


def _no_activate(win: tk.Toplevel) -> None:
    """點視窗不會變成前景視窗（也不會出現在工作列／Alt+Tab）。"""
    try:
        import ctypes

        u = ctypes.windll.user32
        hwnd = int(win.wm_frame(), 16)
        GWL_EXSTYLE, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW = -20, 0x08000000, 0x00000080
        u.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        u.GetWindowLongPtrW.argtypes = (ctypes.c_void_p, ctypes.c_int)
        u.SetWindowLongPtrW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t)
        ex = u.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
        u.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, ex | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
    except Exception:
        pass


def _top_right() -> tuple[int, int]:
    """遊戲所在螢幕（找不到遊戲就用主螢幕）可用區域的右上角。"""
    import ctypes
    from ctypes import wintypes

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    try:
        from .capture import find_game_window

        u = ctypes.windll.user32
        u.MonitorFromWindow.restype = u.MonitorFromPoint.restype = ctypes.c_void_p
        hwnd = find_game_window()
        MONITOR_DEFAULTTOPRIMARY = 1
        mon = (u.MonitorFromWindow(ctypes.c_void_p(hwnd), MONITOR_DEFAULTTOPRIMARY) if hwnd
               else u.MonitorFromPoint(wintypes.POINT(0, 0), MONITOR_DEFAULTTOPRIMARY))
        mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
        if u.GetMonitorInfoW(ctypes.c_void_p(mon), ctypes.byref(mi)):
            return mi.rcWork.right, mi.rcWork.top
    except Exception:
        pass
    return ctypes.windll.user32.GetSystemMetrics(0), 0


def run() -> None:
    try:
        ctypes_dpi()
    except Exception:
        pass
    root = tk.Tk()
    # 先藏起來，圖示設好再顯示：視窗一出現工作列就會抓圖示，
    # 那時還是 Tk 預設的 16px，以系統管理員身分執行時工作列不一定會再更新，就一直是糊的
    root.withdraw()
    app = App(root)
    if not app.cfg["mini"].get("open"):  # 上次是迷你模式就不顯示主視窗（App 會開迷你視窗）
        root.deiconify()
    root.mainloop()


def _taskbar_dpi(classes=("Shell_TrayWnd", "Shell_SecondaryTrayWnd")) -> int:
    """所有工作列（每個螢幕各一條）裡最高的 DPI。一個視窗只能給一張大圖示，
    給最大的那個尺寸：最高 DPI 的工作列剛好不用縮放，其他的是縮小（縮小比放大清楚很多）。
    classes=("Shell_TrayWnd",)：只看主工作列（系統匣只在主工作列）。"""
    import ctypes

    u32 = ctypes.windll.user32
    u32.FindWindowExW.restype = ctypes.c_void_p
    u32.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p]
    u32.MonitorFromWindow.restype = ctypes.c_void_p
    u32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
    # 這個程序是 system DPI aware，查別的螢幕的 DPI 只會拿到系統 DPI：這段暫時切成 per-monitor
    old = u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    try:
        dpis = []
        for cls in classes:
            h = None
            while True:
                h = u32.FindWindowExW(None, h, cls, None)
                if not h:
                    break
                mon = u32.MonitorFromWindow(ctypes.c_void_p(h), 2)
                dx, dy = ctypes.c_uint(), ctypes.c_uint()
                if mon and ctypes.windll.shcore.GetDpiForMonitor(ctypes.c_void_p(mon), 0, ctypes.byref(dx),
                                                                   ctypes.byref(dy)) == 0:
                    dpis.append(dx.value)
        return max(dpis) if dpis else 96
    finally:
        if old:
            u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(old))


def set_window_icon(root: tk.Tk, ico: str) -> None:
    """Tk 只給 Windows 32px 的大圖示，工作列再自己縮放（Win11 100% 縮放是 24px、150% 是 36px），
    縮放比例不是整數就很糊。直接從 .ico 挑剛好工作列大小的那張（ico 裡有為小尺寸另外畫的清楚版本）
    設成視窗的大圖示；多個螢幕縮放不同時，以最高的為準。"""
    import ctypes
    import sys

    try:
        root.update_idletasks()
        hwnd = int(root.wm_frame(), 16)
        u32 = ctypes.windll.user32
        u32.LoadImageW.restype = ctypes.c_void_p
        u32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        try:
            dpi = _taskbar_dpi()
        except Exception:
            dpi = u32.GetDpiForWindow(ctypes.c_void_p(hwnd)) or 96
        win11 = sys.getwindowsversion().build >= 22000
        big = round((24 if win11 else 32) * dpi / 96)
        small = round(16 * dpi / 96)
        handles = {}
        for which, size in ((1, big), (0, small)):  # ICON_BIG、ICON_SMALL
            h = u32.LoadImageW(None, ico, 1, size, size, 0x10)  # IMAGE_ICON、LR_LOADFROMFILE
            if h:
                handles[which] = h
                u32.SendMessageW(ctypes.c_void_p(hwnd), 0x80, ctypes.c_void_p(which), ctypes.c_void_p(h))  # WM_SETICON
        # 以系統管理員身分執行時，工作列（非管理員的 explorer）不用上面設的視窗圖示，
        # 改拿視窗類別的「小」圖示（Tk 設的 16px）放大成 36px，所以很糊。類別的大小圖示都換成工作列那張。
        if 1 in handles:
            u32.SetClassLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
            u32.SetClassLongPtrW.restype = ctypes.c_void_p
            for idx in (-14, -34):  # GCLP_HICON、GCLP_HICONSM
                u32.SetClassLongPtrW(ctypes.c_void_p(hwnd), idx, ctypes.c_void_p(handles[1]))
    except Exception:
        pass


def ctypes_dpi() -> None:
    """高 DPI 螢幕下字不要糊掉；並設定自己的 AppUserModelID，工作列才會顯示 hoyoTTS 的圖示而不是 Python 的。"""
    import ctypes

    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("hoyoTTS.app")
    except (AttributeError, OSError):
        pass
