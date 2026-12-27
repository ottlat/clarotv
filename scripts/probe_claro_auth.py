#!/usr/bin/env python3
"""Diagnóstico de Claro Video: clave web dinámica y API EPG por región.
No imprime claves, cookies ni URLs con parámetros de autenticación.
"""
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin
import re
import sys

import requests

ORIGIN = "https://www.clarovideo.com"
API = "https://mfwkweb-api.clarovideo.net/services/epg/channel"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/json,*/*",
    "Origin": ORIGIN,
    "Referer": ORIGIN + "/peru/homeuser",
}
KEY_RE = re.compile(r'authpt\s*[:=]\s*["\']([a-z0-9]{6,40})["\']', re.I)


class ScriptParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.srcs = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            src = dict(attrs).get("src")
            if src:
                self.srcs.append(src)


def get_app_key(session):
    pages = [
        ORIGIN + "/peru/homeuser",
        ORIGIN + "/chile/homeuser",
        ORIGIN + "/",
    ]
    seen_scripts = set()
    for page_url in pages:
        try:
            page = session.get(page_url, headers=HEADERS, timeout=30)
            print(f"WEB {page_url.rsplit('/', 1)[-1] or 'root'}: HTTP {page.status_code}; bytes={len(page.content)}")
            if page.status_code != 200:
                continue
            parser = ScriptParser()
            parser.feed(page.text)
            # Prioriza bundles que suelen contener configuración común.
            srcs = sorted(parser.srcs, key=lambda s: 0 if re.search(r"utils|cvlib|vendor|main", s, re.I) else 1)
            for src in srcs[:40]:
                script_url = urljoin(page.url, src)
                if script_url in seen_scripts:
                    continue
                seen_scripts.add(script_url)
                try:
                    response = session.get(script_url, headers=HEADERS, timeout=30)
                except requests.RequestException:
                    continue
                if response.status_code != 200:
                    continue
                match = KEY_RE.search(response.text)
                if match:
                    print(f"APP KEY: encontrada en bundle público; scripts examinados={len(seen_scripts)}")
                    return match.group(1)
        except requests.RequestException as exc:
            print(f"WEB ERROR: {type(exc).__name__}")
    raise RuntimeError("No se pudo extraer authpt de los bundles públicos de Claro")


def inspect_payload(region, version, response):
    try:
        data = response.json()
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    msg = str(data.get("msg", ""))[:100]
    errors = str(data.get("errors", ""))[:180]
    payload = data.get("response")
    channels = payload.get("channels", []) if isinstance(payload, dict) else []
    event_count = sum(len(c.get("events") or []) for c in channels if isinstance(c, dict))
    print(
        f"API region={region} version={version}: HTTP {response.status_code}; "
        f"status={data.get('status')}; msg={msg!r}; errors={errors!r}; "
        f"channels={len(channels)}; events={event_count}; response={type(payload).__name__}"
    )
    if channels:
        sample = channels[0] if isinstance(channels[0], dict) else {}
        print(f"SAMPLE: id={sample.get('id')}; name={str(sample.get('name',''))[:70]}; "
              f"events={len(sample.get('events') or [])}")
    return bool(response.status_code == 200 and data.get("status") == 0 and channels)


def main():
    session = requests.Session()
    key = get_app_key(session)
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    # Claro documenta/usa la fecha de inicio como hora local regional; la
    # ventana comienza seis horas antes para no perder programas del día.
    begin = now - timedelta(hours=6)
    end = now + timedelta(hours=24)

    # Reproducir el esquema del recolector público que sí consulta Claro:
    # sin node_id ni epg_version (ambos no son necesarios para esta API).
    base = {
        "device_id": "web",
        "device_category": "web",
        "device_model": "web",
        "device_type": "web",
        "device_so": "Chrome",
        "format": "json",
        "device_manufacturer": "generic",
        "authpn": "webclient",
        "authpt": key,
        "quantity": "2000",
        "date_from": begin.strftime("%Y%m%d%H%M%S"),
        "date_to": end.strftime("%Y%m%d%H%M%S"),
    }
    success = False
    for region in ("peru", "chile"):
        for version in ("v5.93", "v5.94"):
            params = base | {"region": region, "api_version": version}
            try:
                response = session.get(API, params=params, headers={
                    "User-Agent": UA,
                    "Accept": "application/json",
                    "Referer": ORIGIN + f"/{region}/homeuser",
                    "Origin": ORIGIN,
                }, timeout=90)
                success = inspect_payload(region, version, response) or success
            except requests.RequestException as exc:
                print(f"API region={region} version={version}: ERROR {type(exc).__name__}")
    if success:
        print("SUCCESS: Claro EPG API entregó canales y eventos.")
        return
    raise SystemExit("La clave dinámica se obtuvo, pero ninguna consulta regional entregó canales.")


if __name__ == "__main__":
    main()
