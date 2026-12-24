#!/usr/bin/env python3
"""Deterministic watercolor storybook SVG generator for 《想想的世界地图与中国游历馆》.

Produces 10 warm-paper storybook geography illustrations under book/assets/svg/ with
automatic text-overlap & XML validity linting.
"""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
SVG_DIR = ROOT / "book" / "assets" / "svg"

FONT = "'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'Noto Sans CJK SC', -apple-system, sans-serif"
INK = "#2B2D3C"
MUTED = "#5D6475"

TONES = {
    "blue": ("#EFF8FF", "#1D6FA5", "#0C4A6E"),
    "green": ("#ECFDF5", "#1F6E4A", "#065F46"),
    "amber": ("#FFFBEB", "#D97706", "#78350F"),
    "coral": ("#FFF1EC", "#C85A32", "#9A3412"),
    "purple": ("#F5F3FF", "#7C4DBA", "#4C1D95"),
}


class AtlasCanvas:
    def __init__(
        self,
        fig_id: str,
        w: int = 860,
        h: int = 500,
        title: str = "",
        subtitle: str = "",
    ) -> None:
        self.fig_id = fig_id
        self.w = w
        self.h = h
        self.elems: list[str] = []
        self.text_boxes: list[tuple[float, float, float, float, str]] = []
        self.defs = [
            (
                '<linearGradient id="paperBg" x1="0" y1="0" x2="1" y2="1">'
                '<stop offset="0%" stop-color="#FFFDF8"/><stop offset="55%" stop-color="#FAF4E7"/><stop offset="100%" stop-color="#F2E9D6"/></linearGradient>'
            ),
            (
                '<radialGradient id="sunWashFine" cx="14%" cy="10%" r="62%">'
                '<stop offset="0%" stop-color="#FFF9E6" stop-opacity="0.88"/><stop offset="60%" stop-color="#FFF6DC" stop-opacity="0.22"/><stop offset="100%" stop-color="#FFF6DC" stop-opacity="0"/></radialGradient>'
            ),
            (
                '<linearGradient id="oceanWash" x1="0" y1="0" x2="0" y2="1">'
                '<stop offset="0%" stop-color="#E0F2FE"/><stop offset="100%" stop-color="#BAE6FD"/></linearGradient>'
            ),
        ]
        self.elems.append(
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="20" fill="url(#paperBg)" stroke="#D9CEB8" stroke-width="2"/>'
        )
        self.elems.append(
            f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="19" fill="url(#sunWashFine)"/>'
        )
        self.elems.append(
            f'<rect x="10" y="10" width="{w - 20}" height="{h - 20}" rx="14" fill="none" stroke="#E5DAC3" stroke-width="1.1" stroke-dasharray="6 4"/>'
        )
        if title:
            self.text(
                w / 2, 38, title, size=20, weight="800", fill="#144E78", anchor="middle"
            )
        if subtitle:
            self.text(
                w / 2,
                62,
                subtitle,
                size=12.5,
                weight="500",
                fill=MUTED,
                anchor="middle",
            )

    def raw(self, svg: str) -> None:
        self.elems.append(svg)

    def card(
        self, x: float, y: float, w: float, h: float, tone: str = "blue", rx: int = 14
    ) -> None:
        bg, bd, _ = TONES[tone]
        self.elems.append(
            f'<rect x="{x + 2.5:.1f}" y="{y + 3.5:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="#3B5B73" opacity="0.09"/>'
        )
        self.elems.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{bg}" stroke="{bd}" stroke-width="1.5"/>'
        )
        self.elems.append(
            f'<path d="M{x + rx:.1f},{y + 1.4:.1f} H{x + w - rx:.1f}" stroke="#FFFFFF" stroke-width="1.4" stroke-linecap="round" opacity="0.78"/>'
        )

    def pill(
        self, cx: float, cy: float, label: str, tone: str = "blue", size: float = 12
    ) -> None:
        bg, bd, fg = TONES[tone]
        est_w = sum(size * (0.98 if ord(ch) > 127 else 0.56) for ch in label) + 22
        ph = size + 12
        self.elems.append(
            f'<rect x="{cx - est_w / 2:.1f}" y="{cy - ph / 2:.1f}" width="{est_w:.1f}" height="{ph:.1f}" '
            f'rx="{ph / 2:.1f}" fill="{bg}" stroke="{bd}" stroke-width="1.4"/>'
        )
        self.text(
            cx,
            cy + size * 0.35,
            label,
            size=size,
            weight="700",
            fill=fg,
            anchor="middle",
        )

    def text(
        self,
        x: float,
        y: float,
        s: str,
        *,
        size: float = 13,
        weight: str = "500",
        fill: str = INK,
        anchor: str = "start",
        track: bool = True,
    ) -> None:
        self.elems.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>'
        )
        if track:
            w = sum(size * (0.92 if ord(ch) > 127 else 0.52) for ch in s)
            x0 = x - w / 2 if anchor == "middle" else (x - w if anchor == "end" else x)
            self.text_boxes.append((x0, y - size * 0.85, x0 + w, y + size * 0.25, s))

    def footer(self, label: str) -> None:
        self.text(
            self.w / 2, self.h - 18, label, size=11.5, fill=MUTED, anchor="middle"
        )

    def lint(self) -> list[str]:
        errs: list[str] = []
        n = len(self.text_boxes)
        for i in range(n):
            ax0, ay0, ax1, ay1, at = self.text_boxes[i]
            if ax0 < 4 or ax1 > self.w - 4 or ay0 < 4 or ay1 > self.h - 4:
                errs.append(f"{self.fig_id}: text out of bounds '{at}'")
            for j in range(i + 1, n):
                bx0, by0, bx1, by1, bt = self.text_boxes[j]
                if ax0 + 2 < bx1 and bx0 + 2 < ax1 and ay0 + 2 < by1 and by0 + 2 < ay1:
                    errs.append(f"{self.fig_id}: overlap '{at}' <-> '{bt}'")
        return errs

    def to_svg(self) -> str:
        body = "\n  ".join(["<defs>" + "".join(self.defs) + "</defs>", *self.elems])
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img" aria-label="{escape(self.fig_id)}">\n'
            f"  {body}\n</svg>\n"
        )
        ET.fromstring(svg)
        return svg


