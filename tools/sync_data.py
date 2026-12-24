#!/usr/bin/env python3
"""Sync data/places.json + data/media_manifest.json into 12 book/*.md chapters and playground/data.js."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from atlas_depth import (
    GEO_RECORDS,
    render_ch01_atlas_guide,
    render_ch11_passport,
)
from places_enrich import template_enrichment

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BOOK_DIR = ROOT / "book"
PG_DIR = ROOT / "playground"

CHAPTER_SPEC = [
    (
        "02-china-north-northeast.md",
        "ATLS-02",
        "中国 34 省游历",
        "华北与东北（8 省区市）：长城、草原与冰雪王国",
        "china",
        {"华北", "东北"},
        "03-china-regions-map.svg",
    ),
    (
        "03-china-east.md",
        "ATLS-03",
        "中国 34 省游历",
        "华东水乡与山海（8 省市）：江南园林、黄山与日月潭",
        "china",
        {"华东"},
        "06-world-foods-table.svg",
    ),
    (
        "04-china-central-south.md",
        "ATLS-04",
        "中国 34 省游历",
        "华中与华南（8 省区）：中原甲骨文、桂林山水与椰林海岸",
        "china",
        {"华中", "华南"},
        "02-transport-time-ruler.svg",
    ),
    (
        "05-china-southwest-northwest.md",
        "ATLS-05",
        "中国 34 省游历",
        "西南与西北（10 省区市）：大熊猫竹林、雪域高原与丝路月牙泉",
        "china",
        {"西南", "西北"},
        "05-animal-homelands.svg",
    ),
    (
        "06-world-asia.md",
        "ATLS-06",
        "七大洲世界奇观",
        "亚洲邻国奇遇（10 国）：樱花富士山、花园狮城与热气球",
        "world",
        {"亚洲", "亚洲/欧洲"},
        "07-world-greetings-ring.svg",
    ),
    (
        "07-world-europe.md",
        "ATLS-07",
        "七大洲世界奇观",
        "欧洲童话与极光（12 国）：埃菲尔铁塔、雪山火车与圣诞村",
        "world",
        {"欧洲", "欧洲/亚洲"},
        "01-earth-day-night.svg",
    ),
    (
        "08-world-africa.md",
        "ATLS-08",
        "七大洲世界奇观",
        "非洲草原与金字塔（6 国）：马赛马拉长颈鹿与猴面包树",
        "world",
        {"非洲"},
        "05-animal-homelands.svg",
    ),
    (
        "09-world-americas.md",
        "ATLS-09",
        "七大洲世界奇观",
        "北美洲与南美洲（12 地区）：大峡谷、亚马孙与天空之镜",
        "world",
        {"北美洲", "北美洲（丹麦自治领）", "南美洲"},
        "04-world-continents-oceans.svg",
    ),
    (
        "10-world-oceania-poles.md",
        "ATLS-10",
        "七大洲世界奇观",
        "大洋洲与南北两极（8 地区）：袋鼠珊瑚礁、帝企鹅与北极熊",
        "world",
        {"大洋洲", "南极与北极"},
        "08-polar-to-equator.svg",
    ),
]


def _clean_sister_link(raw: str, self_repo: str = "xiangxiang-atlas") -> str:
    """Drop self-referential links back to this pavilion."""
    if not raw:
        return ""
    kept = [
        part.strip()
        for part in raw.split("｜")
        if part.strip() and f"/{self_repo}/" not in part
    ]
    return " ｜ ".join(kept)


def _qa_block(qa: dict) -> str:
    opts = qa.get("options") or []
    if len(opts) != 3:
        return ""
    ans_idx = qa.get("answer", 0)
    letters = ["A", "B", "C"]
    lines = [f'\n??? tip "🎯 亲子小问答：{qa.get("q", "")}"']
    options_str = " ｜ ".join(f"{letters[i]}. {o}" for i, o in enumerate(opts))
    lines.append(f"    选项：{options_str}\n")
    correct = opts[ans_idx]
    lines.append(
        f"    **答案**：**{letters[ans_idx]}. {correct}** — {qa.get('explain', '')}"
    )
    return "\n".join(lines)


def _chapter_index_table(sub: list[dict], manifest: dict) -> str:
    """章头词条速查表（默认折叠，编号 / 词条 / 地区 / 地标 / 美食）。"""
    if not sub:
        return ""
    rows = [
        f'??? info "📋 本卷目的地速查表（共 {len(sub)} 处，点此展开）"\n',
        "    | 编号 | 词条 | 地区 · 省会/中心 | 代表地标 | 代表美食 |",
        "    |---|---|---|---|---|",
    ]
    for p in sub:
        rows.append(
            f"    | {p['code']} | **{p['name']}**（{p['pinyin']}） | {p['region']} · {p['hub']} | {p['landmark']} | {p['food']} |"
        )
    return "\n".join(rows) + "\n\n---\n"


def _chapter_tail(sub: list[dict]) -> str:
    """章末亲子问答 2 题 + 章手工作业 + 安静读 1 分钟。"""
    if not sub:
        return ""
    # 选两条条目生成 quiz
    a, b = (sub + sub)[0], (sub + sub)[1] if len(sub) > 1 else sub[0]
    qa1 = {
        "q": f"在「{a['name']}」旅行时，最适合带孩子吃一口的本地代表美食是什么？",
        "options": [a["food"], "四川火锅", "北京烤鸭"],
        "answer": 0,
        "explain": f"答对啦！{a['name']}最具代表性的就是「{a['food']}」。",
    }
    qa2 = {
        "q": f"「{b['name']}」地区最具代表性的地标或风景是哪一个？",
        "options": [b["landmark"], "埃及金字塔", "南极冰原"],
        "answer": 0,
        "explain": f"答对啦！{b['name']}的招牌风景正是「{b['landmark']}」。",
    }
    region_eg = sub[0]
    hands_on = (
        f"### 🎨 章末亲子手工\n\n"
        f"**「一章藏宝图」**：把本章 {len(sub)} 处地名都写在一张 A4 纸上（妈妈念、孩子写或画一个图标），"
        f"让孩子给「最想去的一处」贴上 ✪ 星贴；晚上睡前一起跟着地图讲述「今天，我们从"
        f" {region_eg['name']} 出发，途中又经过了哪些地方？」"
    )
    return (
        "---\n\n"
        "## 🌙 章末睡前 3 分钟\n\n"
        + _qa_block(qa1).replace('??? tip "🎯 亲子小问答', '??? tip "🎯 章末亲子问答 1')
        + "\n\n"
        + _qa_block(qa2).replace('??? tip "🎯 亲子小问答', '??? tip "🎯 章末亲子问答 2')
        + f"\n\n{hands_on}\n\n"
        f"### 安静读 1 分钟\n\n"
        f"合上书之前，让爸爸妈妈和孩子各自闭上眼睛 20 秒——回想今天读到的最有画面感的一处地方，"
        f"用 1 句话告诉对方「为什么想记住它」。"
    )


def render_place_block(
    p: dict, m: dict, places_by_id: dict[str, dict] | None = None
) -> str:
    author = m.get("author", "Wikimedia Commons")
    lic = m.get("license", "Open License")
    en = template_enrichment(p)
    looks = en.get("lookalikes") or []
    if looks and places_by_id:
        names = [places_by_id.get(x, {}).get("name", x) for x in looks]
        looks_str = "、".join(f"「{n}」" for n in names)
    elif looks:
        looks_str = "、".join(f"「{x}」" for x in looks)
    else:
        # 模板：默认填同 region 其他 id
        if places_by_id:
            same_region = [
                x["name"]
                for x in places_by_id.values()
                if x["region"] == p["region"] and x["id"] != p["id"]
            ][:2]
            looks_str = (
                "、".join(f"「{n}」" for n in same_region)
                if same_region
                else "（本章内同类对照待补全）"
            )
        else:
            looks_str = "（本章内同类对照待补全）"
    ext_lines = [
        f"- **代表地标与风景**：{p['landmark']}",
        f"- **🌏 实地氛围**：{en['habitat']}",
        f"- **📜 时代背景**：{en['era_background']}",
        f"- **✨ 哇！冷知识**：{p['fun_fact']}",
        "- **🔍 放大镜 3 个特征**：",
        *[f"    - {x}" for x in en.get("magnifier_3", [])],
        f"- **🎵 诗与歌谣**：{en['poem_or_song']}",
        f"- **🐾 联动《自然大百科》**：{p['animal_name']}",
        f"- **🛡️ 安全与文明旅行提醒**：{en['safety_tip']}",
        f"- **👀 同类对照**：{looks_str}",
    ]
    sister = _clean_sister_link(en.get("sister_link", ""))
    if sister:
        ext_lines.append(f"- **📚 姐妹馆互链**：{sister}")
    ext_lines.append(f"- *实拍图源：{author}（{lic}）*")
    ext_body = "\n".join(f"    {line}" for line in ext_lines)

    return f"""## {p["code"]} · {p["name"]}（{p["pinyin"]} · {p["en"]}）

