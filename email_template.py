"""
תבנית מייל HTML מקצועית - Laster Meta Ads Weekly Report
"""
from datetime import date

# לוגו כ-SVG מוטבע (לא תלוי בתמונה חיצונית)
LASTER_LOGO_SVG = """<svg width="120" height="28" viewBox="0 0 120 28" fill="none" xmlns="http://www.w3.org/2000/svg">
  <text x="0" y="22" font-family="'Segoe UI',Arial,sans-serif" font-size="24" font-weight="700" fill="white" letter-spacing="4">LASTER</text>
</svg>"""

def _color_roas(roas):
    if roas >= 3.5: return "#10b981"
    if roas >= 2.0: return "#f59e0b"
    return "#ef4444"

def _badge(roas):
    if roas >= 3.5: return ("✅", "#064e3b", "#10b981")
    if roas >= 2.0: return ("⚠️", "#451a03", "#f59e0b")
    return ("🔴", "#450a0a", "#ef4444")

def _color_freq(f):
    if f > 3.5: return "#ef4444"
    if f > 2.5: return "#f59e0b"
    return "#10b981"

def fmt(v, suffix=""):
    if v is None: return "—"
    return f"{v:,.1f}{suffix}"

def pct_str(current, prev):
    if not prev: return "&nbsp;"
    d = ((current - prev) / prev) * 100
    arrow = "▲" if d >= 0 else "▼"
    color = "#10b981" if d >= 0 else "#ef4444"
    return f'<span style="color:{color};font-size:12px;font-weight:600;">{arrow} {abs(d):.1f}%</span>'