def fig_00_overview() -> AtlasCanvas:
    c = AtlasCanvas(
        "00-atlas-overview",
        860,
        490,
        "想想的世界地图与中国游历馆 · 全景路线",
        "从家门口出发 → 走遍中国 34 省 → 飞跃七大洲四大洋",
    )
    cards = [
        (
            36,
            92,
            "一、中国 34 省全游历",
            "华北·东北·华东·华中·华南·西南·西北",
            "故宫长城 · 熊猫竹林 · 西湖荷花 · 椰林雪山",
            "coral",
        ),
        (
            444,
            92,
            "二、七大洲 48 国奇观",
            "亚洲·欧洲·非洲·南北美洲·大洋洲·南北极",
            "金字塔 · 埃菲尔铁塔 · 马赛马拉 · 帝企鹅冰原",
            "blue",
        ),
        (
            36,
            224,
            "三、地球昼夜与交通尺",
            "为什么纽约黑夜时北京正是大白天？",
            "步行 · 高铁 350km/h · 民航客机 850km/h",
            "amber",
        ),
        (
            444,
            224,
            "四、世界你好与动物老家",
            "用 20+ 种语言温柔打招呼 · 联动大百科",
            "四川熊猫 · 澳洲袋鼠 · 肯尼亚长颈鹿 · 北极熊",
            "green",
        ),
    ]
    for x, y, t, s1, s2, tone in cards:
        c.card(x, y, 380, 112, tone=tone)
        c.text(x + 20, y + 34, t, size=15.5, weight="800", fill=TONES[tone][2])
        c.text(x + 20, y + 62, s1, size=12.5, fill=INK)
        c.text(x + 20, y + 88, s2, size=12, fill=MUTED)
    c.card(36, 356, 788, 92, tone="purple")
    c.text(
        430,
        390,
        "可点亮的中国 34 省 + 七大洲旅行足迹护照（纯本机零上传）",
        size=14.5,
        weight="800",
        fill="#4C1D95",
        anchor="middle",
    )
    c.text(
        430,
        422,
        "82 张开放许可高清实拍地标 + 10 幅手绘地理图解 + 实时世界时钟 + A4 环球护照打印",
        size=12.5,
        fill=INK,
        anchor="middle",
    )
    c.footer("献给想想妈妈和想想 · 世界很大，我们牵着手一步一步慢慢看")
    return c