<div class="enc-card" markdown="1">
<div class="enc-meta">
  <span class="enc-pill">{p["region"]}</span>
  <span class="enc-pill">📍 {p["hub"]}</span>
  <span class="enc-pill enc-pill-warm">🍽️ {p["food"]}</span>
  <span class="enc-pill">💬 {p["greeting"]}</span>
</div>

![{p["name"]} · {p["landmark"]}](assets/photos/{p["id"]}.webp)

- **👶 3 岁指着看**：{p["age3"]}
- **🤔 4 岁为什么**：{p["age4"]}
- **🔬 5–6 岁小科学家**：{p["age5"]}
- **🎨 亲子手工**：{en["hands_on"]}
</div>

??? note "📖 给妈妈的延伸 · 地理背景、歌谣与安全"

{ext_body}
{_qa_block(en.get("parent_qa", {}))}
"""


def render_readme(places: list[dict]) -> str:
    rows = [
        "| ATLS-01 | 指南与地球课 | [3–6 岁家庭环球启蒙与安全旅行指南](01-how-to-travel-with-kids.md) | 方法论 | 地球自转时差、交通速度尺与 6 条防走失安全守则 |",
    ]
    for fname, code, stage, title, scope, regions, _ in CHAPTER_SPEC:
        cnt = sum(1 for p in places if p["scope"] == scope and p["region"] in regions)
        rows.append(
            f"| {code} | {stage} | [{title}]({fname}) | {cnt} 处 | 实拍地标 + 美食 + 当地问候 + 三层年龄口播 |"
        )
    rows.append(
        "| ATLS-11 | 指南与地球课 | [世界时钟、各国你好与 A4 环球护照打印指南](11-world-clock-and-passport.md) | 互动打印 | 地球昼夜小钟、20+ 语言你好、中国 34 省打卡护照 |"
    )
    table = "\n".join(rows)
    return f"""# ATLS-00｜想想的世界地图与中国游历馆

