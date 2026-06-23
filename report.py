"""
עיבוד נתוני insights, חישוב מטריקות (ROAS, CPA), השוואת תקופות,
והפקת דוח Markdown + flags של "מה הסוכן היה עושה" (dry-run).
"""

from collections import defaultdict


# ===== חוקים (ניתן לכוונן בקלות) =====
RULES = {
    "min_spend_for_flagging": 100,    # ₪ - מתחת לזה לא מציעים פעולה (אין מספיק דאטה)
    "low_roas_threshold": 1.5,        # ROAS מתחת לזה -> דגל "לשקול השבתה/אופטימיזציה"
    "high_roas_threshold": 4.0,       # ROAS מעל לזה -> דגל "לשקול הגדלת תקציב"
    "high_frequency_threshold": 3.5,  # frequency מעל לזה -> דגל "קריאייטיב מתעייף"
    "budget_increase_pct": 20,        # אחוז הגדלת תקציב מומלץ
}


def _get_action_value(action_list, type_substr="purchase"):
    """שולף ערך מספרי מתוך actions/action_values לפי סוג פעולה (ברירת מחדל: רכישות)"""
    if not action_list:
        return 0.0
    for item in action_list:
        if type_substr in item.get("action_type", ""):
            try:
                return float(item.get("value", 0))
            except (TypeError, ValueError):
                return 0.0
    return 0.0


def parse_insight_row(row: dict) -> dict:
    """ממיר שורת insight גולמית ממטא לדיקט נקי עם המטריקות החשובות"""
    spend = float(row.get("spend", 0) or 0)
    purchases = _get_action_value(row.get("actions"), "purchase")
    purchase_value = _get_action_value(row.get("action_values"), "purchase")
    impressions = int(row.get("impressions", 0) or 0)
    clicks = int(row.get("clicks", 0) or 0)
    frequency = float(row.get("frequency", 0) or 0)

    roas = (purchase_value / spend) if spend > 0 else 0.0
    cpa = (spend / purchases) if purchases > 0 else None
    ctr = float(row.get("ctr", 0) or 0)

    return {
        "campaign_name": row.get("campaign_name", ""),
        "adset_name": row.get("adset_name", ""),
        "ad_name": row.get("ad_name", ""),
        "ad_id": row.get("ad_id", ""),
        "spend": spend,
        "impressions": impressions,
        "clicks": clicks,
        "ctr": ctr,
        "frequency": frequency,
        "purchases": purchases,
        "purchase_value": purchase_value,
        "roas": roas,
        "cpa": cpa,
    }


def parse_all(raw_rows: list[dict]) -> dict:
    """ממיר רשימת שורות גולמיות למיפוי ad_id -> נתונים מעובדים"""
    return {row.get("ad_id", row.get("ad_name", "")): parse_insight_row(row) for row in raw_rows}


def pct_change(current, previous):
    if previous in (None, 0):
        return None
    return ((current - previous) / previous) * 100


def build_flags(current: dict) -> list[dict]:
    """
    בודק כל מודעה מול החוקים ב-RULES ומחזיר רשימת המלצות (dry-run בלבד -
    אף פעולה לא מתבצעת בפועל בשלב הזה).
    """
    flags = []
    for ad_id, data in current.items():
        if data["spend"] < RULES["min_spend_for_flagging"]:
            continue

        if data["roas"] < RULES["low_roas_threshold"]:
            flags.append({
                "ad_name": data["ad_name"],
                "campaign_name": data["campaign_name"],
                "type": "ROAS נמוך",
                "detail": f"ROAS={data['roas']:.2f} עם הוצאה של {data['spend']:.0f}₪",
                "suggestion": "לשקול השבתה / שינוי קריאייטיב / מיקוד מחדש",
            })

        if data["roas"] > RULES["high_roas_threshold"]:
            flags.append({
                "ad_name": data["ad_name"],
                "campaign_name": data["campaign_name"],
                "type": "מודעה מצטיינת",
                "detail": f"ROAS={data['roas']:.2f}",
                "suggestion": f"לשקול הגדלת תקציב ב-{RULES['budget_increase_pct']}%",
            })

        if data["frequency"] > RULES["high_frequency_threshold"]:
            flags.append({
                "ad_name": data["ad_name"],
                "campaign_name": data["campaign_name"],
                "type": "קריאייטיב מתעייף",
                "detail": f"Frequency={data['frequency']:.2f}",
                "suggestion": "לשקול רענון קריאייטיב",
            })

    return flags


