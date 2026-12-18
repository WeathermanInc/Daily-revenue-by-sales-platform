#!/usr/bin/env python3
"""Exit 0 when yesterday ET already has a complete archive (backup cron should skip).

Completeness requires:
  1) Amazon revenue > 0 in data/daily_archive.json (Sellerboard not stale), AND
  2) A dated Shopify Ad Spend value in data/shopify_ad_spend.json (Triple Whale succeeded).

A primary run that missed Sellerboard or Triple Whale defers its email and must
NOT suppress the catch-up cron slots.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]


def _shopify_ad_spend_for_day(target: str) -> tuple[float | None, bool]:
    spend_path = ROOT / "data" / "shopify_ad_spend.json"
    if not spend_path.exists():
        return None, False
    try:
        payload = json.loads(spend_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None, False
    if not isinstance(payload, dict) or target not in payload:
        return None, False
    raw = payload.get(target)
    if raw is None:
        return None, False
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None, False
    return val, val >= 0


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
    shopify_spend, shopify_spend_ok = _shopify_ad_spend_for_day(target)
    print(
        f"backup_check target={target} total_revenue={total} "
        f"amazon_revenue={amazon_rev} amazon_ok={amazon_ok} "
        f"shopify_spend={shopify_spend} shopify_spend_ok={shopify_spend_ok}"
    )
    return 0 if total > 0 and amazon_ok and shopify_spend_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