> 献给**想想妈妈**和**想想**的 3–6 岁地理与人文游历知识库（**电子书给父母查旅行方法与安全守则，游乐场给孩子直接点亮足迹、听各国你好、玩认钟表**）：完整走遍**中国 34 个省级行政区** + **七大洲 48 个世界精选国家与自然奇观**（共 **{len(places)} 处实拍地标 WebP** + **10 幅水彩暖纸地理绘本 SVG**），配备护眼零广告的 **[想想的世界地图游乐场](playground/)**（可点亮旅行足迹地图 · 实时地球昼夜小钟 + **大班认钟表小挑战** · 世界你好发音墙 · 联动《自然大百科》动物产地 · 一键离线包 · A4 环球护照打印）。

![想想的世界地图与中国游历馆全景路线](assets/svg/00-atlas-overview.svg)

!!! tip "🗺️ 本馆在「幼儿园 3 年学前规划」中的专属担当"
    - **大班数学 · 认钟表与时间感**：游乐场「⏰ 昼夜小钟」把全球时差与**整点/半点认钟表挑战**结合，玩着学会读表盘。
    - **英语与多语语感**：20+ 种语言「世界你好」发音墙 + 48 国双语地标，滋养开放的语言好奇心。
    - **出行安全规范**：强化「绝不跟陌生人走」与大班必备的**家庭住址 + 爸爸手机号**出行记忆演练。

## 全书目录（11 篇 · 中国 34 省 + 世界 48 国）

| 编号 | 分卷 | 章节标题 | 收录 | 看点 |
|---|---|---|---:|---|
{table}

## 科学、安全与隐私底线

- **全部 82 张实拍照片版权清白**：取自 Wikimedia Commons 开放许可（CC0 / PD / CC BY / CC BY-SA），本地 WebP 静态打包（约 2.8 MB），逐条署名见 [`CREDITS.md`](../CREDITS.md)。
- **零上传家庭隐私**：想想去过哪些省、贴了哪张旅行自拍、记录了哪句童言全部只存自家本机（`localStorage` + `IndexedDB`），支持一键导出完整 JSON 备份。
- **护眼舒适阅读**：支持无波点暖纸 / 暖杏护眼 / 柔和暗夜三色温、三档字号、专注阅读模式与 15 分钟温柔护眼提醒。
"""


def render_ch01() -> str:
    return """# ATLS-01｜指南与地球课｜3–6 岁家庭环球启蒙与安全旅行指南

> 最好的地理启蒙，不是让 3 岁孩子背诵干巴巴的省会名单，而是把家里餐桌上的哈密瓜、动物园里的大熊猫、电视里的雪山极光，悄悄连成一张有温度的地球地图。

![为什么地球这边吃早饭，那边正在睡大觉？](assets/svg/01-earth-day-night.svg)

## 1. 三岁、四岁、五六岁怎么玩这张地图？

- **3 岁（指认与美食）**：只看实拍照片和颜色——指着熊猫说「四川」、指着椰子说「海南」、指着高塔说「巴黎」，每次看 2–3 个地方就收书。
- **4 岁（交通与问候）**：开始理解「远和近」——坐高铁 4 小时和坐飞机 12 小时的差别，学一句「Bonjour」「Jambo」「扎西德勒」。
- **5–6 岁（昼夜与地球）**：用一颗橘子和手电筒演示地球自转，看看游乐场里「⏰ 此刻地球昼夜小钟」，理解为什么北京吃早饭时纽约小朋友正准备睡觉、为什么 12 月澳大利亚正在过夏天！

