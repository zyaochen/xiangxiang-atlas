"""Verified fixes & clean Chinese punctuation polish for atlas GOLD entries."""

from __future__ import annotations

import re

VERIFIED_OVERRIDES: dict[str, dict] = {
    "finland": {
        "habitat": (
            "芬兰被称为「千湖之国」，全国有超过 18 万座清澈湖泊和大片郁郁葱葱的针叶森林。"
            "每年冬天，北极圈上的拉普兰白雪皑皑，绚丽的绿紫色极光会在夜空中像丝带一样跳舞。"
        ),
        "era_background": (
            "芬兰于 1917 年独立，以温柔重视童年的基础教育、简洁实用的北欧设计，以及北极圈罗瓦涅米圣诞老人村闻名世界。"
        ),
        "poem_or_song": "「叮叮当，叮叮当，铃儿响叮当，雪橇飞过白茫茫的小松林！」—— 冬日欢歌",
        "hands_on": "用红白彩纸和棉花做一顶小小圣诞帽，再用绿蓝彩笔在黑卡纸上划出波浪形的「北极光」贴在窗边！",
        "safety_tip": "芬兰冬季气温常低至零下二十摄氏度，去冰雪世界旅行时穿防风保暖羽绒服、戴厚手套与防滑雪地靴，不舔结冰金属栏杆。",
        "magnifier_3": [
            "北极圈线正好穿过芬兰北部的罗瓦涅米，可以一脚跨进北极圈",
            "夏天会出现「极昼」（午夜太阳），冬天有机会遇见漫天极光",
            "森林里生活着拉雪橇的驯鹿，也是姆明童话故事的故乡",
        ],
        "parent_qa": {
            "q": "在芬兰北部的冬天夜晚，抬头有机会看到什么像彩色丝带一样舞动的自然奇观？",
            "options": ["绚丽的北极光", "沙漠海市蜃楼", "热带椰子林"],
            "answer": 0,
            "explain": "答对啦！靠近北极圈的芬兰拉普兰，是全世界最适合欣赏绿色和紫色北极光的地方之一。",
        },
        "lookalikes": ["norway", "iceland"],
        "sister_link": "🌿 [去《自然大百科》看驯鹿与极光原理](https://zyaochen.github.io/xiangxiang-encyclopedia/)",
    },
    "china-antarctic-station": {
        "habitat": (
            "在地球最南端的纯白冰雪大陆上，飘扬着鲜艳的五星红旗！这里建有我国最早的南极科考站「长城站」（1985 年建成），"
            "还有中山站、昆仑站、泰山站和 2024 年开站的秦岭站，科学家叔叔阿姨在这里观察企鹅、冰川与星空。"
        ),
        "era_background": (
            "1985 年 2 月 20 日，中国第一座南极科学考察站长城站在乔治王岛落成，开启了中国科学家探索南极冰雪奥秘的伟大旅程。"
        ),
        "poem_or_song": "「千里冰封，万里雪飘。」—— 冰雪山河吟",
        "hands_on": "用蓝色卡纸当南冰洋、白色黏土捏一座冰雪大陆，再插一面小纸旗标出「中国长城站」，旁边捏两只小企鹅站岗！",
        "safety_tip": "南极是全人类共同保护的纯净冰雪大陆，科考和探访都必须严格遵守《南极条约》，不留下一点垃圾，也不主动靠近打扰野生企鹅。",
        "magnifier_3": [
            "橙红色的鲜艳科考站建筑，在白茫茫雪地里像灯塔一样醒目",
            "我国破冰船「雪龙号」「雪龙 2 号」负责运送科学家和物资",
            "中国在南极已经建成五座科考站，分布在沿海与冰盖高处",
        ],
        "parent_qa": {
            "q": "1985 年建成的中国第一座南极科学考察站叫什么名字？",
            "options": ["长城站", "太空站", "海底站"],
            "answer": 0,
            "explain": "答对啦！1985 年建成的「长城站」是中国在南极的第一座科考站，名字象征中华儿女的坚韧精神。",
        },
        "lookalikes": ["antarctica", "arctic-ocean"],
        "sister_link": "🌿 [去《自然大百科》认识帝企鹅与冰川](https://zyaochen.github.io/xiangxiang-encyclopedia/)",
    },
    "arctic-ocean": {
        "habitat": (
            "北冰洋位于地球最北端，是四大洋里面积最小、天气最寒冷的一片冰海。"
            "厚厚的白色海冰漂浮在深蓝海面上，披着雪白厚皮毛的北极熊、圆滚滚的海豹与长牙海象把这里当成家园。"
        ),
        "era_background": (
            "北冰洋四周被亚洲、欧洲与北美洲陆地环绕，和陆地构成的南极洲正好相反——南极是「冰盖陆地」，北极则是「结冰海洋」。"
        ),
        "poem_or_song": "「小白熊，踩浮冰，呼呼北风吹不冷！」—— 极地童谣",
        "hands_on": "往一盆清水里放几块大冰块当「北冰洋浮冰」，看一看冰块是浮在水面还是沉在水底，感受北极海冰的神奇浮力！",
        "safety_tip": "提醒孩子随手关灯、节约用电与纸张，减少温室气体排放，就是在帮助远方的北极熊留住脚下的海冰家园。",
        "magnifier_3": [
            "北冰洋以漂浮的海洋浮冰为主，没有南极那样厚重的整块大陆",
            "北极熊只住在北极，企鹅只住在南极，它们平时不会在野外见面",
            "北极熊的皮肤其实是黑色的，透明中空毛发让它看起来雪白又保暖",
        ],
        "parent_qa": {
            "q": "北极熊和野生帝企鹅，哪一个住在地球最北端的北冰洋？",
            "options": ["北极熊", "帝企鹅", "大袋鼠"],
            "answer": 0,
            "explain": "答对啦！北极熊住在北极的北冰洋冰面上，而帝企鹅住在地球另一头的南极洲！",
        },
        "lookalikes": ["antarctica", "greenland"],
        "sister_link": "🌿 [去《自然大百科》认识北极熊与海豹](https://zyaochen.github.io/xiangxiang-encyclopedia/)",
    },
}


def _clean_text(text: str) -> str:
    text = re.sub(r"「\s+", "「", text)
    text = re.sub(r"\s+」", "」", text)
    return text


def apply_fixes(gold: dict[str, dict]) -> None:
    """Apply verified overrides and strip malformed spaces inside quotes."""
    for key, patch in VERIFIED_OVERRIDES.items():
        gold[key] = patch
    for key, entry in list(gold.items()):
        cleaned = dict(entry)
        for field in (
            "habitat",
            "era_background",
            "poem_or_song",
            "hands_on",
            "safety_tip",
            "sister_link",
        ):
            if isinstance(cleaned.get(field), str):
                cleaned[field] = _clean_text(cleaned[field])
        if isinstance(cleaned.get("magnifier_3"), list):
            cleaned["magnifier_3"] = [
                _clean_text(x) if isinstance(x, str) else x
                for x in cleaned["magnifier_3"]
            ]
        qa = cleaned.get("parent_qa")
        if isinstance(qa, dict):
            qa = dict(qa)
            for qf in ("q", "explain"):
                if isinstance(qa.get(qf), str):
                    qa[qf] = _clean_text(qa[qf])
            if isinstance(qa.get("options"), list):
                qa["options"] = [
                    _clean_text(x) if isinstance(x, str) else x for x in qa["options"]
                ]
            cleaned["parent_qa"] = qa
        gold[key] = cleaned