def generate_html_email(report_data: dict) -> str:
    today = date.today().strftime("%d/%m/%Y")
    dr = report_data.get("date_range", ("", ""))
    s = report_data.get("summary", {})

    spend = s.get("spend", 0)
    roas = s.get("roas", 0)
    purchases = s.get("purchases", 0)
    prev_spend = s.get("prev_spend", 0)
    prev_roas = s.get("prev_roas", 0)
    revenue = spend * roas
    prev_revenue = prev_spend * prev_roas

    roas_color = _color_roas(roas)

    # KPI Cards
    kpi_html = f"""
    <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;">
      <tr>
        <td width="25%" style="padding:6px;">
          <div style="background:#111827;border:1px solid #374151;border-top:3px solid {roas_color};border-radius:10px;padding:16px 12px;text-align:center;">
            <div style="font-size:10px;color:#9ca3af;letter-spacing:2px;text-transform:uppercase;margin-bottom:8px;">ROAS</div>
            <div style="font-size:26px;font-weight:800;color:{roas_color};line-height:1;">{fmt(roas)}</div>
            <div style="margin-top:6px;font-size:11px;">{pct_str(roas, prev_roas)}</div>
          </div>
        </td>
        <td width="25%" style="padding:6px;">
          <div style="background:#111827;border:1px solid #374151;border-top:3px solid #6366f1;border-radius:10px;padding:16px 12px;text-align:center;">
            <div style="font-size:10px;color:#9ca3af;letter-spacing:2px;text-transform:uppercase;margin-bottom:8px;">הוצאה</div>
            <div style="font-size:22px;font-weight:800;color:#fff;line-height:1;">₪{fmt(spend)}</div>
            <div style="margin-top:6px;font-size:11px;">{pct_str(spend, prev_spend)}</div>
          </div>
        </td>
        <td width="25%" style="padding:6px;">
          <div style="background:#111827;border:1px solid #374151;border-top:3px solid #8b5cf6;border-radius:10px;padding:16px 12px;text-align:center;">
            <div style="font-size:10px;color:#9ca3af;letter-spacing:2px;text-transform:uppercase;margin-bottom:8px;">Revenue</div>
            <div style="font-size:22px;font-weight:800;color:#fff;line-height:1;">₪{fmt(revenue)}</div>
            <div style="margin-top:6px;font-size:11px;">{pct_str(revenue, prev_revenue)}</div>
          </div>
        </td>
        <td width="25%" style="padding:6px;">
          <div style="background:#111827;border:1px solid #374151;border-top:3px solid #06b6d4;border-radius:10px;padding:16px 12px;text-align:center;">
            <div style="font-size:10px;color:#9ca3af;letter-spacing:2px;text-transform:uppercase;margin-bottom:8px;">רכישות</div>
            <div style="font-size:26px;font-weight:800;color:#fff;line-height:1;">{int(purchases)}</div>
            <div style="margin-top:6px;font-size:11px;">&nbsp;</div>
          </div>
        </td>
      </tr>
    </table>"""

    # Flags
    flags = report_data.get("flags", [])
    flags_html = ""
    if flags:
        items = ""
        for f in flags:
            if "נמוך" in f["type"]:
                border, bg, icon, tc = "#ef4444", "#450a0a", "🔴", "#fca5a5"
            elif "מצטיינת" in f["type"]:
                border, bg, icon, tc = "#10b981", "#064e3b", "🟢", "#6ee7b7"
            else:
                border, bg, icon, tc = "#f59e0b", "#451a03", "🟡", "#fcd34d"

            items += f"""
            <tr>
              <td style="padding:0 0 10px 0;">
                <div style="background:{bg};border:1px solid {border};border-radius:10px;padding:14px 16px;">
                  <div style="font-size:13px;font-weight:700;color:{tc};">{icon} {f['type']} — {f['ad_name']}</div>
                  <div style="font-size:11px;color:#9ca3af;margin-top:5px;">{f['campaign_name']} &nbsp;·&nbsp; {f['detail']}</div>
                  <div style="font-size:12px;color:#d1d5db;margin-top:4px;">→ {f['suggestion']}</div>
                </div>
              </td>
            </tr>"""

        flags_html = f"""
        <table width="100%" cellpadding="0" cellspacing="0">
          <tr><td style="padding:0 0 6px 0;">
            <div style="font-size:12px;font-weight:700;color:#fff;letter-spacing:1.5px;text-transform:uppercase;padding-bottom:10px;border-bottom:1px solid #374151;margin-bottom:14px;">
              💡 המלצות לפעולה
            </div>
          </td></tr>
          {items}
        </table>"""

    # Campaigns
    camps_html = ""
    for camp in report_data.get("campaigns", []):
        icon, bg, tc = _badge(camp["roas"])
        c_roas_color = _color_roas(camp["roas"])

        rows = ""
        for ad in camp.get("ads", []):
            rc = _color_roas(ad.get("roas", 0))
            fc = _color_freq(ad.get("frequency", 0))
            cpa = f"₪{fmt(ad.get('cpa'))}" if ad.get("cpa") else "—"
            imp = f"{fmt(ad.get('impressions',0)/1000)}K" if ad.get("impressions") else "—"
            rows += f"""
            <tr style="border-bottom:1px solid #1f2937;">
              <td style="padding:10px 12px;font-size:12px;color:#d1d5db;max-width:160px;word-break:break-word;">{ad.get('name','')}</td>
              <td style="padding:10px 8px;font-size:12px;color:#fff;text-align:center;white-space:nowrap;">₪{fmt(ad.get('spend',0))}</td>
              <td style="padding:10px 8px;font-size:13px;font-weight:800;color:{rc};text-align:center;">{fmt(ad.get('roas',0))}</td>
              <td style="padding:10px 8px;font-size:12px;color:#9ca3af;text-align:center;">{cpa}</td>
              <td style="padding:10px 8px;font-size:12px;color:{fc};text-align:center;font-weight:600;">{fmt(ad.get('frequency',0))}</td>
              <td style="padding:10px 8px;font-size:12px;color:#9ca3af;text-align:center;">{fmt(ad.get('ctr',0))}%</td>
              <td style="padding:10px 8px;font-size:12px;color:#6b7280;text-align:center;">{imp}</td>
            </tr>"""

        camps_html += f"""
        <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:16px;background:#111827;border:1px solid #374151;border-radius:12px;overflow:hidden;">
          <tr>
            <td style="padding:14px 18px;background:#1f2937;border-bottom:1px solid #374151;">
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td><span style="font-size:14px;font-weight:700;color:#fff;">{camp['name']}</span></td>
                  <td style="text-align:left;">
                    <span style="font-size:12px;background:{bg};color:{tc};padding:4px 12px;border-radius:20px;font-weight:700;border:1px solid {tc};">
                      {icon} ROAS {fmt(camp['roas'])} &nbsp;|&nbsp; ₪{fmt(camp['spend'])}
                    </span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>
          <tr>
            <td>
              <table width="100%" cellpadding="0" cellspacing="0">
                <thead>
                  <tr style="background:#1a2234;">
                    <th style="padding:9px 12px;font-size:10px;color:#6b7280;text-align:right;font-weight:600;letter-spacing:1px;">מודעה</th>
                    <th style="padding:9px 8px;font-size:10px;color:#6b7280;text-align:center;font-weight:600;letter-spacing:1px;">הוצאה</th>
                    <th style="padding:9px 8px;font-size:10px;color:#6b7280;text-align:center;font-weight:600;letter-spacing:1px;">ROAS</th>
                    <th style="padding:9px 8px;font-size:10px;color:#6b7280;text-align:center;font-weight:600;letter-spacing:1px;">CPA</th>
                    <th style="padding:9px 8px;font-size:10px;color:#6b7280;text-align:center;font-weight:600;letter-spacing:1px;">FREQ</th>
                    <th style="padding:9px 8px;font-size:10px;color:#6b7280;text-align:center;font-weight:600;letter-spacing:1px;">CTR</th>
                    <th style="padding:9px 8px;font-size:10px;color:#6b7280;text-align:center;font-weight:600;letter-spacing:1px;">IMP</th>
                  </tr>
                </thead>
                <tbody>{rows}</tbody>
              </table>
            </td>
          </tr>
        </table>"""

    html = f"""<!DOCTYPE html>
<html dir="rtl" lang="he">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
</head>
<body style="margin:0;padding:0;background:#030712;font-family:'Segoe UI',Helvetica,Arial,sans-serif;direction:rtl;">
<div style="max-width:640px;margin:0 auto;padding:20px 10px;">

  <!-- Header -->
  <div style="background:linear-gradient(135deg,#0f172a 0%,#1e1b4b 100%);border:1px solid #312e81;border-radius:16px 16px 0 0;padding:28px 28px 20px 28px;text-align:center;">
    <div style="font-size:28px;font-weight:900;color:#fff;letter-spacing:6px;margin-bottom:4px;">LASTER</div>
    <div style="width:40px;height:2px;background:#6366f1;margin:8px auto;"></div>
    <div style="font-size:10px;color:#818cf8;letter-spacing:3px;text-transform:uppercase;margin-bottom:4px;">Meta Ads &middot; Weekly Performance Report</div>
    <div style="font-size:12px;color:#4b5563;margin-top:6px;">{dr[1]} &mdash; {dr[0]}</div>
  </div>

  <!-- KPIs -->
  <div style="background:#0f172a;border:1px solid #1f2937;border-top:none;padding:16px 14px;">
    {kpi_html}
  </div>

  <!-- Body -->
  <div style="background:#0f172a;border:1px solid #1f2937;border-top:none;border-radius:0 0 16px 16px;padding:20px 16px;">
    {flags_html}
    <div style="height:1px;background:#1f2937;margin:20px 0;"></div>
    <div style="font-size:12px;font-weight:700;color:#fff;letter-spacing:1.5px;text-transform:uppercase;margin-bottom:14px;">
      📊 ביצועים לפי קמפיין
    </div>
    {camps_html}
  </div>

  <!-- Footer -->
  <div style="text-align:center;padding:14px;font-size:10px;color:#374151;letter-spacing:1px;">
    GENERATED {today} &middot; LGO DIGITAL AGENCY &middot; AUTO REPORT
  </div>

</div>
</body>
</html>"""
    return html
