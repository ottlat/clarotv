#!/usr/bin/env python3
"""Prueba de autenticación y parámetros EPG de Claro Video Perú."""
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin
from zoneinfo import ZoneInfo
import re
import requests

ORIGIN = "https://www.clarovideo.com"
API = "https://mfwkweb-api.clarovideo.net/services/epg/channel"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
KEY_RE = re.compile(r"""authpt\s*[:=]\s*["']([a-z0-9]{6,40})["']""", re.I)


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.srcs = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            src = dict(attrs).get("src")
            if src:
                self.srcs.append(src)


def get_key(session):
    headers = {"User-Agent": UA, "Accept": "text/html,*/*"}
    seen = set()
    for page_url in (ORIGIN + "/peru/homeuser", ORIGIN + "/chile/homeuser", ORIGIN + "/"):
        try:
            page = session.get(page_url, headers=headers, timeout=30)
            print(f"WEB {page_url}: HTTP {page.status_code}; bytes={len(page.content)}")
            if page.status_code != 200:
                continue
            parser = Scripts()
            parser.feed(page.text)
            srcs = sorted(parser.srcs, key=lambda s: 0 if re.search(r"utils|cvlib|vendor|main", s, re.I) else 1)
            for src in srcs[:40]:
                url = urljoin(page.url, src)
                if url in seen:
                    continue
                seen.add(url)
                try:
                    js = session.get(url, headers=headers, timeout=30)
                except requests.RequestException:
                    continue
                if js.status_code == 200:
                    m = KEY_RE.search(js.text)
                    if m:
                        print(f"APP KEY: extraída de bundle público; bundles={len(seen)}")
                        return m.group(1)
        except requests.RequestException as exc:
            print(f"WEB ERROR: {type(exc).__name__}")
    raise RuntimeError("No se pudo extraer authpt")


def report(label, response):
    try:
        data = response.json()
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    errors = str(data.get("errors", ""))[:240]
    payload = data.get("response")
    channels = payload.get("channels", []) if isinstance(payload, dict) else []
    events = sum(len(c.get("events") or []) for c in channels if isinstance(c, dict))
    print(f"{label}: HTTP={response.status_code}; status={data.get('status')}; "
          f"msg={str(data.get('msg',''))[:80]!r}; errors={errors!r}; "
          f"channels={len(channels)}; events={events}; response={type(payload).__name__}")
    if channels:
        c = channels[0]
        print(f"SAMPLE: id={c.get('id')}; name={str(c.get('name',''))[:60]}; "
              f"events={len(c.get('events') or [])}")
    return bool(response.status_code == 200 and data.get("status") == 0 and channels)


