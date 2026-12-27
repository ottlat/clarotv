#!/usr/bin/env python3
"""Descarga la EPG de Claro Video Perú desde la conexión local y genera XMLTV."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
from pathlib import Path
import gzip
import json
import re
import sys
import xml.etree.ElementTree as ET

import requests

API = "https://mfwkweb-api.clarovideo.net/services/epg/channel"
ORIGIN = "https://www.clarovideo.com"
LIMA = ZoneInfo("America/Lima")
OUT = Path.cwd()
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
    "Origin": ORIGIN,
    "Referer": ORIGIN + "/peru/homeuser",
}

def xmltv_time(value):
    """Convierte epoch Unix a hora local Lima con offset explícito."""
    try:
        stamp = int(float(value))
        # Algunos servicios entregan milisegundos en lugar de segundos.
        if stamp > 10_000_000_000:
            stamp //= 1000
        return datetime.fromtimestamp(stamp, LIMA).strftime("%Y%m%d%H%M%S %z")
    except (TypeError, ValueError, OverflowError, OSError):
        return ""

def add_text(parent, tag, value):
    if value is None:
        return
    value = re.sub(r"\\s+", " ", str(value)).strip()
    if value:
        ET.SubElement(parent, tag).text = value

def main():
    now = datetime.now(LIMA).replace(minute=0, second=0, microsecond=0)
    date_from = now.strftime("%Y%m%d%H%M%S")
    date_to = (now + timedelta(hours=24)).strftime("%Y%m%d%H%M%S")
    params = {
        "device_id": "web",
        "device_category": "web",
        "device_model": "web",
        "device_type": "web",
        "device_so": "Chrome",
        "format": "json",
        "device_manufacturer": "generic",
        "authpn": "webclient",
        "authpt": "tfg1h3j4k6fd7",
        "api_version": "v5.93",
        "region": "peru",
        "HKS": "shi6b05cee3cfd65",
        "node_id": "54907",
        "quantity": "139",
        "epg_version": "641312",
        "date_from": date_from,
        "date_to": date_to,
    }
    print("Consultando Claro Video Perú desde esta computadora...")
    print(f"Ventana solicitada: {date_from} a {date_to} (America/Lima)")
    try:
        response = requests.get(API, params=params, headers=HEADERS, timeout=90)
        print(f"HTTP: {response.status_code}")
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        print(f"ERROR DE CONEXIÓN: {exc}")
        return 1
    except (ValueError, json.JSONDecodeError):
        print("ERROR: Claro Video no devolvió JSON válido.")
        print(response.text[:500])
        return 1

    payload = data.get("response") if isinstance(data, dict) else None
    channels = payload.get("channels", []) if isinstance(payload, dict) else []
    events_total = sum(len(c.get("events") or []) for c in channels if isinstance(c, dict))
    print(f"Estado API: {data.get('status') if isinstance(data, dict) else 'desconocido'}")
    print(f"Canales recibidos: {len(channels)}")
    print(f"Eventos recibidos: {events_total}")
    if not channels or events_total == 0:
        print("No se generaron archivos. Respuesta de API:")
        print(json.dumps(data, ensure_ascii=False)[:1800])
        return 2

    tv = ET.Element("tv", {"source-info-name": "Claro Video Perú",
                           "generator-info-name": "ottlat/clarotv"})
    used_ids = set()
    valid_programmes = 0
    for channel in channels:
        if not isinstance(channel, dict):
            continue
        raw_id = str(channel.get("id") or channel.get("channel_id") or "").strip()
        name = str(channel.get("name") or channel.get("title") or raw_id).strip()
        if not raw_id:
            continue
        channel_id = raw_id if raw_id not in used_ids else f"{raw_id}.{len(used_ids)}"
        used_ids.add(channel_id)
        node = ET.SubElement(tv, "channel", {"id": channel_id})
        add_text(node, "display-name", name)
        for event in channel.get("events") or []:
            if not isinstance(event, dict):
                continue
            start = xmltv_time(event.get("unix_begin") or event.get("date_begin"))
            stop = xmltv_time(event.get("unix_end") or event.get("date_end"))
            if not start or not stop:
                continue
            programme = ET.SubElement(tv, "programme", {
                "start": start, "stop": stop, "channel": channel_id
            })
            add_text(programme, "title", event.get("name") or event.get("title"))
            add_text(programme, "desc", event.get("description"))
            add_text(programme, "category", event.get("genre"))
            valid_programmes += 1

    if valid_programmes == 0:
        print("La respuesta tiene canales, pero no hay eventos con fechas válidas.")
        return 3

    xml_bytes = ET.tostring(tv, encoding="utf-8", xml_declaration=True)
    xml_path = OUT / "epg.xml"
    gz_path = OUT / "epg.xml.gz"
    xml_path.write_bytes(xml_bytes)
    with gzip.open(gz_path, "wb", compresslevel=9) as stream:
        stream.write(xml_bytes)
    print("\\nRESULTADO CORRECTO")
    print(f"XMLTV: {xml_path}")
    print(f"Comprimido: {gz_path}")
    print(f"Canales exportados: {len(used_ids)}")
    print(f"Programas exportados: {valid_programmes}")
    print("Los horarios se guardaron en America/Lima con offset -0500.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
