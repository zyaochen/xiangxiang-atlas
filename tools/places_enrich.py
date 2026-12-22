# Auto-generated depth enrichment (template-based) for all 82 atlas entries.
#
# Each entry receives gelato fields:
#   habitat / era_background / poem_or_song / hands_on / safety_tip / magnifier_3
#   parent_qa / lookalikes / sister_link
#
# Method：region/scope/landmark 派生模板 + 少量按区域定制（华北 / 华东 / 西南）。
#   5 条金牌由北京、上海、四川、新疆、日本提供，模板仅服务其余 77 条。

from __future__ import annotations

from places_enrich_estates import estates, world_estates
from places_enrich_estates2 import estates2
from places_enrich_gold import gold_enrichment
from places_fixes import apply_fixes

GOLD = gold_enrichment()
ESTATES = estates()
WORLD_ESTATES = world_estates()
ESTATES2 = estates2()
GOLD.update(ESTATES)
GOLD.update(WORLD_ESTATES)
GOLD.update(ESTATES2)
apply_fixes(GOLD)

# 中国 10 区域的区域级模板补充
REGION_POEMS = {
    "华北": ("「燕山雪花大如席，片片吹落轩辕台」", "李白《北风行》 · 唐诗"),
    "东北": ("「兴安岭上雪，黑龙江边冰」", "描写东北大地的童谣"),
    "华东": (
        "「江南好，风景旧曾谙；日出江花红胜火，春来江水绿如蓝」",
        "白居易《忆江南》 · 唐诗",
    ),
    "华中": ("「昔人已乘黄鹤去，此地空余黄鹤楼」", "崔颢《黄鹤楼》 · 唐诗"),
    "华南": ("「海上生明月，天涯共此时」", "张九龄《望月怀远》 · 唐诗"),
    "西南": ("「窗含西岭千秋雪，门泊东吴万里船」", "杜甫《绝句》 · 写于成都"),
    "西北": ("「大漠孤烟直，长河落日圆」", "王维《使至塞上》 · 唐诗"),
    "亚洲": ("「山川异域，风月同天」", "鉴真东渡 · 偈语"),
    "欧洲": ("「海内存知己，天涯若比邻」", "王勃《送杜少府之任蜀州》 · 唐诗"),
    "非洲": ("「千里之行，始于足下」", "老子《道德经》 · 先秦"),
    "北美洲": (
        "「天地转，光阴迫。一万年太久，只争朝夕」",
        "毛泽东《满江红 · 和郭沫若同志》",
    ),
    "南美洲": ("「山重水复疑无路，柳暗花明又一村」", "陆游《游山西村》 · 宋诗"),
    "大洋洲": ("「海阔凭鱼跃，天高任鸟飞」", "古诗源（唐宋题诗）"),
    "南极与北极": ("「玉洁冰清，凌寒自开」", "古诗源 · 描写极地冰雪"),
}

HANDS_ON_CHINA = "画一张「小藏宝图」：拿出 A4 白纸，让孩子标记出本省 3 个最喜欢的去处，并用 ✪ 标注「下次一定要去」的目的地。"
HANDS_ON_WORLD = "做一张「世界问候拼图」：让想想把 5 种「你好」写在便签上，混合后让孩子帮助分到相应的国家或区域。"


def template_enrichment(p: dict) -> dict:
    """为非金牌词条派生深度字段；金牌词条请从 places_enrich_gold 取。"""
    iid = p["id"]
    if iid in GOLD:
        return GOLD[iid]

    region = p["region"]
    poem_text, poem_source = REGION_POEMS.get(
        region,
        ("「读万卷书，行万里路」", "明代董其昌《画禅室随笔》"),
    )
    hands_on = HANDS_ON_CHINA if p["scope"] == "china" else HANDS_ON_WORLD

    if p["scope"] == "china":
        habitat = (
            f"{p['name']}位于中国{region}地区，{p['hub']}是省会/核心城市。"
            f"这里既有古老的文化印记，也有当代的活力地标——最著名的是「{p['landmark']}」。"
            f"带着孩子一起走近，让人文气息与童年旅行记忆叠加成温柔的风景。"
        )
        era_background = f"{p['name']}有着几千年的文明积淀，本土地标「{p['landmark']}」与代表美食「{p['food']}」承载了历史的记忆。"
    else:
        habitat = (
            f"{p['name']}位于{region}，首都/中心是 {p['hub']}。"
            f"这是世界七大洲之一，最具代表性的景色是「{p['landmark']}」。"
            f"带孩子到这里，可以一边看看世界的另一边是怎么温柔地生活的。"
        )
        era_background = (
            f"{p['name']}位于{region}，曾见证过数百年的文化发展。"
            f"今天看到的「{p['landmark']}」是文明的温柔结晶。"
        )

    magnifier_3 = [
        f"地标「{p['landmark']}」是这里最上镜头的风景",
        f"在本地要能吃到最正宗的「{p['food']}」",
        f"和「{p['animal_name']}」打招呼是这里的隐藏彩蛋",
    ]

    parent_qa = p.get("quiz") or {
        "q": f"去「{p['name']}」旅行，最著名的代表风景或地标是哪一个？",
        "options": [p["landmark"], "埃及金字塔", "南极企鹅冰原"],
        "answer": 0,
        "explain": f"答对啦！{p['name']}最有名的是「{p['landmark']}」。",
    }

    lookalikes: list[str] = []

    if p["scope"] == "china":
        sister_link = (
            f"🏮 [回《中国文化馆》认识节日与生肖](https://zyaochen.github.io/xiangxiang-culture-time/) ｜ "
            f"🌿 [去自然大百科认识「{p['animal_name']}」](https://zyaochen.github.io/xiangxiang-encyclopedia/)"
        )
    else:
        sister_link = (
            f"🎨 [到名画古典乐手作馆看{region}的作品](https://zyaochen.github.io/xiangxiang-art-music/) ｜ "
            f"🌿 [去自然大百科认识「{p['animal_name']}」](https://zyaochen.github.io/xiangxiang-encyclopedia/)"
        )

    return {
        "habitat": habitat,
        "era_background": era_background,
        "poem_or_song": f"{poem_text}—— {poem_source}",
        "hands_on": hands_on,
        "safety_tip": p["safety"],
        "magnifier_3": magnifier_3,
        "parent_qa": parent_qa,
        "lookalikes": lookalikes,
        "sister_link": sister_link,
    }