![从北京出发去旅行：走着、坐高铁、坐飞机有多快？](assets/svg/02-transport-time-ruler.svg)

## 2. 出门旅行 6 条儿童安全与文明底线

![3–6 岁小探险家出门旅行安全与文明守则](assets/svg/09-travel-safety-checklist.svg)
"""


def render_ch11() -> str:
    return """# ATLS-11｜指南与地球课｜世界时钟、各国你好与 A4 环球护照打印指南

> 带娃坐高铁或长途飞机时，最好的无屏安抚法不是刷短视频，而是掏出提前打好的 A4《想想的环球护照》，每到一个城市就盖章涂色！

![用 12 种语言向世界微笑说「你好」](assets/svg/07-world-greetings-ring.svg)

## 在「想想的世界地图游乐场」里能做什么？

1. **🗺️ 点亮中国 34 省与七大洲足迹**：每亲眼去过一个城市就点亮印章，还能贴上想想在当地拍的一张纪念照（仅存自家手机）。
2. **⏰ 此刻地球昼夜小钟**：自动按当前实时北京时间，算出东京、巴黎、伦敦、纽约、悉尼、开罗、南极现在是白天还是黑夜。
3. **💬 世界你好发音墙**：收录 20+ 种语言与方言问候，一键慢速朗读。
4. **🖨️ A4 无屏打印中心**：一键打印「中国 34 省涂色打卡清单」「3×3 机场高铁寻宝 Bingo」与「想想的专属环球护照内页」。
"""


def render_outputs() -> dict[Path, str]:
    places = json.loads((DATA_DIR / "places.json").read_text(encoding="utf-8"))
    manifest = json.loads(
        (DATA_DIR / "media_manifest.json").read_text(encoding="utf-8")
    ).get("items", {})

    outputs: dict[Path, str] = {
        BOOK_DIR / "README.md": render_readme(places),
        BOOK_DIR / "01-how-to-travel-with-kids.md": render_ch01_atlas_guide(),
        BOOK_DIR / "11-world-clock-and-passport.md": render_ch11_passport(),
    }

    for fname, code, stage, title, scope, regions, svg_name in CHAPTER_SPEC:
        sub = [p for p in places if p["scope"] == scope and p["region"] in regions]
        places_by_id = {p["id"]: p for p in places}
        chunks = [
            f"# {code}｜{stage}｜{title}\n",
            f"![{title}](assets/svg/{svg_name})\n",
            f"> 本章收录 **{len(sub)} 处目的地**，全部配有开放许可实拍地标、特色美食、当地问候语、3/4/5–6 岁三层口播与安全旅行提醒。\n",
            _chapter_index_table(sub, manifest),
        ]
        for p in sub:
            chunks.append(
                render_place_block(p, manifest.get(p["id"], {}), places_by_id)
            )
        chunks.append(_chapter_tail(sub))
        outputs[BOOK_DIR / fname] = "\n".join(chunks)

    svg_assets = [
        f"../assets/svg/{p.name}"
        for p in sorted((BOOK_DIR / "assets" / "svg").glob("*.svg"))
    ]
    pg_places = []
    for p in places:
        m = manifest.get(p["id"], {})
        en = template_enrichment(p)
        item = dict(p)
        item["photo"] = f"../assets/photos/{p['id']}.webp"
        item["credit"] = (
            f"{m.get('author', 'Wikimedia Commons')}（{m.get('license', 'Open License')}）"
        )
        item["source_url"] = m.get("source_url", "")
        for ek in (
            "habitat",
            "era_background",
            "poem_or_song",
            "hands_on",
            "safety_tip",
            "magnifier_3",
            "parent_qa",
            "lookalikes",
        ):
            item[ek] = en.get(ek)
        pg_places.append(item)

    payload = {
        "version": "3.0",
        "places": pg_places,
        "records": GEO_RECORDS,
        "svgAssets": svg_assets,
    }
    outputs[PG_DIR / "data.js"] = (
        "// Auto-generated from data/places.json via tools/sync_data.py — do not hand-edit.\n"
        f"window.ATLAS_DATA = {json.dumps(payload, ensure_ascii=False)};\n"
    )
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs = render_outputs()
    if args.check:
        stale = [
            str(path.relative_to(ROOT))
            for path, content in outputs.items()
            if not path.exists() or path.read_text(encoding="utf-8") != content
        ]
        if stale:
            print("sync_data --check FAILED. Stale:", ", ".join(stale), file=sys.stderr)
            return 1
        print(f"OK: synced {len(outputs)} atlas files in sync.")
        return 0

    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(
        f"OK: synced {len(outputs) - 1} book chapters + playground/data.js (82 places)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