def fig_01_day_night() -> AtlasCanvas:
    c = AtlasCanvas(
        "01-earth-day-night",
        860,
        460,
        "为什么地球这边吃早饭，那边正在睡大觉？",
        "地球像一颗陀螺每天自转一圈，面朝太阳是白天，背对太阳是黑夜",
    )
    c.raw(
        '<circle cx="135" cy="240" r="68" fill="#FDE047" stroke="#D97706" stroke-width="4"/>'
    )
    for ang_y in (180, 215, 250, 285):
        c.raw(
            f'<line x1="215" y1="{ang_y}" x2="320" y2="{ang_y}" stroke="#F59E0B" stroke-width="3" stroke-dasharray="8,6"/>'
        )
    c.text(135, 245, "☀️ 太阳", size=16, weight="800", fill="#92400E", anchor="middle")
    # Earth half day / half night
    c.raw(
        '<circle cx="490" cy="240" r="115" fill="#1E293B" stroke="#0F172A" stroke-width="4"/>'
    )
    c.raw('<path d="M490,125 A115,115 0 0,0 490,355 Z" fill="#38BDF8"/>')
    c.raw(
        '<path d="M420,185 Q455,165 480,195 Q470,245 430,235 Z" fill="#86EFAC" stroke="#15803D" stroke-width="2"/>'
    )
    c.text(
        432,
        275,
        "白天（北京 10:00）",
        size=12,
        weight="800",
        fill="#0C4A6E",
        anchor="middle",
    )
    c.text(
        550,
        225,
        "黑夜（纽约 21:00）",
        size=12,
        weight="800",
        fill="#FDE68A",
        anchor="middle",
    )
    c.card(635, 130, 195, 220, tone="amber")
    c.text(
        732,
        165,
        "小手电筒小实验",
        size=14,
        weight="800",
        fill="#78350F",
        anchor="middle",
    )
    c.text(650, 200, "1. 找一颗橘子当地球", size=12.5)
    c.text(650, 232, "2. 贴两张小贴纸代表", size=12.5)
    c.text(650, 256, "   北京和纽约", size=12.5)
    c.text(650, 290, "3. 关灯用手电照橘子", size=12.5)
    c.text(650, 322, "4. 慢慢转动看白天黑夜", size=12.5)
    c.footer("地球每 24 小时自西向东转完一整圈，所以全球划分出 24 个时区")
    return c


def fig_02_transport_ruler() -> AtlasCanvas:
    c = AtlasCanvas(
        "02-transport-time-ruler",
        860,
        460,
        "从北京出发去旅行：走着、坐高铁、坐飞机有多快？",
        "同样 1,200 公里（北京 → 上海），不同交通工具的神奇速度比拼",
    )
    rows = [
        (118, "🚶 步行散步", "约 4 km/h", 90, "约 300 小时（走一个月！）", "coral"),
        (196, "🚗 家庭自驾", "约 100 km/h", 260, "约 12 小时（睡一觉还不够）", "amber"),
        (
            274,
            "🚄 复兴号高铁",
            "约 350 km/h",
            520,
            "约 4.5 小时（看完两本绘本就到！）",
            "green",
        ),
        (
            352,
            "✈️ 民航大客机",
            "约 850 km/h",
            720,
            "约 2 小时（刚吃完小点心就降落！）",
            "blue",
        ),
    ]
    for y, label, spd, bar_w, note, tone in rows:
        bg, bd, fg = TONES[tone]
        c.text(36, y + 18, f"{label}（{spd}）", size=13, weight="800", fill=fg)
        c.raw(
            f'<rect x="36" y="{y + 28}" width="{bar_w}" height="24" rx="12" fill="{bg}" stroke="{bd}" stroke-width="2"/>'
        )
        c.text(46, y + 45, note, size=11.5, weight="700", fill=fg)
    c.footer("近郊散步坐地铁，跨省看海坐高铁，飞越太平洋与七大洲坐大客机")
    return c


