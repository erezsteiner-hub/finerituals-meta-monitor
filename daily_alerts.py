"""
מודול התראות יומיות - שולח התראה לסוכנות בלבד
Phase 3: CTR נמוך, CPA דינמי, ירידה חדה יום-אתמול, ROAS נמוך, Frequency גבוה, הוצאה ללא רכישות
"""
import os
import sys
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import date

ALERT_RULES = {
    "critical_low_roas": 1.0,
    "low_roas": 1.5,
    "high_frequency": 3.0,
    "min_spend_for_alert": 50,
    "high_spend_no_purchase": 150,
    "min_ctr": 1.5,              # CTR מתחת לזה = התראה (באחוזים)
    "cpa_overage_pct": 1.5,      # CPA גבוה ב-50% מהממוצע = התראה
    "cpa_critical_pct": 2.0,     # CPA גבוה ב-100% מהממוצע = קריטי
    "daily_drop_pct": 0.30,      # ירידה של 30% יום-אתמול = התראה
    "daily_drop_critical": 0.50, # ירידה של 50% יום-אתמול = קריטי
    "min_impressions_for_ctr": 500,  # מינימום חשיפות לפני התראת CTR
}

WEBHOOK_BASE = os.environ.get("WEBHOOK_URL", "")


def build_alert_email(alerts: list, account_name: str = "Laster") -> str:
    today = date.today().strftime("%d/%m/%Y")
    if not alerts:
        return ""

    critical = [a for a in alerts if a.get("level") == "critical"]
    warning  = [a for a in alerts if a.get("level") == "warning"]
    info     = [a for a in alerts if a.get("level") == "info"]

    def render_alert(a):
        level_colors = {
            "critical": ("#450a0a", "#ef4444", "#fca5a5", "🔴 קריטי"),
            "warning":  ("#451a03", "#f59e0b", "#fcd34d", "⚠️ אזהרה"),
            "info":     ("#082f49", "#0ea5e9", "#7dd3fc", "💡 מידע"),
        }
        bg, border, tc, label = level_colors.get(a.get("level", "info"), level_colors["info"])
        actions_html = ""
        for action in a.get("actions", []):
            url = f"{WEBHOOK_BASE}action={action['type']}&id={action['id']}&account={account_name}" if WEBHOOK_BASE else "#"
            actions_html += f'<a href="{url}" style="display:inline-block;margin:4px 4px 0 0;padding:8px 16px;background:{border};color:#fff;text-decoration:none;border-radius:6px;font-size:12px;font-weight:700;">{action["label"]}</a>'
        return f"""
        <div style="background:{bg};border:1px solid {border};border-radius:10px;padding:14px 16px;margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                <div>
                    <span style="font-size:11px;color:{tc};font-weight:700;letter-spacing:1px;">{label}</span>
                    <div style="font-size:14px;font-weight:700;color:#fff;margin-top:4px;">{a.get('title','')}</div>
                    <div style="font-size:12px;color:#9ca3af;margin-top:4px;">{a.get('detail','')}</div>
                </div>
                <div style="font-size:22px;font-weight:800;color:{border};white-space:nowrap;margin-right:12px;">{a.get('metric','')}</div>
            </div>
            {f'<div style="margin-top:10px;">{actions_html}</div>' if actions_html else ''}
        </div>"""

    def section(items, color, emoji, title):
        if not items:
            return ""
        html = "".join(render_alert(a) for a in items)
        return f'<div style="margin-bottom:20px;"><div style="font-size:11px;color:{color};letter-spacing:2px;font-weight:700;margin-bottom:10px;">{emoji} {title}</div>{html}</div>'

    sections = (
        section(critical, "#ef4444", "🔴", "דחוף - דורש טיפול מיידי") +
        section(warning,  "#f59e0b", "⚠️", "לתשומת לב") +
        section(info,     "#0ea5e9", "💡", "מידע")
    )

    critical_count = len(critical)
    total = len(alerts)

    return f"""<!DOCTYPE html>
<html dir="rtl" lang="he">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#030712;font-family:'Segoe UI',Helvetica,Arial,sans-serif;direction:rtl;">
<div style="max-width:600px;margin:0 auto;padding:20px 10px;">
    <div style="background:{'linear-gradient(135deg,#450a0a,#7f1d1d)' if critical_count > 0 else 'linear-gradient(135deg,#0f172a,#1e1b4b)'};border-radius:16px 16px 0 0;padding:20px 24px;">
        <div style="font-size:11px;color:{'#fca5a5' if critical_count > 0 else '#818cf8'};letter-spacing:2px;text-transform:uppercase;">
            {'⚡ התראה דחופה' if critical_count > 0 else '📊 סיכום יומי'} · {account_name}
        </div>
        <div style="font-size:20px;font-weight:800;color:#fff;margin-top:6px;">
            {f'{critical_count} התראות קריטיות' if critical_count > 0 else f'{total} עדכונים היום'}
        </div>
        <div style="font-size:12px;color:#4b5563;margin-top:4px;">{today}</div>
    </div>
    <div style="background:#0f172a;border:1px solid #1f2937;border-top:none;border-radius:0 0 16px 16px;padding:20px 16px;">
        {sections}
        <div style="font-size:10px;color:#374151;text-align:center;margin-top:16px;padding-top:16px;border-top:1px solid #1f2937;">
            התראה אוטומטית · LGO Digital Agency · {today}
        </div>
    </div>
</div>
</body>
</html>"""


