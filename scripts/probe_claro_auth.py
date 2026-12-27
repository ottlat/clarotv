#!/usr/bin/env python3
"""Read-only Claro Video API probe. Never prints authentication tokens."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import json
import requests

BASE = "https://mfwkweb-api.clarovideo.net/services"
SEEDS = ["shi6b05cee3cfd65", "4nb186umaf9sfkiq2p1oakdeh6", "1", "(0)"]
COMMON = {
    "device_id": "web", "device_category": "web", "device_model": "web",
    "device_type": "web", "device_so": "Chrome", "format": "json",
    "device_manufacturer": "generic", "authpn": "webclient",
    "authpt": "tfg1h3j4k6fd7", "region": "peru",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://www.clarovideo.com/peru/homeuser",
    "Origin": "https://www.clarovideo.com",
}

def request_json(s, endpoint, params):
    r = s.get(f"{BASE}/{endpoint}", params=params, headers=HEADERS, timeout=35)
    try:
        data = r.json()
    except Exception:
        data = {}
    return r.status_code, data, r.text[:500].replace("\n", " ")

def collect_hks(obj):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() == "hks" and isinstance(v, (str, int)):
                found.append(str(v))
            found.extend(collect_hks(v))
    elif isinstance(obj, list):
        for v in obj:
            found.extend(collect_hks(v))
    return found

def main():
    s = requests.Session()
    candidates = list(SEEDS)
    for version in ("v5.94", "v5.93"):
        for hks in SEEDS[:2]:
            params = COMMON | {"api_version": version, "HKS": hks}
            code, data, body = request_json(s, "user/startheaderinfo", params)
            candidates.extend(collect_hks(data))
            print(f"startheaderinfo {version}: HTTP {code}; status={data.get('status')}; keys={list(data)[:8]}; body={body[:180]}")
    now = datetime.now(ZoneInfo("America/Lima")).replace(minute=0, second=0, microsecond=0)
    epg_window = {
        "node_id": "54907", "quantity": "139", "epg_version": "641312",
        "date_from": now.strftime("%Y%m%d%H%M%S"),
        "date_to": (now + timedelta(hours=24)).strftime("%Y%m%d%H%M%S"),
    }
    seen = set()
    for version in ("v5.94", "v5.93"):
        for hks in candidates:
            if hks in seen:
                continue
            seen.add(hks)
            params = COMMON | epg_window | {"api_version": version, "HKS": hks}
            code, data, body = request_json(s, "epg/channel", params)
            status = data.get("status")
            channels = data.get("response", {}).get("channels", [])
            print(f"EPG {version}: HTTP {code}; status={status}; channels={len(channels)}; body={body[:180]}")
            if code == 200 and status == 0 and channels:
                print("SUCCESS: EPG endpoint returned channels.")
                return
    raise SystemExit("No tested authentication variant returned EPG channels.")

if __name__ == "__main__":
    main()
