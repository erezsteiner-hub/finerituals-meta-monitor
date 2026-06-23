"""
Meta Ads API client - שכבת תקשורת עם Graph API לשליפת insights
"""
import json
import requests

GRAPH_API_VERSION = "v21.0"
BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


class MetaAdsClient:
    def __init__(self, access_token: str, ad_account_id: str):
        self.access_token = access_token
        # מקבל גם עם וגם בלי "act_" בהתחלה
        if not ad_account_id.startswith("act_"):
            ad_account_id = f"act_{ad_account_id}"
        self.ad_account_id = ad_account_id

    def get_insights(self, level: str, since: str, until: str, fields: list[str]) -> list[dict]:
        """
        שולף insights ברמת campaign / adset / ad לטווח תאריכים נתון.
        level: "campaign" | "adset" | "ad"
        since/until: "YYYY-MM-DD"
        """
        url = f"{BASE_URL}/{self.ad_account_id}/insights"
        params = {
            "level": level,
            "time_range": json.dumps({"since": since, "until": until}),
            "fields": ",".join(fields),
            "access_token": self.access_token,
            "limit": 500,
        }

        results = []
        while url:
            resp = requests.get(url, params=params, timeout=30)
            if resp.status_code != 200:
                raise RuntimeError(f"Meta API error {resp.status_code}: {resp.text}")
            data = resp.json()
            results.extend(data.get("data", []))

            paging = data.get("paging", {})
            url = paging.get("next")
            params = {}  # הפרמטרים כבר כלולים ב-next URL

        return results

    def get_ad_status(self, level: str = "ad") -> dict:
        """
        מחזיר מיפוי id -> status (ACTIVE/PAUSED) עבור כל המודעות/אדסטים בחשבון.
        שימושי כדי לדעת אילו פריטים כבר מושבתים, ולא להציע "להשבית" שוב.
        """
        url = f"{BASE_URL}/{self.ad_account_id}/{level}s"
        params = {
            "fields": "id,name,status,effective_status",
            "access_token": self.access_token,
            "limit": 500,
        }
        results = {}
        while url:
            resp = requests.get(url, params=params, timeout=30)
            if resp.status_code != 200:
                raise RuntimeError(f"Meta API error {resp.status_code}: {resp.text}")
            data = resp.json()
            for item in data.get("data", []):
                results[item["id"]] = item.get("effective_status", item.get("status"))
            paging = data.get("paging", {})
            url = paging.get("next")
            params = {}
        return results
