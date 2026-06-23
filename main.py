"""
סקריפט ראשי - מריץ את כל התהליך:
1. שולף insights ברמת המודעה לתקופה הנוכחית והקודמת
2. מעבד ומחשב מטריקות
3. אם --mode=weekly: שולח דוח ללקוח
4. אם --mode=daily: שולח התראות לסוכנות בלבד

הרצה:
    python main.py --mode weekly   # דוח שבועי ללקוח
    python main.py --mode daily    # התראות יומיות לסוכנות
    python main.py                 # ברירת מחדל: weekly
"""

import argparse
import os
from datetime import date, timedelta
from collections import defaultdict

from dotenv import load_dotenv

from meta_api import MetaAdsClient
from report import parse_all, build_report, build_flags

FIELDS = [
    "campaign_name",
    "adset_name",
    "ad_name",
    "ad_id",
    "spend",
    "impressions",
    "clicks",
    "ctr",
    "frequency",
    "actions",
    "action_values",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--mode", type=str, default="weekly", choices=["weekly", "daily"])
    args = parser.parse_args()

    load_dotenv(encoding="utf-8-sig")
    access_token  = os.environ["META_ACCESS_TOKEN"].strip()
    ad_account_id = os.environ["META_AD_ACCOUNT_ID"].strip()

    client = MetaAdsClient(access_token, ad_account_id)

    today         = date.today()
    current_until = today - timedelta(days=1)
    current_since = current_until - timedelta(days=args.days - 1)
    prev_until    = current_since - timedelta(days=1)
    prev_since    = prev_until - timedelta(days=args.days - 1)

    fmt         = lambda d: d.strftime("%Y-%m-%d")
    fmt_display = lambda d: d.strftime("%d/%m/%Y")

    print(f"שולף נתונים: {fmt(current_since)} - {fmt(current_until)}")

    raw_current  = client.get_insights("ad", fmt(current_since),  fmt(current_until),  FIELDS)
    raw_previous = client.get_insights("ad", fmt(prev_since),     fmt(prev_until),     FIELDS)

    current  = parse_all(raw_current)
    previous = parse_all(raw_previous)

    if args.mode == "daily":
        from daily_alerts import analyze_and_alert, send_alert_email

        # נתוני 3 ימים לניתוח יומי
        raw_3days    = client.get_insights("ad", fmt(today - timedelta(days=3)), fmt(current_until), FIELDS)
        current_3d   = parse_all(raw_3days)

        # נתוני אתמול להשוואה יומית
        raw_yesterday  = client.get_insights("ad", fmt(today - timedelta(days=1)), fmt(today - timedelta(days=1)), FIELDS)
        raw_2days_ago  = client.get_insights("ad", fmt(today - timedelta(days=2)), fmt(today - timedelta(days=2)), FIELDS)
        yesterday      = parse_all(raw_yesterday)
        two_days_ago   = parse_all(raw_2days_ago)

        account_name = os.environ.get("ACCOUNT_NAME", "Laster")

        # מעביר yesterday כ-current ו-two_days_ago כ-previous לזיהוי ירידה יומית
        alerts = analyze_and_alert(current_3d, two_days_ago, account_name)
        send_alert_email(alerts, account_name)

    else:
        # מצב שבועי
        report_md = build_report(
            current, previous,
            date_range=(fmt_display(current_since), fmt_display(current_until)),
            prev_date_range=(fmt_display(prev_since), fmt_display(prev_until)),
        )

        os.makedirs("reports", exist_ok=True)
        out_path = f"reports/report_{fmt(today)}.md"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(report_md)

        print(report_md)
        print(f"\nהדוח נשמר ב: {out_path}")

        by_campaign = defaultdict(list)
        for ad_id, data in current.items():
            by_campaign[data["campaign_name"]].append(data)

        campaigns = []
        for camp_name, ads in by_campaign.items():
            camp_spend = sum(a["spend"] for a in ads)
            camp_value = sum(a["purchase_value"] for a in ads)
            camp_roas  = (camp_value / camp_spend) if camp_spend > 0 else 0
            campaigns.append({
                "name":  camp_name,
                "spend": camp_spend,
                "roas":  camp_roas,
                "ads": [{"name": a["ad_name"], "spend": a["spend"], "roas": a["roas"],
                         "cpa": a["cpa"], "frequency": a["frequency"], "ctr": a["ctr"],
                         "impressions": a["impressions"]}
                        for a in sorted(ads, key=lambda x: x["spend"], reverse=True)]
            })

        total_spend    = sum(d["spend"] for d in current.values())
        total_value    = sum(d["purchase_value"] for d in current.values())
        total_purchases = sum(d["purchases"] for d in current.values())
        prev_spend     = sum(d["spend"] for d in previous.values())
        prev_value     = sum(d["purchase_value"] for d in previous.values())
        flags          = build_flags(current)

        report_data = {
            "date_range":      (fmt_display(current_since), fmt_display(current_until)),
            "prev_date_range": (fmt_display(prev_since),    fmt_display(prev_until)),
            "summary": {
                "spend":     total_spend,
                "roas":      (total_value / total_spend) if total_spend > 0 else 0,
                "purchases": total_purchases,
                "prev_spend": prev_spend,
                "prev_roas":  (prev_value / prev_spend) if prev_spend > 0 else 0,
            },
            "campaigns": campaigns,
            "flags":     flags,
        }

        if os.environ.get("GMAIL_USER") and os.environ.get("GMAIL_APP_PASSWORD") and os.environ.get("EMAIL_TO"):
            from send_email import send_report as send
            send(report_md, report_data)
        else:
            print("לא הוגדר מייל - הדוח נשמר מקומית בלבד")


if __name__ == "__main__":
    main()
