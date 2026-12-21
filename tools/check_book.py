#!/usr/bin/env python3
"""Integrity & privacy checks for 《想想的世界地图与中国游历馆》."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK_DIR = ROOT / "book"
DATA_DIR = ROOT / "data"

IMG_RE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
FORBIDDEN_PATTERNS = (
    re.compile(r"byted\.org|bytedance\.net", re.IGNORECASE),
    re.compile(r"/Users/[a-zA-Z0-9._-]+/"),
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true")
    parser.parse_args()

    errs: list[str] = []
    places = json.loads((DATA_DIR / "places.json").read_text(encoding="utf-8"))
    if len(places) != 82:
        errs.append(f"Expected 82 places, got {len(places)}")
    china = [p for p in places if p["scope"] == "china"]
    world = [p for p in places if p["scope"] == "world"]
    if len(china) != 34:
        errs.append(f"Expected 34 China provinces, got {len(china)}")
    if len(world) != 48:
        errs.append(f"Expected 48 world destinations, got {len(world)}")

    md_files = sorted(BOOK_DIR.glob("*.md"))
    if len(md_files) != 12:
        errs.append(f"Expected 12 markdown files in book/, got {len(md_files)}")

    for md in md_files:
        txt = md.read_text(encoding="utf-8")
        for m in IMG_RE.finditer(txt):
            target = m.group(1)
            if target.startswith(("http://", "https://")):
                errs.append(f"{md.name}: external image URL forbidden: {target}")
            elif not (md.parent / target).exists():
                errs.append(f"{md.name}: broken image ref: {target}")
        for pat in FORBIDDEN_PATTERNS:
            if pat.search(txt):
                errs.append(f"{md.name}: forbidden internal pattern matched")

    if errs:
        for e in errs:
            print("CHECK FAIL:", e, file=sys.stderr)
        return 1
    print(
        f"OK: all {len(md_files)} chapters, {len(places)} places (34 China + 48 World), images, and privacy checks passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
