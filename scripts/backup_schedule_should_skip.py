#!/usr/bin/env python3
"""Exit 0 when yesterday ET already has a complete archive (backup cron should skip).

Completeness requires Amazon revenue > 0. A primary run that only captured
Shopify/Walmart while Sellerboard lagged must NOT suppress the backup email.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    et = ZoneInfo("America/New_York")
    target = (datetime.now(et).date() - timedelta(days=1)).isoformat()
    path = ROOT / "data" / "daily_archive.json"
    days: dict = {}
    if path.exists():
        payload = json.loads(path.read_text(encoding="utf-8"))
        days = payload.get("days", payload) if isinstance(payload, dict) else {}
    row = days.get(target) or {}
    total = float(row.get("total_revenue") or 0)
    amazon = (row.get("platforms") or {}).get("amazon") or {}
    amazon_rev = float(amazon.get("revenue") or 0)
    amazon_ok = bool(amazon.get("available", True)) and amazon_rev > 0
    print(
        f"backup_check target={target} total_revenue={total} "
        f"amazon_revenue={amazon_rev} amazon_ok={amazon_ok}"
    )
    return 0 if total > 0 and amazon_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