def _avg_cpa(current: dict) -> float:
    """מחשב CPA ממוצע של החשבון (רק ממודעות עם רכישות)"""
    total_spend = 0
    total_purchases = 0
    for data in current.values():
        if data.get("purchases", 0) > 0:
            total_spend += data.get("spend", 0)
            total_purchases += data.get("purchases", 0)
    if total_purchases == 0:
        return 0
    return total_spend / total_purchases


def analyze_and_alert(current: dict, previous: dict = None, account_name: str = "Laster") -> list:
    """מנתח נתונים ומחזיר התראות — Phase 3"""
    alerts = []
    rules = ALERT_RULES
    avg_cpa = _avg_cpa(current)

    for ad_id, data in current.items():
        spend       = data.get("spend", 0)
        roas        = data.get("roas", 0)
        frequency   = data.get("frequency", 0)
        purchases   = data.get("purchases", 0)
        ctr         = data.get("ctr", 0)          # באחוזים, למשל 1.8
        impressions = data.get("impressions", 0)
        ad_name     = data.get("ad_name", "")
        campaign    = data.get("campaign_name", "")
        cpa         = (spend / purchases) if purchases > 0 else 0

        if spend < rules["min_spend_for_alert"]:
            continue

        # ── ROAS קריטי ──────────────────────────────────
        if roas < rules["critical_low_roas"] and spend > 100:
            alerts.append({
                "level": "critical",
                "title": ad_name,
                "detail": f"{campaign} · הוצאה: ₪{spend:.0f} · אפס תשואה",
                "metric": f"ROAS {roas:.2f}",
                "actions": [{"type": "pause_ad", "id": ad_id, "label": "⏸ השבת מודעה"}]
            })
        elif roas < rules["low_roas"] and roas > 0:
            alerts.append({
                "level": "warning",
                "title": ad_name,
                "detail": f"{campaign} · הוצאה: ₪{spend:.0f}",
                "metric": f"ROAS {roas:.2f}",
                "actions": [{"type": "pause_ad", "id": ad_id, "label": "⏸ השבת מודעה"}]
            })

        # ── הוצאה ללא רכישות ────────────────────────────
        if spend > rules["high_spend_no_purchase"] and purchases == 0:
            alerts.append({
                "level": "critical",
                "title": f"הוצאה ללא המרות · {ad_name}",
                "detail": f"{campaign} · ₪{spend:.0f} הוצאו ללא רכישה אחת",
                "metric": f"₪{spend:.0f}",
                "actions": [{"type": "pause_ad", "id": ad_id, "label": "⏸ השבת מיידי"}]
            })

        # ── Frequency גבוה ──────────────────────────────
        if frequency > rules["high_frequency"]:
            alerts.append({
                "level": "warning",
                "title": f"קריאייטיב מתעייף · {ad_name}",
                "detail": f"{campaign} · הקהל רואה את המודעה הרבה מדי",
                "metric": f"Freq {frequency:.1f}",
                "actions": []
            })

        # ── CTR נמוך ────────────────────────────────────
        if impressions >= rules["min_impressions_for_ctr"] and 0 < ctr < rules["min_ctr"]:
            alerts.append({
                "level": "warning",
                "title": f"CTR נמוך · {ad_name}",
                "detail": f"{campaign} · {impressions:,.0f} חשיפות · הקריאייטיב לא מושך קליקים",
                "metric": f"CTR {ctr:.2f}%",
                "actions": []
            })

        # ── CPA גבוה (דינמי) ────────────────────────────
        if avg_cpa > 0 and cpa > 0:
            ratio = cpa / avg_cpa
            if ratio >= rules["cpa_critical_pct"]:
                alerts.append({
                    "level": "critical",
                    "title": f"CPA גבוה מאוד · {ad_name}",
                    "detail": f"{campaign} · CPA ₪{cpa:.0f} לעומת ממוצע ₪{avg_cpa:.0f}",
                    "metric": f"₪{cpa:.0f}",
                    "actions": [{"type": "pause_ad", "id": ad_id, "label": "⏸ השבת מודעה"}]
                })
            elif ratio >= rules["cpa_overage_pct"]:
                alerts.append({
                    "level": "warning",
                    "title": f"CPA גבוה · {ad_name}",
                    "detail": f"{campaign} · CPA ₪{cpa:.0f} לעומת ממוצע ₪{avg_cpa:.0f} (+{(ratio-1)*100:.0f}%)",
                    "metric": f"₪{cpa:.0f}",
                    "actions": []
                })

        # ── ירידה חדה יום-אתמול ─────────────────────────
        if previous and ad_id in previous:
            prev_spend = previous[ad_id].get("spend", 0)
            prev_roas  = previous[ad_id].get("roas", 0)
            if prev_roas > 0 and roas > 0:
                roas_drop = (prev_roas - roas) / prev_roas
                if roas_drop >= rules["daily_drop_critical"]:
                    alerts.append({
                        "level": "critical",
                        "title": f"ירידת ROAS חדה · {ad_name}",
                        "detail": f"{campaign} · אתמול {prev_roas:.2f} → היום {roas:.2f}",
                        "metric": f"▼{roas_drop*100:.0f}%",
                        "actions": [{"type": "pause_ad", "id": ad_id, "label": "⏸ השבת מודעה"}]
                    })
                elif roas_drop >= rules["daily_drop_pct"]:
                    alerts.append({
                        "level": "warning",
                        "title": f"ירידת ROAS · {ad_name}",
                        "detail": f"{campaign} · אתמול {prev_roas:.2f} → היום {roas:.2f}",
                        "metric": f"▼{roas_drop*100:.0f}%",
                        "actions": []
                    })

    return alerts