def fig_03_china_regions() -> AtlasCanvas:
    c = AtlasCanvas(
        "03-china-regions-map",
        860,
        490,
        "中国 34 个省级行政区 · 七大地理片区一图记清",
        "像一只昂首迎着太阳的大雄鸡，34 块拼图各有风景与拿手美食",
    )
    boxes = [
        (
            36,
            98,
            250,
            112,
            "华北（5）",
            "京 · 津 · 冀 · 晋 · 内蒙古",
            "长城故宫 · 大草原",
            "coral",
        ),
        (
            305,
            98,
            250,
            112,
            "东北（3）",
            "辽 · 吉 · 黑",
            "冰雪城堡 · 长白山天池",
            "blue",
        ),
        (
            574,
            98,
            250,
            112,
            "西北（5）",
            "陕 · 甘 · 青 · 宁 · 新",
            "兵马俑 · 月牙泉 · 天山",
            "amber",
        ),
        (
            36,
            232,
            250,
            112,
            "华东（8）",
            "沪·苏·浙·皖·闽·赣·鲁·台",
            "西湖园林 · 黄山 · 日月潭",
            "green",
        ),
        (
            305,
            232,
            250,
            112,
            "华中（3）",
            "豫 · 鄂 · 湘",
            "甲骨文 · 黄鹤楼 · 张家界",
            "purple",
        ),
        (
            574,
            232,
            250,
            112,
            "西南（5）",
            "渝 · 川 · 贵 · 云 · 藏",
            "大熊猫 · 亚洲象 · 珠峰",
            "coral",
        ),
        (
            190,
            362,
            480,
            88,
            "华南（5）：粤 · 桂 · 琼 · 港 · 澳",
            "桂林山水 · 广州早茶 · 三亚椰林 · 维港叮叮车 · 大三巴",
            "四季温暖花开不断，冬天也能去海边踩沙滩！",
            "blue",
        ),
    ]
    for x, y, w, h, t, s1, s2, tone in boxes:
        c.card(x, y, w, h, tone=tone)
        c.text(x + 16, y + 30, t, size=14, weight="800", fill=TONES[tone][2])
        c.text(x + 16, y + 56, s1, size=12, fill=INK)
        c.text(x + 16, y + 80, s2, size=11.5, fill=MUTED)
    c.footer(
        "5 + 3 + 5 + 8 + 3 + 5 + 5 = 34 个省级行政区（23 省 + 5 自治区 + 4 直辖市 + 2 特别行政区）"
    )
    return c


def fig_04_world_continents() -> AtlasCanvas:
    c = AtlasCanvas(
        "04-world-continents-oceans",
        860,
        490,
        "地球的七大洲与四大洋",
        "地球表面约 71% 是蓝色海洋，29% 是七块大大的陆地拼图",
    )
    c.raw(
        '<rect x="30" y="84" width="800" height="360" rx="18" fill="url(#oceanWash)" stroke="#38BDF8" stroke-width="1.8"/>'
    )
    blobs = [
        (165, 175, 108, 52, "北美洲", "枫叶 · 大峡谷", "#BBF7D0", "#15803D"),
        (235, 315, 76, 62, "南美洲", "亚马孙 · 羊驼", "#DCFCE7", "#166534"),
        (430, 155, 74, 42, "欧洲", "古堡 · 极光", "#FEF3C7", "#B45309"),
        (450, 285, 84, 62, "非洲", "金字塔 · 草原", "#FFEDD5", "#C2410C"),
        (645, 180, 128, 62, "亚洲（最大）", "中国 · 珠峰", "#FCE7F3", "#BE185D"),
        (715, 330, 74, 42, "大洋洲", "袋鼠 · 珊瑚礁", "#E0E7FF", "#4338CA"),
        (430, 412, 230, 24, "南极洲（冰雪大陆 · 帝企鹅）", "", "#FFFFFF", "#0284C7"),
    ]
    for cx, cy, rx, ry, name, sub, fill, stroke in blobs:
        c.raw(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="2.2"/>'
        )
        c.text(
            cx,
            cy + (4 if not sub else -3),
            name,
            size=13,
            weight="800",
            fill=stroke,
            anchor="middle",
        )
        if sub:
            c.text(cx, cy + 16, sub, size=10.8, fill=INK, anchor="middle")
    # Four oceans labels
    c.pill(88, 285, "太平洋", tone="blue", size=11)
    c.pill(335, 235, "大西洋", tone="blue", size=11)
    c.pill(585, 325, "印度洋", tone="blue", size=11)
    c.pill(430, 102, "北冰洋（北极熊）", tone="blue", size=11)
    c.footer("七大洲口诀：亚非北南美，南极欧大洋；四大洋：太平洋最大，北冰洋最小最冷")
    return c


