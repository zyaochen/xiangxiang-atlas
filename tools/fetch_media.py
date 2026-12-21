#!/usr/bin/env python3
"""Fetch verified open-licensed Wikimedia Commons photos for all 82 places in data/places.json.

Every image is:
  1. Checked for open license (CC0 / Public Domain / CC BY / CC BY-SA / FAL / GFDL).
  2. Center-cropped and saved locally as crisp 480x360 WebP under book/assets/photos/<id>.webp.
  3. Recorded with author, license, source URL, and SHA-256 in data/media_manifest.json + CREDITS.md.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLACES_PATH = ROOT / "data" / "places.json"
MANIFEST_PATH = ROOT / "data" / "media_manifest.json"
PHOTOS_DIR = ROOT / "book" / "assets" / "photos"
CREDITS_PATH = ROOT / "CREDITS.md"

USER_AGENT = "XiangxiangAtlas/1.0 (https://github.com/zyaochen/xiangxiang-atlas; family kids book)"

ALLOWED_LICENSES = (
    r"^cc0",
    r"^public domain",
    r"^pd\b",
    r"^pd-",
    r"^cc[\s-]by(\s|$|-)",
    r"^cc[\s-]by[\s-]sa",
    r"^fal\b",
    r"^gfdl\b",
    r"^no restrictions",
)

NET_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    OSError,
    json.JSONDecodeError,
    ValueError,
    RuntimeError,
)


def clean_html(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def is_open_license(short_name: str, usage_terms: str = "") -> bool:
    for raw in (short_name, usage_terms):
        val = raw.strip().lower()
        if not val:
            continue
        if "non-commercial" in val or "nc" in re.split(r"[\s\-_/]+", val):
            return False
        if "no-derivatives" in val or "nd" in re.split(r"[\s\-_/]+", val):
            return False
        if any(re.search(pat, val) for pat in ALLOWED_LICENSES):
            return True
    return False


def api_get_json(url: str, retries: int = 4) -> dict:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except NET_ERRORS as exc:
            last_err = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"API GET failed: {last_err}")


def fetch_bytes(url: str, retries: int = 3) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=25) as resp:
                return resp.read()
        except NET_ERRORS as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Download failed: {last_err}")


def query_file_info(file_title: str) -> dict | None:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "titles": file_title,
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": "640",
            "format": "json",
            "redirects": "1",
        }
    )
    data = api_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    for page in data.get("query", {}).get("pages", {}).values():
        infos = page.get("imageinfo")
        if not infos:
            continue
        info = infos[0]
        mime = info.get("mime", "")
        if mime not in ("image/jpeg", "image/png", "image/webp"):
            continue
        w = int(info.get("width", 0) or 0)
        h = int(info.get("height", 0) or 0)
        if w < 380 or h < 240:
            continue
        # Prefer landscape/square scenic photos over ultra-tall vertical banners
        if h > w * 1.45:
            continue
        meta = info.get("extmetadata", {})
        lic = clean_html(meta.get("LicenseShortName", {}).get("value", ""))
        terms = clean_html(meta.get("UsageTerms", {}).get("value", ""))
        if not is_open_license(lic, terms):
            continue
        artist = (
            clean_html(meta.get("Artist", {}).get("value", ""))
            or "Wikimedia Commons contributor"
        )
        if len(artist) > 120:
            artist = artist[:117] + "..."
        return {
            "file_title": page.get("title", file_title),
            "download_url": info.get("thumburl") or info.get("url"),
            "source_url": info.get("descriptionurl")
            or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(file_title)}",
            "license": lic or terms,
            "author": artist,
        }
    return None


FALLBACK_QUERIES: dict[str, list[str]] = {
    "neimenggu": ["Inner Mongolia grassland", "Hulunbuir", "Mongolian yurt"],
    "jiangxi": ["Mount Lu Jiangxi", "Jingdezhen porcelain", "Tengwang Pavilion"],
    "shandong": ["Mount Tai Shandong", "Qingdao coast", "Baotu Spring"],
    "germany": ["Neuschwanstein Castle", "Bavaria castle", "Brandenburg Gate"],
    "panama": ["Panama Canal ship", "Miraflores locks", "Panama City skyline"],
    "papua-new-guinea": [
        "Paradisaea raggiana",
        "Papua New Guinea coral reef",
        "Papua New Guinea mountains",
    ],
}


def search_commons_photo(place: dict) -> dict | None:
    queries = [
        place["wiki_query"],
        *FALLBACK_QUERIES.get(place["id"], []),
        f"{place['en']} landmark landscape",
        place["en"],
    ]
    bad_words = (
        "map",
        "flag",
        "coat of arms",
        "logo",
        "emblem",
        "seal",
        "locator",
        "blank",
        "diagram",
        "svg",
        "chart",
    )
    for q in queries:
        params = urllib.parse.urlencode(
            {
                "action": "query",
                "list": "search",
                "srsearch": f"filetype:bitmap {q}",
                "srnamespace": "6",
                "srlimit": "10",
                "format": "json",
            }
        )
        try:
            data = api_get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
        except NET_ERRORS:
            continue
        for hit in data.get("query", {}).get("search", []):
            title = hit.get("title", "")
            low = title.lower()
            if any(b in low for b in bad_words):
                continue
            if not low.endswith((".jpg", ".jpeg", ".png", ".webp")):
                continue
            try:
                cand = query_file_info(title)
            except NET_ERRORS:
                cand = None
            if cand:
                return cand
    return None


def save_webp(raw: bytes, dest: Path) -> tuple[int, str]:
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(raw)) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im = ImageOps.fit(im, (480, 360), method=Image.Resampling.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, format="WEBP", quality=80, method=5)
    data = dest.read_bytes()
    return len(data), hashlib.sha256(data).hexdigest()


def write_credits(places: list[dict], manifest: dict) -> None:
    items = manifest.get("items", {})
    lines = [
        "# 图片版权与开放许可署名清单（CREDITS）",
        "",
        "> 本馆全部 **82 张实拍地标与风景照片** 均取自 Wikimedia Commons 开放许可（CC0 / Public Domain / CC BY / CC BY-SA 等），经本地裁切为 480×360 WebP 打包，无外链裂图，无商业版权风险。",
        "",
        "| 编号 | 目的地 | 英文名 | 许可协议 | 作者 / 来源 | 原图页 |",
        "|---|---|---|---|---|---|",
    ]
    for p in places:
        m = items.get(p["id"], {})
        lic = m.get("license", "Open License")
        author = m.get("author", "Wikimedia Commons").replace("|", "/")
        url = m.get("source_url", "")
        link = f"[Commons]({url})" if url else "—"
        lines.append(
            f"| {p['code']} | {p['name']} | {p['en']} | {lic} | {author} | {link} |"
        )
    lines.append("")
    CREDITS_PATH.write_text("\n".join(lines), encoding="utf-8")


def check_media() -> int:
    places = json.loads(PLACES_PATH.read_text(encoding="utf-8"))
    if not MANIFEST_PATH.exists():
        print("FAIL: missing data/media_manifest.json", file=sys.stderr)
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    items = manifest.get("items", {})
    total_bytes = 0
    for p in places:
        pid = p["id"]
        if pid not in items:
            print(f"FAIL: missing media manifest entry: {pid}", file=sys.stderr)
            return 1
        img = PHOTOS_DIR / f"{pid}.webp"
        if not img.exists():
            print(f"FAIL: missing photo file: {img}", file=sys.stderr)
            return 1
        raw = img.read_bytes()
        total_bytes += len(raw)
        if hashlib.sha256(raw).hexdigest() != items[pid].get("sha256"):
            print(f"FAIL: sha256 mismatch for {pid}", file=sys.stderr)
            return 1
    if not CREDITS_PATH.exists():
        print("FAIL: missing CREDITS.md", file=sys.stderr)
        return 1
    print(
        f"OK: {len(places)}/{len(places)} open-licensed WebP photos verified ({total_bytes / 1048576:.2f} MB total)."
    )
    return 0


def fetch_one(place: dict, existing: dict) -> tuple[str, dict | None, str]:
    pid = place["id"]
    dest = PHOTOS_DIR / f"{pid}.webp"
    if pid in existing and dest.exists():
        return pid, existing[pid], "cached"
    cand = search_commons_photo(place)
    if not cand:
        return pid, None, "NOT FOUND"
    raw = fetch_bytes(cand["download_url"])
    size_b, sha = save_webp(raw, dest)
    rec = {
        "file": f"book/assets/photos/{pid}.webp",
        "source_url": cand["source_url"],
        "license": cand["license"],
        "author": cand["author"],
        "bytes": size_b,
        "sha256": sha,
    }
    return pid, rec, f"ok ({size_b // 1024}KB)"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        return check_media()

    places = json.loads(PLACES_PATH.read_text(encoding="utf-8"))
    manifest = (
        json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if MANIFEST_PATH.exists()
        else {"version": "1.0", "items": {}}
    )
    items = manifest.setdefault("items", {})

    missing = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = {pool.submit(fetch_one, p, items): p for p in places}
        for done, fut in enumerate(as_completed(futs), start=1):
            pid, rec, msg = fut.result()
            print(f"[{done}/{len(places)}] {pid}: {msg}")
            if rec:
                items[pid] = rec
            else:
                missing.append(pid)

    ordered = {p["id"]: items[p["id"]] for p in places if p["id"] in items}
    manifest["items"] = ordered
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_credits(places, manifest)
    if missing:
        print("MISSING PHOTOS:", ", ".join(missing), file=sys.stderr)
        return 1
    return check_media()


if __name__ == "__main__":
    raise SystemExit(main())
