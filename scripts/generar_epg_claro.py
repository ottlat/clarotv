#!/usr/bin/env python3
"""Genera XMLTV de Claro Video para Colombia, Argentina, México y Ecuador."""
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo
import gzip
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET

import requests

API = "https://mfwkweb-api.clarovideo.net/services/epg/channel"
ORIGIN = "https://www.clarovideo.com"
OUT = Path(__file__).resolve().parents[1] / "public"
UTC = timezone.utc
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
KEY_RE = re.compile(r"""authpt\s*[:=]\s*["']([a-z0-9]{6,40})["']""", re.I)

COUNTRIES = {
    "colombia": {"code": "co", "name": "Claro Video Colombia", "tz": "America/Bogota"},
    "argentina": {"code": "ar", "name": "Claro Video Argentina", "tz": "America/Argentina/Buenos_Aires"},
    "mexico": {"code": "mx", "name": "Claro Video México", "tz": "America/Mexico_City"},
    "ecuador": {"code": "ec", "name": "Claro Video Ecuador", "tz": "America/Guayaquil"},
}

class ScriptParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            src = dict(attrs).get("src")
            if src:
                self.sources.append(src)

def get_authpt(session):
    headers = {"User-Agent": UA, "Accept": "text/html,*/*"}
    seen = set()
    pages = [ORIGIN + f"/{country}/homeuser" for country in COUNTRIES]
    pages.append(ORIGIN + "/")
    for page_url in pages:
        try:
            page = session.get(page_url, headers=headers, timeout=30)
            print(f"WEB {page_url}: HTTP={page.status_code}; bytes={len(page.content)}")
            if page.status_code != 200:
                continue
            parser = ScriptParser()
            parser.feed(page.text)
            sources = sorted(parser.sources,
                             key=lambda x: 0 if re.search(r"utils|cvlib|vendor|main", x, re.I) else 1)
            for source in sources[:40]:
                url = urljoin(page.url, source)
                if url in seen:
                    continue
                seen.add(url)
                try:
                    response = session.get(url, headers=headers, timeout=30)
                except requests.RequestException:
                    continue
                if response.status_code == 200:
                    match = KEY_RE.search(response.text)
                    if match:
                        print(f"AUTHPT: extraída de bundle público; bundles inspeccionados={len(seen)}")
                        return match.group(1)
        except requests.RequestException as exc:
            print(f"WEB ERROR {type(exc).__name__}: {str(exc)[:120]}")
    raise RuntimeError("No se pudo obtener authpt dinámicamente desde Claro Video.")

def epoch_value(value):
    if value in (None, ""):
        return None
    try:
        stamp = int(float(value))
        if stamp > 10_000_000_000:
            stamp //= 1000
        return stamp if stamp > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None

def parse_source_date(value, source_tz):
    if not value:
        return None
    raw = str(value).strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        parsed = None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y%m%d%H%M%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                parsed = datetime.strptime(raw, fmt)
                break
            except ValueError:
                pass
    if parsed is None:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=source_tz)
    return int(parsed.astimezone(UTC).timestamp())

def event_epoch(event, key_unix, key_date, source_tz):
    stamp = epoch_value(event.get(key_unix))
    if stamp is not None:
        return stamp
    return parse_source_date(event.get(key_date), source_tz)

def xmltv_utc(epoch):
    return datetime.fromtimestamp(epoch, UTC).strftime("%Y%m%d%H%M%S +0000")

def clean_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()

def channel_slug(value):
    normalized = unicodedata.normalize("NFKD", clean_text(value))
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", ".", ascii_text).strip(".")
    return slug or "canal"

def add_text(parent, tag, value):
    value = clean_text(value)
    if value:
        ET.SubElement(parent, tag).text = value

