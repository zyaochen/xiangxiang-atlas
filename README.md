# 想想的世界地图与中国游历馆

[![六馆首页](https://img.shields.io/badge/🏠-六馆首页-f5d8b5?style=flat-square)](https://zyaochen.github.io/xiangxiang/)

> 献给**想想妈妈**和**想想**的 3–6 岁地理与人文游历绘本馆：完整走遍**中国 34 个省级行政区** + **七大洲 48 个世界精选国家与自然奇观**，配齐 **82 张本地开放许可高清实拍地标 WebP 照片** + **10 幅水彩暖纸手绘地理科普 SVG**，以及可点亮家庭旅行足迹、查看实时地球昼夜、跟读 20+ 种语言问候、一键离线下载的 **[想想的世界地图 PWA 游乐场]**。

- **在线电子书（推荐收藏在手机 / iPad 随时翻阅）**：<https://zyaochen.github.io/xiangxiang-atlas/>
- **想想的世界地图游乐场（点亮足迹 · 实时地球时钟 · 世界你好发音墙 · 看照片猜地名 · 环球护照打印 · 一键离线包）**：<https://zyaochen.github.io/xiangxiang-atlas/playground/>
- **从总览开始翻阅**：[`book/README.md`](book/README.md) ｜ **结构化数据**：[`data/places.json`](data/places.json) ｜ **图片署名清单**：[`CREDITS.md`](CREDITS.md)
- **姐妹馆**：🌿 [想想的自然万物大百科](https://zyaochen.github.io/xiangxiang-encyclopedia/) ｜ 🎠 [想想的 3–6 岁成长手账](https://zyaochen.github.io/xiangxiang-3to6/) ｜ 🎨 [名画古典乐手作馆](https://zyaochen.github.io/xiangxiang-art-music/) ｜ 🏙️ [城市生活社会馆](https://zyaochen.github.io/xiangxiang-city-life/) ｜ 🏮 [中国文化时间长河馆](https://zyaochen.github.io/xiangxiang-culture-time/)

![想想的世界地图与中国游历馆全景路线](book/assets/svg/00-atlas-overview.svg)

## 这套游历馆里有什么

1. **三大分卷 + 指南与地球课（`ATLS-01` ~ `11`，共 12 篇 · 82 处目的地）**：
   - 卷零 `ATLS-01 · 11` 家庭环球启蒙与安全旅行指南：地球自转昼夜时差、交通速度尺、6 条防走失安全守则与世界时钟玩法
   - 卷一 `ATLS-02~05` **走遍中国 34 省**（华北东北 / 华东 / 华中华南 / 西南西北）
   - 卷二 `ATLS-06~10` **飞跃七大洲 48 国**（亚洲邻国 / 欧洲童话 / 非洲草原 / 美洲 / 大洋洲与南北两极）
2. **每一处目的地都配齐六件宝**：
   - **开放许可高清实拍地标照片**（故宫长城、大熊猫竹林、马赛马拉、埃菲尔铁塔、帝企鹅冰原，约 2.8 MB 无外链裂图）
   - **3 岁指着看 / 4 岁为什么 / 5–6 岁小科学家** 三层渐进口播
   - **当地特色美食 + 当地话问候语**（可一键慢速语音跟读）
   - **从北京的距离 + 此刻当地是白天还是黑夜**
   - **联动《想想的自然万物大百科》动物原产地**
   - **安全与文明旅行提醒 + 亲子小问答**
3. **可点亮足迹的「想想的世界地图游乐场」**：
   - **旅行足迹地图**：中国 34 省 / 世界七大洲点亮印章并贴上想想当天照片（纯本机 IndexedDB + 完整 JSON 备份恢复）
   - **此刻地球昼夜小钟**：实时看懂为什么北京吃晚饭时纽约还没天亮、澳大利亚已经第二天早晨
   - **今晚 3 分钟环球游 + 看照片猜地名 + A4 环球护照 / 寻宝 Bingo / 地标闪卡打印**
   - 全套无波点暖纸/暖杏护眼/柔和暗夜三色温 + 三档字号 + 15 分钟护眼提醒

## 使用边界与隐私说明

- 本书用于家庭地理与人文启蒙、亲子共读与规划家庭旅行，不替代专业地理教材；海拔 3,000 米以上的高原与极地行程，3–6 岁低龄儿童请严格遵医嘱评估，本馆已在相关词条内明确提示先在绘本里云游。
- 想想去过哪些地方、贴了哪张照片、记录了哪句童言全部只存自家本机浏览器（`localStorage` 与 `IndexedDB`），支持连同照片一键导出 / 恢复 JSON 备份，绝不上传任何服务器。

## 本地预览与校验

```bash
pip install -r docs-site/requirements.txt
python3 tools/seed_places.py              # 重建 82 处目的地 SSOT（一般无需重跑）
uv run --with pillow python3 tools/fetch_media.py   # 重新抓取 82 张开放许可 WebP
python3 tools/build_figures.py            # 重建 10 幅手绘地理 SVG
python3 tools/sync_data.py                # 同步 12 篇 book/*.md 与 playground/data.js
mkdocs serve                              # 本地预览 “电子书 + 游乐场”

# 与 GitHub Actions 完全一致的全量门禁：
ruff check tools docs-site && ruff format --check tools docs-site
python -m unittest discover -s tools && python -m unittest discover -s docs-site
node --check playground/data.js && node --check playground/app.js && node --check playground/sw.js
python tools/build_figures.py --check
python tools/fetch_media.py --check
python tools/fetch_xx_reader.py --check   # 校验与主馆共享的 xx-reader.css 零漂移
python tools/sync_data.py --check
python tools/check_book.py --all
```

## License

正文与手绘 SVG 配图采用 [MIT License](LICENSE)；82 张实拍照片版权归原作者所有，逐条作者与开放许可协议清单见 [`CREDITS.md`](CREDITS.md)。