def fig_05_animal_homelands() -> AtlasCanvas:
    c = AtlasCanvas(
        "05-animal-homelands",
        860,
        480,
        "地球动物老家大分布（联动《自然万物大百科》）",
        "每种神奇动物都有自己最舒服的家乡气候，千万别把企鹅和北极熊搞混啦！",
    )
    items = [
        (
            36,
            98,
            "🐼 中国四川·秦岭",
            "大熊猫 · 小熊猫 · 金丝猴",
            "湿润高山竹林",
            "green",
        ),
        (
            308,
            98,
            "🦒 非洲东非大草原",
            "长颈鹿 · 狮子 · 斑马 · 猎豹",
            "辽阔热带草原",
            "amber",
        ),
        (
            580,
            98,
            "🦘 澳大利亚大陆",
            "袋鼠 · 考拉 · 大堡礁珊瑚",
            "独立孤岛演化",
            "coral",
        ),
        (36, 238, "🐻‍❄️ 北冰洋浮冰", "北极熊 · 白鲸 · 驯鹿", "地球最北端冰海", "blue"),
        (
            308,
            238,
            "🐧 南极冰雪大陆",
            "帝企鹅 · 蓝鲸 · 虎鲸",
            "地球最南端冰原",
            "purple",
        ),
        (
            580,
            238,
            "🦜 南美亚马孙雨林",
            "金刚鹦鹉 · 树懒 · 羊驼",
            "赤道雨林与高山",
            "green",
        ),
    ]
    for x, y, title, animals, env, tone in items:
        c.card(x, y, 244, 118, tone=tone)
        c.text(x + 16, y + 32, title, size=14, weight="800", fill=TONES[tone][2])
        c.text(x + 16, y + 64, animals, size=12.5, fill=INK)
        c.text(x + 16, y + 92, f"家园：{env}", size=11.5, fill=MUTED)
    c.card(36, 378, 788, 62, tone="amber")
    c.text(
        430,
        414,
        "经典防错口诀：北极熊住北极，帝企鹅住南极，它俩隔着一整个地球不见面！",
        size=13.5,
        weight="800",
        fill="#78350F",
        anchor="middle",
    )
    c.footer("在游乐场点进任意目的地，即可查看它与《想想的自然万物大百科》的动物联动")
    return c


def fig_06_world_foods() -> AtlasCanvas:
    c = AtlasCanvas(
        "06-world-foods-table",
        860,
        470,
        "环游世界小朋友的美味餐桌",
        "不同气候种出不同农作物，于是诞生了丰富多彩的世界美食文化",
    )
    rows = [
        (
            36,
            98,
            "🥢 东亚稻米与面食",
            "北京烤鸭 · 江南小笼包 · 兰州拉面 · 日本寿司",
            "coral",
        ),
        (
            444,
            98,
            "🍕 欧洲小麦与奶酪",
            "意大利披萨意面 · 法国牛角包 · 瑞士巧克力",
            "amber",
        ),
        (
            36,
            224,
            "🌮 美洲玉米与可可",
            "墨西哥玉米卷 · 加拿大枫糖松饼 · 秘鲁彩色土豆",
            "green",
        ),
        (
            444,
            224,
            "🥥 热带海岛与沙漠",
            "海南鲜椰子 · 泰国芒果糯米饭 · 阿拉伯甜椰枣",
            "blue",
        ),
    ]
    for x, y, t, s, tone in rows:
        c.card(x, y, 380, 102, tone=tone)
        c.text(x + 20, y + 38, t, size=15, weight="800", fill=TONES[tone][2])
        c.text(x + 20, y + 72, s, size=12.5, fill=INK)
    c.card(36, 350, 788, 74, tone="purple")
    c.text(
        430,
        382,
        "餐桌上的地理课：土豆老家在秘鲁、玉米番茄老家在墨西哥、水稻老家在中国长江流域！",
        size=13,
        weight="700",
        fill="#4C1D95",
        anchor="middle",
    )
    c.text(
        430,
        408,
        "尊重每种饮食习惯，尝试新食物时先小口尝一尝，注意避开坚果等过敏原",
        size=11.8,
        fill=MUTED,
        anchor="middle",
    )
    c.footer("吃饭不只是填饱肚子，也是足不出户品尝世界风土的小旅行")
    return c


