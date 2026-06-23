/**
 * laster-ad-control - Cloudflare Worker
 * מקבל בקשות מכפתורי המייל ומשבית מודעות ב-Meta
 * 
 * Environment Variables (הגדר ב-Settings → Variables):
 *   META_ACCESS_TOKEN  - טוקן גישה של Meta
 *   WEBHOOK_SECRET     - סיסמה סודית למניעת שימוש לא מורשה
 */

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const params = url.searchParams;

    // ── אימות secret ────────────────────────────────
    const secret = params.get("secret");
    if (!env.WEBHOOK_SECRET || secret !== env.WEBHOOK_SECRET) {
      return htmlResponse("❌ גישה נדחתה", "גישה לא מורשית", "#ef4444");
    }

    const action  = params.get("action");
    const adId    = params.get("id");
    const account = params.get("account") || "Laster";

    if (!action || !adId) {
      return htmlResponse("❌ שגיאה", "פרמטרים חסרים", "#ef4444");
    }

    // ── פעולת השבתת מודעה ───────────────────────────
    if (action === "pause_ad") {
      try {
        const metaRes = await fetch(
          `https://graph.facebook.com/v19.0/${adId}`,
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              status: "PAUSED",
              access_token: env.META_ACCESS_TOKEN,
            }),
          }
        );

        const data = await metaRes.json();

        if (data.success) {
          return htmlResponse(
            "✅ המודעה הושבתה בהצלחה",
            `מודעה ${adId} · חשבון ${account} · הושבתה ב-Meta`,
            "#10b981"
          );
        } else {
          const errMsg = data.error?.message || JSON.stringify(data);
          return htmlResponse("❌ שגיאה מ-Meta", errMsg, "#ef4444");
        }
      } catch (err) {
        return htmlResponse("❌ שגיאת רשת", err.message, "#ef4444");
      }
    }

    return htmlResponse("❓ פעולה לא מוכרת", `action: ${action}`, "#f59e0b");
  },
};

function htmlResponse(title, detail, color) {
  const html = `<!DOCTYPE html>
<html dir="rtl" lang="he">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>${title}</title>
</head>
<body style="margin:0;padding:0;background:#030712;font-family:'Segoe UI',Helvetica,Arial,sans-serif;direction:rtl;display:flex;align-items:center;justify-content:center;min-height:100vh;">
  <div style="background:#0f172a;border:1px solid #1f2937;border-radius:16px;padding:40px 32px;max-width:400px;width:90%;text-align:center;">
    <div style="font-size:48px;margin-bottom:16px;">${title.split(" ")[0]}</div>
    <div style="font-size:20px;font-weight:700;color:${color};margin-bottom:8px;">${title.replace(/^[^\s]+\s/, "")}</div>
    <div style="font-size:13px;color:#6b7280;margin-top:8px;">${detail}</div>
    <div style="font-size:11px;color:#374151;margin-top:24px;padding-top:16px;border-top:1px solid #1f2937;">
      LGO Digital Agency · laster-ad-control
    </div>
  </div>
</body>
</html>`;
  return new Response(html, {
    headers: { "Content-Type": "text/html;charset=UTF-8" },
  });
}