def build_report(current: dict, previous: dict, date_range: tuple, prev_date_range: tuple) -> str:
    """בונה דוח Markdown מסכם, מקובץ לפי קמפיין, עם השוואה לתקופה קודמת"""
    lines = []
    lines.append(f"# דוח ביצועים - Meta Ads")
    lines.append(f"תקופה נוכחית: {date_range[0]} עד {date_range[1]}")
    lines.append(f"תקופה קודמת להשוואה: {prev_date_range[0]} עד {prev_date_range[1]}")
    lines.append("")

    # קיבוץ לפי קמפיין
    by_campaign = defaultdict(list)
    for ad_id, data in current.items():
        by_campaign[data["campaign_name"]].append(data)

    total_spend = sum(d["spend"] for d in current.values())
    total_value = sum(d["purchase_value"] for d in current.values())
    total_purchases = sum(d["purchases"] for d in current.values())
    prev_total_spend = sum(d["spend"] for d in previous.values())
    prev_total_value = sum(d["purchase_value"] for d in previous.values())

    overall_roas = (total_value / total_spend) if total_spend > 0 else 0
    prev_overall_roas = (prev_total_value / prev_total_spend) if prev_total_spend > 0 else 0

    lines.append("## סיכום כללי")
    lines.append(f"- הוצאה כוללת: {total_spend:,.0f}₪ (שינוי: {_fmt_pct(pct_change(total_spend, prev_total_spend))})")
    lines.append(f"- ROAS כללי: {overall_roas:.2f} (תקופה קודמת: {prev_overall_roas:.2f})")
    lines.append(f"- סה״כ רכישות: {total_purchases:.0f}")
    lines.append("")

    for campaign_name, ads in by_campaign.items():
        campaign_spend = sum(a["spend"] for a in ads)
        campaign_value = sum(a["purchase_value"] for a in ads)
        campaign_roas = (campaign_value / campaign_spend) if campaign_spend > 0 else 0

        lines.append(f"## {campaign_name}")
        lines.append(f"הוצאה: {campaign_spend:,.0f}₪ | ROAS: {campaign_roas:.2f}")
        lines.append("")
        lines.append("| מודעה | הוצאה | ROAS | CPA | Frequency | CTR |")
        lines.append("|---|---|---|---|---|---|")
        for ad in sorted(ads, key=lambda a: a["spend"], reverse=True):
            cpa_str = f"{ad['cpa']:.1f}₪" if ad["cpa"] else "-"
            lines.append(
                f"| {ad['ad_name']} | {ad['spend']:,.0f}₪ | {ad['roas']:.2f} | "
                f"{cpa_str} | {ad['frequency']:.2f} | {ad['ctr']:.2f}% |"
            )
        lines.append("")

    # Flags
    flags = build_flags(current)
    lines.append("## המלצות לפעולה (Dry-Run - לא מתבצע אוטומטית)")
    if not flags:
        lines.append("לא נמצאו חריגות לפי החוקים הנוכחיים.")
    else:
        for f in flags:
            lines.append(f"- **[{f['type']}]** {f['ad_name']} ({f['campaign_name']}): {f['detail']} → {f['suggestion']}")

    return "\n".join(lines)


def _fmt_pct(value):
    if value is None:
        return "אין נתון להשוואה"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value:.1f}%"