def fig_07_greetings() -> AtlasCanvas:
    c = AtlasCanvas(
        "07-world-greetings-ring",
        860,
        480,
        "用 12 种语言向世界微笑说「你好」",
        "微笑是全人类通用的语言，再加上一句当地问候，走到哪都能交到好朋友",
    )
    greets = [
        ("中国·普通话", "你好 (Nǐ hǎo)", "coral"),
        ("中国·西藏", "扎西德勒", "amber"),
        ("中国·粤语", "雷猴 (Néih hóu)", "coral"),
        ("英语国家", "Hello!", "blue"),
        ("法国", "Bonjour (邦儒)", "purple"),
        ("西班牙/拉美", "¡Hola! (欧拉)", "amber"),
        ("日本", "Konnichiwa (空尼奇瓦)", "green"),
        ("韩国", "Annyeong (安宁)", "blue"),
        ("泰国", "Sawasdee (萨瓦迪卡)", "green"),
        ("肯尼亚", "Jambo (江波)", "amber"),
        ("新西兰毛利", "Kia ora (奇亚奥拉)", "blue"),
        ("斐济", "Bula (布拉)", "purple"),
    ]
    for idx, (place, word, tone) in enumerate(greets):
        col = idx % 3
        row = idx // 3
        x = 36 + col * 270
        y = 94 + row * 86
        c.card(x, y, 248, 70, tone=tone, rx=12)
        c.text(x + 16, y + 28, place, size=12, weight="700", fill=MUTED)
        c.text(x + 16, y + 52, word, size=14, weight="800", fill=TONES[tone][2])
    c.footer("打开游乐场「💬 世界你好发音墙」，点一下就能听慢速语音跟读！")
    return c


def fig_08_climate_clothes() -> AtlasCanvas:
    c = AtlasCanvas(
        "08-polar-to-equator",
        860,
        470,
        "从赤道雨林到两极冰原：行李箱该装什么衣服？",
        "太阳直射赤道最热，越靠近南北两极太阳越斜，气候就会越来越冷",
    )
    zones = [
        (
            36,
            98,
            "🌴 热带（赤道附近）",
            "新加坡 · 海南 · 肯尼亚",
            "全年像夏天，常有午后阵雨",
            "短袖 · 遮阳帽 · 防晒霜 · 小雨伞",
            "coral",
        ),
        (
            308,
            98,
            "🌸 温带（四季分明）",
            "北京 · 杭州 · 巴黎 · 东京",
            "春夏秋冬轮流值班最舒服",
            "按季节分层穿衣 · 轻便运动鞋",
            "green",
        ),
        (
            580,
            98,
            "❄️ 寒带与高海拔",
            "黑龙江冬 · 冰岛 · 瑞士雪山 · 南极",
            "白雪皑皑、冷风呼呼吹",
            "洋葱分层保暖 · 羽绒服 · 手套墨镜",
            "blue",
        ),
    ]
    for x, y, t, ex, desc, wear, tone in zones:
        c.card(x, y, 244, 244, tone=tone)
        c.text(x + 16, y + 34, t, size=14.5, weight="800", fill=TONES[tone][2])
        c.text(x + 16, y + 66, f"代表：{ex}", size=11.8, fill=MUTED)
        c.text(x + 16, y + 106, desc, size=12.5, fill=INK)
        c.text(
            x + 16,
            y + 152,
            "想想行李箱：",
            size=12.5,
            weight="800",
            fill=TONES[tone][2],
        )
        c.text(x + 16, y + 182, wear, size=12, fill=INK)
    c.card(36, 366, 788, 62, tone="amber")
    c.text(
        430,
        402,
        "反季节冷知识：当北京 12 月穿羽绒服时，南半球的澳大利亚和南非正穿着短袖吃冰激凌！",
        size=13,
        weight="800",
        fill="#78350F",
        anchor="middle",
    )
    c.footer("出门前让想想自己看天气预报收拾小书包，是超棒的独立能力练习")
    return c


