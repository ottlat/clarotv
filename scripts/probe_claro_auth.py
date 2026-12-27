#!/usr/bin/env python3
"""Read-only Claro Video API probe. Never prints authentication tokens."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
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

def request_json(session, endpoint, params):
    response = session.get(f"{BASE}/{endpoint}", params=params, headers=HEADERS, timeout=35)
    try:
        data = response.json()
    except ValueError:
        data = {}
    return response.status_code, data

def collect_hks(obj):
    found = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key.lower() == "hks" and isinstance(value, (str, int)):
                found.append(str(value))
            found.extend(collect_hks(value))
    elif isinstance(obj, list):
        for value in obj:
            found.extend(collect_hks(value))
    return found

def describe(label, code, data):
    if not isinstance(data, dict):
        print(f"{label}: HTTP {code}; respuesta JSON no válida")
        return
    # No imprimir el objeto entry: puede contener parámetros de autenticación.
    print(
        f"{label}: HTTP {code}; status={data.get('status')}; "
        f"msg={str(data.get('msg', ''))[:240]!r}; "
        f"errors={str(data.get('errors', ''))[:500]!r}; "
        f"response_type={type(data.get('response')).__name__}"
    )

def main():
    session = requests.Session()
    candidates = list(SEEDS)

    for version in ("v5.94", "v5.93"):
        for hks in SEEDS[:2]:
            params = COMMON | {"api_version": version, "HKS": hks}
            code, data = request_json(session, "user/startheaderinfo", params)
            candidates.extend(collect_hks(data))
            describe(f"startheaderinfo {version}", code, data)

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
            code, data = request_json(session, "epg/channel", params)
            response = data.get("response") if isinstance(data, dict) else None
            channels = response.get("channels", []) if isinstance(response, dict) else []
            status = data.get("status") if isinstance(data, dict) else None
            describe(f"EPG {version}", code, data)
            print(f"EPG result: channels={len(channels)}")
            if code == 200 and status == 0 and channels:
                print("SUCCESS: EPG endpoint returned channels.")
                return

    raise SystemExit("No tested authentication variant returned EPG channels.")

if __name__ == "__main__":
    main()