def fetch_country(session, authpt, country, config):
    tz = ZoneInfo(config["tz"])
    local_now = datetime.now(tz).replace(minute=0, second=0, microsecond=0)
    date_from = local_now.strftime("%Y%m%d%H%M%S")
    date_to = (local_now + timedelta(hours=24)).strftime("%Y%m%d%H%M%S")
    params = {
        "device_id": "web",
        "device_category": "web",
        "device_model": "web",
        "device_type": "web",
        "device_so": "Chrome",
        "format": "json",
        "device_manufacturer": "generic",
        "authpn": "webclient",
        "authpt": authpt,
        "api_version": "v5.93",
        "region": country,
        "date_from": date_from,
        "date_to": date_to,
        "quantity": "2000",
    }
    headers = {
        "User-Agent": UA,
        "Accept": "application/json, text/plain, */*",
        "Origin": ORIGIN,
        "Referer": ORIGIN + f"/{country}/homeuser",
    }
    last_error = None
    for attempt in range(1, 4):
        try:
            response = session.get(API, params=params, headers=headers, timeout=90)
            response.raise_for_status()
            data = response.json()
            payload = data.get("response") if isinstance(data, dict) else None
            channels = payload.get("channels", []) if isinstance(payload, dict) else []
            if str(data.get("status")) != "0" or not channels:
                raise RuntimeError(
                    f"API sin catálogo válido: HTTP={response.status_code}, "
                    f"status={data.get('status')}, errors={str(data.get('errors', ''))[:180]}"
                )
            programmes = []
            channel_nodes = []
            seen_channel_ids = set()
            used_channel_slugs = set()
            seen_programmes = set()
            invalid_events = 0
            for channel in channels:
                if not isinstance(channel, dict):
                    continue
                raw_id = clean_text(channel.get("id") or channel.get("channel_id"))
                name = clean_text(channel.get("name") or channel.get("title") or raw_id)
                if not raw_id:
                    continue
                base_slug = channel_slug(name)
                slug = base_slug
                if slug in used_channel_slugs:
                    slug = f"{base_slug}.{channel_slug(raw_id)}"
                suffix = 2
                while slug in used_channel_slugs:
                    slug = f"{base_slug}.{channel_slug(raw_id)}.{suffix}"
                    suffix += 1
                used_channel_slugs.add(slug)
                channel_id = f"claro.{config['code']}.{slug}"
                if channel_id in seen_channel_ids:
                    continue
                seen_channel_ids.add(channel_id)
                channel_nodes.append((channel_id, name))
                for event in channel.get("events") or []:
                    if not isinstance(event, dict):
                        continue
                    begin = event_epoch(event, "unix_begin", "date_begin", tz)
                    finish = event_epoch(event, "unix_end", "date_end", tz)
                    title = clean_text(event.get("name") or event.get("title"))
                    if begin is None or finish is None or finish <= begin or not title:
                        invalid_events += 1
                        continue
                    identity = (channel_id, begin, finish, title)
                    if identity in seen_programmes:
                        continue
                    seen_programmes.add(identity)
                    programmes.append({
                        "channel": channel_id,
                        "start_epoch": begin,
                        "stop_epoch": finish,
                        "title": title,
                        "description": clean_text(event.get("description")),
                        "category": clean_text(event.get("genre") or event.get("category")),
                    })
            if not channel_nodes or not programmes:
                raise RuntimeError("La respuesta no contiene canales y programas con horarios válidos.")
            programmes.sort(key=lambda item: (item["channel"], item["start_epoch"], item["stop_epoch"]))
            raw_events = sum(len(ch.get("events") or []) for ch in channels if isinstance(ch, dict))
            print(f"COUNTRY {country.upper()}: HTTP={response.status_code}; "
                  f"canales={len(channel_nodes)}; eventos_API={raw_events}; "
                  f"programas_XMLTV={len(programmes)}; descartados={invalid_events}; "
                  f"ventana={date_from}..{date_to} ({config['tz']})")
            sample_channel = next((ch for ch in channels if ch.get("events")), None)
            if sample_channel:
                sample_event = sample_channel["events"][0]
                sample_epoch = event_epoch(sample_event, "unix_begin", "date_begin", tz)
                sample_utc = datetime.fromtimestamp(sample_epoch, UTC).isoformat() if sample_epoch else "invalid"
                print(f"TIME CHECK {country}: date_begin={sample_event.get('date_begin')!r}; "
                      f"unix_begin={sample_event.get('unix_begin')!r}; gmt={sample_event.get('gmt')!r}; "
                      f"UTC_from_unix={sample_utc}")
            return {
                "country": country,
                "config": config,
                "channels": channel_nodes,
                "programmes": programmes,
                "api_channels": len(channels),
                "api_events": raw_events,
            }
        except (requests.RequestException, ValueError, RuntimeError) as exc:
            last_error = exc
            print(f"COUNTRY {country.upper()} intento {attempt}/3: {type(exc).__name__}: {str(exc)[:200]}")
    raise RuntimeError(f"No se pudo completar {country}: {last_error}")

def build_xmltv(label, datasets):
    root = ET.Element("tv", {
        "source-info-name": label,
        "generator-info-name": "ottlat/clarotv",
    })
    # XMLTV requiere primero todos los <channel> y después los <programme>.
    for dataset in datasets:
        for channel_id, name in dataset["channels"]:
            node = ET.SubElement(root, "channel", {"id": channel_id})
            add_text(node, "display-name", name)
            add_text(node, "display-name", dataset["config"]["name"])
    for dataset in datasets:
        for item in dataset["programmes"]:
            node = ET.SubElement(root, "programme", {
                "start": xmltv_utc(item["start_epoch"]),
                "stop": xmltv_utc(item["stop_epoch"]),
                "channel": item["channel"],
            })
            add_text(node, "title", item["title"])
            add_text(node, "desc", item["description"])
            add_text(node, "category", item["category"])
    # XML legible: una etiqueta por línea, con indentación de dos espacios.
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)

def save_pair(path, xml_bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(xml_bytes)
    with gzip.open(str(path) + ".gz", "wb", compresslevel=9) as stream:
        stream.write(xml_bytes)

def main():
    session = requests.Session()
    authpt = get_authpt(session)
    datasets = []
    # No se consultan Perú ni Chile: únicamente estos cuatro países.
    for country, config in COUNTRIES.items():
        datasets.append(fetch_country(session, authpt, country, config))

    OUT.mkdir(parents=True, exist_ok=True)
    outputs = []
    for dataset in datasets:
        xml_bytes = build_xmltv(dataset["config"]["name"], [dataset])
        base = OUT / f"{dataset['country']}.xml"
        save_pair(base, xml_bytes)
        outputs.append((base.name, len(dataset["channels"]), len(dataset["programmes"])))

    combined = build_xmltv("Claro Video: Colombia, Argentina, México y Ecuador", datasets)
    save_pair(OUT / "epg.xml", combined)
    print("\nPUBLICACIÓN LOCAL GENERADA")
    for name, channels, programmes in outputs:
        print(f"{name}: {channels} canales, {programmes} programas")
    total_channels = sum(len(d["channels"]) for d in datasets)
    total_programmes = sum(len(d["programmes"]) for d in datasets)
    print(f"epg.xml: {total_channels} canales, {total_programmes} programas")
    print("Formato horario: UTC +0000; timestamps Unix conservados, sin doble conversión.")
    print(f"Directorio: {OUT}")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"FALLO DE GENERACIÓN: {type(exc).__name__}: {exc}")
        sys.exit(1)
