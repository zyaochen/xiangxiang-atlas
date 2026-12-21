#!/usr/bin/env python3
"""Sync shared 想想 family reader-foundation files (xx-reader.css, xx-reader.js,
playground eye-care CSS block & per-book manifest) into this repo.

Fetch order:
  1. If `tools/xx-reader-sources.json` records a local source repo path, copy from there.
  2. Fallback: no-op (files already committed; --check compares on-disk state).

Usage:
  python3 tools/fetch_xx_reader.py          # copy missing/stale files into place
  python3 tools/fetch_xx_reader.py --check  # CI drift check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = ROOT / "tools" / "xx-reader-sources.json"


def load_cfg() -> dict:
    if not CFG_PATH.exists():
        return {"sources": {}, "files": []}
    return json.loads(CFG_PATH.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cfg = load_cfg()
    files = cfg.get("files", [])
    sources = {k: Path(v).expanduser() for k, v in cfg.get("sources", {}).items()}

    stale: list[str] = []
    copied = 0
    for rel in files:
        target = ROOT / rel
        # Try candidate source files (same relative path under each source repo)
        candidates = [base / rel for base in sources.values() if (base / rel).exists()]
        if not candidates:
            # Nothing to sync from; treat as locally-owned baseline
            if not target.exists():
                stale.append(f"{rel} (no source and not committed)")
            continue
        src = candidates[0]
        data = src.read_bytes()
        if args.check:
            if not target.exists() or target.read_bytes() != data:
                stale.append(rel)
        else:
            if not target.exists() or target.read_bytes() != data:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                copied += 1

    if stale:
        print(
            "fetch_xx_reader --check FAILED. Stale:", ", ".join(stale), file=sys.stderr
        )
        print("  → run `python3 tools/fetch_xx_reader.py` to update.", file=sys.stderr)
        return 1
    if args.check:
        print(f"fetch_xx_reader: OK ({len(files)} shared reader files verified).")
        return 0
    print(f"fetch_xx_reader: synced {copied} of {len(files)} shared reader files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