def get_test_alerts() -> list:
    return [
        {
            "level": "critical",
            "title": "Laster Jeans Bag - Video 1",
            "detail": "Retargeting · הוצאה: ₪320 · אפס תשואה",
            "metric": "ROAS 0.40",
            "actions": [{"type": "pause_ad", "id": "123456789", "label": "⏸ השבת מודעה"}]
        },
        {
            "level": "critical",
            "title": "CPA גבוה מאוד · Summer Collection Static",
            "detail": "Prospecting · CPA ₪380 לעומת ממוצע ₪120",
            "metric": "₪380",
            "actions": [{"type": "pause_ad", "id": "111222333", "label": "⏸ השבת מודעה"}]
        },
        {
            "level": "warning",
            "title": "CTR נמוך · Brand Awareness Carousel",
            "detail": "Top of Funnel · 12,500 חשיפות · הקריאייטיב לא מושך קליקים",
            "metric": "CTR 0.80%",
            "actions": []
        },
        {
            "level": "warning",
            "title": "ירידת ROAS · Retargeting Video 2",
            "detail": "Retargeting · אתמול 3.20 → היום 1.80",
            "metric": "▼44%",
            "actions": []
        },
        {
            "level": "warning",
            "title": "קריאייטיב מתעייף · Brand Static",
            "detail": "Prospecting · הקהל רואה את המודעה הרבה מדי",
            "metric": "Freq 4.2",
            "actions": []
        },
        {
            "level": "info",
            "title": "מייל בדיקה Phase 3 - המערכת עובדת ✅",
            "detail": "CTR, CPA דינמי, ירידה יומית, ROAS, Frequency — הכל פעיל",
            "metric": "TEST",
            "actions": []
        }
    ]


def send_alert_email(alerts: list, account_name: str = "Laster"):
    if not alerts:
        print("אין התראות היום - לא נשלח מייל")
        return

    gmail_user     = os.environ["GMAIL_USER"]
    gmail_password = os.environ["GMAIL_APP_PASSWORD"]
    agency_email   = os.environ.get("AGENCY_EMAIL", gmail_user)

    today = date.today().strftime("%d/%m/%Y")
    critical_count = len([a for a in alerts if a.get("level") == "critical"])
    subject = f"{'🔴 התראה דחופה' if critical_count > 0 else '📊 עדכון יומי'} · {account_name} · {today}"

    html = build_alert_email(alerts, account_name)
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = gmail_user
    msg["To"]      = agency_email
    msg.attach(MIMEText(html, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_password)
        server.sendmail(gmail_user, agency_email, msg.as_string())

    print(f"התראה נשלחה ל-{agency_email} ({len(alerts)} התראות, {critical_count} קריטיות)")


if __name__ == "__main__":
    if "--test" in sys.argv:
        print("מצב בדיקה Phase 3 - שולח מייל דמו...")
        from dotenv import load_dotenv
        load_dotenv(encoding="utf-8-sig")
        alerts = get_test_alerts()
        send_alert_email(alerts, "Laster [TEST P3]")
        print("מייל בדיקה נשלח!")
