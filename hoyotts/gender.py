"""找不到模型的 NPC：判斷男女，選男聲或女聲的後備聲音。

依序（玩家在「角色對應」手動指定的優先，那個在 engine 裡處理）：
1. 內建名單：已知的 NPC（7.0 之後資料集沒有體型，靠這裡補）
2. 資料表 data/npc_gender.json：從社群資料集整理的 6.7 版以前 NPC 體型（tools/build_npc_gender.py 產生）
3. 稱謂關鍵字：先生、小姐、奶奶…
4. 名字最後一個字：娜、莎偏女，夫、郎偏男（只用把握較高的字）
猜不出來、或不是人（通話器、石碑…）回傳 None，維持原本的後備聲音。輸入要先轉成簡體。
"""

from __future__ import annotations

import json
import os

from .voices import normalize

# 已知的 NPC（簡體）。7.0 之後的資料集沒有體型欄位，玩家告訴我們的正解放這裡
KNOWN = {
    "格林": "m",    # 雄性獸人
    "斯露德": "f",  # 女性精靈
}

# 不是人：維持原本的後備聲音（通常是旁白）
NOT_PERSON = ("通话器", "通讯器", "装置", "机关", "石碑", "告示", "留言", "信件", "书页", "日志", "笔记", "广播",
              "录音", "机器", "傀儡", "系统", "提示", "声音", "众人", "人群", "大家", "？？？", "???")

# 稱謂（出現在名字裡任何位置）
MALE_TITLES = ("先生", "大叔", "叔叔", "伯伯", "老伯", "大伯", "爷爷", "老爷", "大爷", "少爷", "公子", "哥哥",
               "大哥", "小哥", "弟弟", "男孩", "男子", "少年", "小伙", "老头", "老翁", "和尚", "父亲", "爸爸",
               "老爹", "王子", "国王", "兄长", "丈夫", "男人", "大汉", "老汉", "老兄", "船长", "掌柜")
FEMALE_TITLES = ("小姐", "女士", "夫人", "太太", "奶奶", "婆婆", "姥姥", "阿姨", "大婶", "婶婶", "姐姐", "姊姊",
                 "大姐", "妹妹", "女孩", "少女", "女子", "姑娘", "老板娘", "妈妈", "母亲", "女儿", "公主", "女王",
                 "修女", "巫女", "妻子", "妇人", "大妈", "阿婆", "嫂", "女人", "千金", "老太")
# 稱謂當結尾的單字（茂才公、王婆、李嫂…）
MALE_SUFFIX_TITLE = ("公", "伯", "叔", "哥", "爷", "翁", "兄", "郎")
FEMALE_SUFFIX_TITLE = ("婆", "姨", "姐", "姊", "妹", "娘", "嫂", "奶", "妈", "婶")

# 名字最後一個字（音譯名、日式名、中式名）。只放把握較高的；拿不準的（尔、德、特、拉、林…）不放
FEMALE_END = set("娜莎娅妮丝莉琳莲兰雅婷娟芳萍铃奈菜香花惠蒂琪薇蕾黛媛嫣妍娇姬婉嫦玲珊瑶")
MALE_END = set("夫金郎雄强刚勇龙虎彪森顿汉介助卫斯克")

LABEL = {"m": "男聲", "f": "女聲"}

_table: dict[str, str] | None = None


def table() -> dict[str, str]:
    global _table
    if _table is None:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "npc_gender.json")
        try:
            with open(p, encoding="utf-8") as f:
                _table = json.load(f).get("names", {})
        except (OSError, ValueError):
            _table = {}
    return _table


def is_known_npc(name: str) -> bool:
    """資料表或內建名單裡的 NPC（名字要先轉簡體、正規化）。"""
    return name in KNOWN or name in table()


def guess(name: str) -> tuple[str | None, str]:
    """(性別 "m"／"f"／None, 依據)。依據是「資料」「稱謂」「名字」，給介面顯示。"""
    n = normalize(name or "")
    if not n or any(k in n for k in NOT_PERSON):
        return None, ""
    if n in KNOWN:
        return KNOWN[n], "資料"
    if n in table():
        return table()[n], "資料"
    m = any(k in n for k in MALE_TITLES)
    f = any(k in n for k in FEMALE_TITLES)
    if m != f:
        return ("m" if m else "f"), "稱謂"
    last = n[-1]
    if len(n) >= 2:
        if last in FEMALE_SUFFIX_TITLE:
            return "f", "稱謂"
        if last in MALE_SUFFIX_TITLE:
            return "m", "稱謂"
        if last in FEMALE_END:
            return "f", "名字"
        if last in MALE_END:
            return "m", "名字"
    return None, ""