def fig_09_travel_safety() -> AtlasCanvas:
    c = AtlasCanvas(
        "09-travel-safety-checklist",
        860,
        480,
        "3–6 岁小探险家出门旅行安全与文明守则",
        "玩得开心更要平平安安，这 6 条小约定出发前一起念一遍",
    )
    rules = [
        (
            36,
            98,
            "1. 牵紧手 + 认制服",
            "车站景区人多不松手；万一走散停在原地，只找穿制服的工作人员或带小孩的妈妈求助。",
            "coral",
        ),
        (
            444,
            98,
            "2. 记住爸妈电话",
            "3 岁戴防走失手环，4–6 岁用儿歌节奏背熟爸爸或妈妈的手机号与家庭城市名。",
            "blue",
        ),
        (
            36,
            206,
            "3. 车船安全带",
            "坐车全程用儿童安全座椅，乘船必穿合身救生衣，高铁站台绝不踩越黄色安全线。",
            "amber",
        ),
        (
            444,
            206,
            "4. 饮食与过敏",
            "出门只喝密封瓶装水或温开水，尝陌生特色小吃先确认不含花生/海鲜等过敏原。",
            "green",
        ),
        (
            36,
            314,
            "5. 文明看世界",
            "在博物馆轻声说话不开闪光灯，不刻画古迹，不乱丢垃圾，对不同文化保持礼貌好奇。",
            "purple",
        ),
        (
            444,
            314,
            "6. 尊重自然",
            "不踩踏珊瑚、不投喂野生动物、不采摘野外不认识的蘑菇浆果，只带走照片和回忆。",
            "green",
        ),
    ]
    for x, y, t, desc, tone in rules:
        c.card(x, y, 380, 92, tone=tone)
        c.text(x + 16, y + 30, t, size=14, weight="800", fill=TONES[tone][2])
        c.text(x + 16, y + 56, desc[:28], size=11.8, fill=INK)
        if len(desc) > 28:
            c.text(x + 16, y + 76, desc[28:], size=11.8, fill=INK)
    c.footer("带着尊重与安全感出发，世界就会用最温柔的样子拥抱想想")
    return c


BUILDERS = [
    ("00-atlas-overview.svg", fig_00_overview),
    ("01-earth-day-night.svg", fig_01_day_night),
    ("02-transport-time-ruler.svg", fig_02_transport_ruler),
    ("03-china-regions-map.svg", fig_03_china_regions),
    ("04-world-continents-oceans.svg", fig_04_world_continents),
    ("05-animal-homelands.svg", fig_05_animal_homelands),
    ("06-world-foods-table.svg", fig_06_world_foods),
    ("07-world-greetings-ring.svg", fig_07_greetings),
    ("08-polar-to-equator.svg", fig_08_climate_clothes),
    ("09-travel-safety-checklist.svg", fig_09_travel_safety),
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    SVG_DIR.mkdir(parents=True, exist_ok=True)
    all_errs: list[str] = []
    stale: list[str] = []
    for fname, fn in BUILDERS:
        canvas = fn()
        all_errs.extend(canvas.lint())
        svg = canvas.to_svg()
        dest = SVG_DIR / fname
        if args.check:
            if not dest.exists() or dest.read_text(encoding="utf-8") != svg:
                stale.append(fname)
        else:
            dest.write_text(svg, encoding="utf-8")

    if all_errs:
        for e in all_errs:
            print("SVG LINT FAIL:", e, file=sys.stderr)
        return 1
    if stale:
        print("SVG STALE:", ", ".join(stale), file=sys.stderr)
        return 1
    print(f"OK: {len(BUILDERS)} atlas storybook SVGs verified with 0 lint issues.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
