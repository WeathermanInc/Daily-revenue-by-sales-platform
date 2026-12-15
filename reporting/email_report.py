"""HTML email body matching the TripleWhale-style daily revenue layout."""
from __future__ import annotations

from reporting.branding import dated_dashboard_url
from reporting.models import (
    CATEGORY_LABELS,
    CATEGORY_ORDER,
    DailyReport,
    money_str,
    mult_str,
    pct_str,
)


def build_subject(report: DailyReport) -> str:
    return f"Daily revenue by sales platform — {report.report_day.isoformat()}"


def build_email_html(report: DailyReport) -> str:
    day = report.report_day
    try:
        long_date = day.strftime("%A, %B %-d, %Y")
    except ValueError:
        long_date = day.strftime("%A, %B %d, %Y").replace(" 0", " ")

    platform_lines = []
    for platform in report.ordered_platforms():
        if not platform.available:
            reason = (platform.error or "missing credentials or source error").strip()
            if len(reason) > 160:
                reason = reason[:160] + "…"
            value = f"Unavailable ({reason})"
        else:
            value = money_str(platform.revenue)
        platform_lines.append(f"{platform.label}: {value}")

    total = money_str(report.total_revenue())
    platform_block = "<br>\n".join(platform_lines + [f"Total: {total}"])

    category_lines = []
    for key in CATEGORY_ORDER:
        label = CATEGORY_LABELS[key]
        category_lines.append(f"{label}: {report.category_totals.get(key, 0)}")
    category_block = "<br>\n".join(category_lines)

    new_product_lines = []
    for row in report.new_product_rows:
        channel_bits = []
        for platform in report.ordered_platforms():
            units = int(row.units_by_platform.get(platform.key, 0) or 0)
            channel_bits.append(f"{platform.short_label} {units}")
        new_product_lines.append(
            f"{row.label}: {' · '.join(channel_bits)} · Total {row.total_units} "
            f"({money_str(row.total_revenue)})"
        )
    new_product_block = (
        "<br>\n".join(new_product_lines)
        if new_product_lines
        else "No tracked new products configured."
    )

    ads = report.ad_metrics
    cos_unavailable = ads.shopify_blended_cos is None
    spend_unavailable = ads.shopify_ad_spend is None
    ad_block = "<br>\n".join(
        [
            f"Amazon Real ACOS: {pct_str(ads.amazon_real_acos, unavailable=ads.amazon_real_acos is None)}",
            (
                f"Shopify Ad Spend: {money_str(ads.shopify_ad_spend, unavailable=spend_unavailable)}"
            ),
            (
                f"Shopify Direct Blended Cost of Sales: "
                f"{pct_str(ads.shopify_blended_cos, unavailable=cos_unavailable)}"
            ),
            (
                f"Shopify Direct Revenue per Ad Dollar: "
                f"{mult_str(ads.shopify_revenue_per_ad_dollar, unavailable=ads.shopify_revenue_per_ad_dollar is None)}"
            ),
        ]
    )

    button_label = f"Daily Revenue Dashboard {day.strftime('%m-%d-%Y')}"
    # Prefer the report's dated Pages URL; never fall back to a bare /index.html CTA.
    dashboard_url = (report.dashboard_url or "").strip()
    if (
        not dashboard_url
        or dashboard_url.endswith("/index.html")
        or dashboard_url.rstrip("/").endswith("Daily-revenue-by-sales-platform")
    ):
        dashboard_url = dated_dashboard_url(day.isoformat())

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{build_subject(report)}</title>
</head>
<body style="margin:0;padding:0;background:#ffffff;color:#202124;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.5;">
  <div style="max-width:640px;padding:20px 16px;">
    <p style="margin:0 0 16px;">Hi {report.greeting_name},</p>
    <p style="margin:0 0 16px;">Here is yesterday's revenue report for {long_date}.</p>

    <p style="margin:0 0 8px;">{report.revenue_metric} by sales platform</p>
    <p style="margin:0 0 4px;font-size:12px;color:#5f6368;">
      Metric: {report.revenue_metric} (Shopify/Mirakl order total — not Net Product Sales).
      Windows: America/New_York calendar day 00:00:00–23:59:59 ET.
    </p>
    <p style="margin:0 0 16px;">{platform_block}</p>

    <p style="margin:0 0 8px;">Category unit totals</p>
    <p style="margin:0 0 16px;">{category_block}</p>

    <p style="margin:0 0 8px;">New product introductions (units by channel)</p>
    <p style="margin:0 0 16px;">{new_product_block}</p>

    <p style="margin:0 0 16px;">{ad_block}</p>

    <p style="margin:0 0 12px;">Item revenue dashboard attached with the complete table.</p>
    <p style="margin:0;">
      <a href="{dashboard_url}"
         style="display:inline-block;background:#1A73E8;color:#ffffff;text-decoration:none;
                font-family:Arial,Helvetica,sans-serif;font-size:14px;font-weight:bold;
                padding:12px 28px;border-radius:6px;border:1px solid #1A73E8;">
        {button_label}
      </a>
    </p>
  </div>
</body>
</html>"""