def main():
    session = requests.Session()
    key = get_key(session)
    # El portal clásico inicia sesión anónima en apa-api-web y recibe un HKS
    # de sesión. El HKS fijo de ejemplos antiguos no sustituye este paso.
    php_hks = session.cookies.get("PHPSESSID", "")
    start_params = {
        "device_id": "web", "device_category": "web",
        "device_manufacturer": "generic", "device_model": "web",
        "device_type": "web", "api_version": "v5.6",
        "authpn": "webclient", "authpt": "tfg1h3j4k6fd7",
        "format": "json", "HKS": php_hks,
    }
    session_hks = ""
    bootstrap = {}
    print(f"WEB COOKIES: {sorted(session.cookies.keys())}")
    bootstrap_variants = []
    for version in ("v5.6", "v5.93", "v5.94"):
        for hks_value in ("", "(0)", "shi6b05cee3cfd65"):
            bootstrap_variants.append(start_params | {
                "api_version": version, "HKS": hks_value,
                "device_name": "Chrome", "crDomain": ORIGIN,
            })
    for endpoint in (
        "https://apa-api-web.clarovideo.net/services/user/startheaderinfo",
        "https://mfwkweb-api.clarovideo.net/services/user/startheaderinfo",
    ):
        for params in bootstrap_variants:
            try:
                resp = session.get(endpoint, params=params, headers={
                    "User-Agent": UA, "Accept": "application/json",
                    "Origin": ORIGIN, "Referer": ORIGIN + "/peru/homeuser",
                }, timeout=25)
                try:
                    bootstrap = resp.json()
                except ValueError:
                    bootstrap = {}
                if not isinstance(bootstrap, dict):
                    bootstrap = {}
                payload = bootstrap.get("response")
                if resp.status_code != 400 or bootstrap.get("status") == 0:
                    print(f"BOOTSTRAP {endpoint.split('/')[2]}: HTTP={resp.status_code}; "
                          f"status={bootstrap.get('status')}; "
                          f"errors={str(bootstrap.get('errors',''))[:180]!r}; "
                          f"response_keys={list(payload.keys())[:20] if isinstance(payload,dict) else []}")
                if isinstance(payload, dict):
                    session_hks = str(payload.get("session_stringvalue") or "")
                    if session_hks:
                        print("SESSION HKS: obtenido dinámicamente")
                        break
            except requests.RequestException as exc:
                print(f"BOOTSTRAP ERROR: {type(exc).__name__}")
        if session_hks:
            break
    now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=-5))).replace(minute=0, second=0, microsecond=0)
    start = now.strftime("%Y%m%d%H%M%S")
    finish = (now + timedelta(hours=24)).strftime("%Y%m%d%H%M%S")
    common = {
        "device_id": "web", "device_category": "web", "device_model": "web",
        "device_type": "web", "device_so": "Chrome", "format": "json",
        "device_manufacturer": "generic", "authpn": "webclient",
        "authpt": key, "api_version": "v5.93", "region": "peru",
        "date_from": start, "date_to": finish,
    }
    if session_hks:
        common["HKS"] = session_hks
    tests = [
        ("original-HKS", common | {"node_id": "54907", "quantity": "139",
                                   "epg_version": "641312", "HKS": "shi6b05cee3cfd65"}),
        ("original-no-HKS", common | {"node_id": "54907", "quantity": "139",
                                      "epg_version": "641312"}),
        ("original-no-version", common | {"node_id": "54907", "quantity": "139",
                                          "HKS": "shi6b05cee3cfd65"}),
        ("original-no-node", common | {"quantity": "139", "epg_version": "641312",
                                       "HKS": "shi6b05cee3cfd65"}),
        ("minimal-reference", {k: v for k, v in common.items()
                               if k not in ("date_from", "date_to")} |
                              {"quantity": "2000", "date_from": start, "date_to": finish}),
    ]
    # Variante histórica usada por recolectores comunitarios para EPG Perú.
    legacy_base = {
        "device_id": "web", "device_category": "web", "device_model": "html5",
        "device_type": "html5", "device_so": "Chrome",
        "device_manufacturer": "windows", "format": "json",
        "authpn": "html5player", "authpt": "ad5565dfgsftr",
        "region": "peru", "api_version": "v5.93",
        "dateTimeShift": "false", "date_from": start, "date_to": finish,
        "quantity": "150",
    }
    tests.extend([
        ("legacy-html5-HKS1", legacy_base | {"HKS": "1"}),
        ("legacy-html5-HKS0", legacy_base | {"HKS": "(0)"}),
        ("legacy-html5-no-HKS", legacy_base),
        ("legacy-html5-v590", legacy_base | {"api_version": "v5.90", "HKS": "(0)"}),
        ("legacy-html5-dynamic-key", legacy_base | {"authpt": key, "HKS": "(0)"}),
    ])
    ok = False
    endpoints = (
        API,
        "https://apa-api-web.clarovideo.net/services/epg/channel",
    )
    for name, params in tests:
        for endpoint in endpoints:
            try:
                response = session.get(endpoint, params=params, headers={
                    "User-Agent": UA, "Accept": "application/json",
                    "Origin": ORIGIN, "Referer": ORIGIN + "/peru/homeuser",
                }, timeout=60)
                ok = report(f"{name} host={endpoint.split('/')[2]}", response) or ok
            except requests.RequestException as exc:
                print(f"{name} host={endpoint.split('/')[2]}: ERROR {type(exc).__name__}")
    if ok:
        print("SUCCESS: EPG Peru entregó canales y eventos.")
        return

    # Control regional: misma API y sesión, sin node_id ni IP del usuario.
    print("\\n=== CONTROL REGIONAL ===")
    regional_ok = {}
    for region in ("peru", "chile", "colombia", "argentina", "mexico", "ecuador"):
        params = {
            "device_id": "web", "device_category": "web", "device_model": "web",
            "device_type": "web", "device_so": "Chrome", "format": "json",
            "device_manufacturer": "generic", "authpn": "webclient",
            "authpt": key, "api_version": "v5.93", "region": region,
            "date_from": start, "date_to": finish, "quantity": "2000",
        }
        try:
            response = session.get(API, params=params, headers={
                "User-Agent": UA, "Accept": "application/json",
                "Origin": ORIGIN, "Referer": ORIGIN + "/peru/homeuser",
            }, timeout=60)
            regional_ok[region] = report("REGION-" + region, response)
        except requests.RequestException as exc:
            regional_ok[region] = False
            print(f"REGION-{region}: ERROR {type(exc).__name__}")
    working = [region for region, success in regional_ok.items() if success]
    print("CONTROL REGIONAL: API operativa para: " + ", ".join(working)
          if working else "CONTROL REGIONAL: ninguna región devolvió programación.")

    raise SystemExit("No se obtuvo programación peruana con las variantes probadas.")


if __name__ == "__main__":
    main()
