#!/usr/bin/env python3
"""Pipeline step 1 — fetch the source cutoff workbook.

Downloads the official JEE 2025 cutoffs from the OpenNLP repository so the
dataset can be refreshed reproducibly. Run:  python scripts/fetch_data.py
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

SOURCE = ("https://github.com/atmabodha/OpenNLP/raw/main/"
          "IIT-JEE/JEE_2025_Cutoffs.xlsx")
DEST = Path(__file__).resolve().parent.parent / "data" / "JEE_2025_Cutoffs.xlsx"


def main() -> int:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    print(f"→ downloading {SOURCE}")
    try:
        urllib.request.urlretrieve(SOURCE, DEST)
    except Exception as e:  # noqa: BLE001
        print(f"!! download failed: {e}", file=sys.stderr)
        return 1
    size = DEST.stat().st_size
    print(f"✓ saved {DEST} ({size:,} bytes)")
    # quick sanity parse
    from openpyxl import load_workbook
    wb = load_workbook(DEST, read_only=True)
    ws = wb["Sheet1"]
    rows = sum(1 for _ in ws.iter_rows(min_row=2))
    print(f"✓ parsed {rows} cutoff rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
