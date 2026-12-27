#!/usr/bin/env python3
"""Read-only Claro Video authentication/EPG probe for Peru."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

BASE = "https://mfwkweb-api.clarovideo.net/services"
COMMON = {
    "device_id": "web", "device_category": "web", "device_model": "web",
    "device_type": "web", "device_so": "Chrome", "format": "json",
    "device_manufacturer": "generic", "authpn": "webclient",
    "authpt": "tfg1h3j4k6fd7", "api_version": "v5.93", "region": "peru",
}
SEEDS = ["1", "(0)", "shi6b05cee3cfd65", "4nb186umaf9sfkiq2p1oakdeh6"]

def get_json(s, url, params):
    r = s.get(url, params=params, timeout=35)
    r.raise_for_status()
    return r.json()

def find_hks(obj):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() == "hks" and isinstance(v, (str, int)):
                found.append(str(v))
            found.extend(find_hks(v))
    elif isinstance(obj, list):
        for v in obj:
            found.extend(find_hks(v))
    return found

def main():
    s = requests.Session()
    candidates = list(SEEDS)
    for endpoint in ("user/startheaderinfo", "user/headerinfo"):
        try:
            data = get_json(s, f"{BASE}/{endpoint}", COMMON.copy())
            candidates.extend(find_hks(data))
            print(f"{endpoint}: HTTP OK; keys={list(data)[:10]}")
        except Exception as exc:
            print(f"{endpoint}: {type(exc).__name__}: {exc}")

    now = datetime.now(ZoneInfo("America/Lima")).replace(minute=0, second=0, microsecond=0)
    params_base = {
        "node_id": "54907", "quantity": "139", "epg_version": "641312",
        "date_from": now.strftime("%Y%m%d%H%M%S"),
        "date_to": (now + timedelta(hours=24)).strftime("%Y%m%d%H%M%S"),
    }
    seen = set()
    for hks in candidates:
        if hks in seen:
            continue
        seen.add(hks)
        params = COMMON | params_base | {"HKS": hks}
        try:
            data = get_json(s, f"{BASE}/epg/channel", params)
            status = data.get("status")
            channels = data.get("response", {}).get("channels", [])
            print(f"EPG: HTTP OK; status={status}; channels={len(channels)}")
            if status == 0 and channels:
                print("SUCCESS: EPG endpoint returned channels.")
                return
        except Exception as exc:
            print(f"EPG candidate failed: {type(exc).__name__}: {exc}")
    raise SystemExit("No candidate HKS authenticated the EPG request.")

if __name__ == "__main__":
    main()
