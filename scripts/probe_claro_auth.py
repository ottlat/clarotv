#!/usr/bin/env python3
"""Prueba de autenticación y parámetros EPG de Claro Video Perú."""
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin
from zoneinfo import ZoneInfo
import re
import json
import requests

ORIGIN = "https://www.clarovideo.com"
API = "https://mfwkweb-api.clarovideo.net/services/epg/channel"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
KEY_RE = re.compile(r"""authpt\s*[:=]\s*["']([a-z0-9]{6,40})["']""", re.I)
PERU_GROUP_IDS = set("""1329009 1386992 1135375 1388480 1305330 784942 815746 815559 1131243 815877 815819 815839 784976 785078 1329724 784977 1387038 815749 785079 1314966 1314967 1136170 815851 1314969 1389183 1314965 815810 815878 785046 785081 815901 1030508 815829 815931 1375235 815840 785047 815933 815913 815914 815841 785048 785100 1162238 785028 785029 785061 815904 815963 1029755 785062 815964 785084 815981 815965 815982 816000 815983 810713 815928 816001 815967 815946 815969 785101 816005 785031 815985 816011 816012 816007 785032 816032 967617 1159705 1159706 1159707 815987 816051 785086 816008 1159708 785102 785103 785087 816009 816010 785034 816052 816015 816036 816017 816037 785023 1028966 816072 815990 816054 816071 816040 816035 816041 785016 816075 816042 816093 816043 816091 816094 816044 816055 816045 816056 816076 816077 1055173 1055174 1055967 1053112 1055968 785040 816082 816083 816057 785041 936316 1494284 816049 785042 816085 785025 816099 816087 816101 1508974 1322497 905078 905079 908284""".split())
PERU_CHANNEL_NAMES = """L1MAX MOVIL

CANAL 1 HD
L 1
PANAMERICANA
RPP
TV PERÚ
A LA COCINA TV
ATV
L1MAX
VIVA TV
WILLAX
GLOBAL
TV PERÚ 7.3
IPE
TVLIBERTAD
ATV PLUS
TRIVU
EXITOSA
LA TELE
CANAL JUSTICIA
CANAL DEL CONGRESO PERÚ
PBO
JUNTOS TV
ATV SUR NEW
SOL TV PLUS
NATIVA
DISCOVERY KIDS CHANNEL
DISNEY JR
BABYFIRST
DISNEY CHANNEL HD
CARTOON NETWORK
MARÍA VISIÓN
CARTOONITO
BABY TV
PLIM PLIM
CNN EN ESPAÑOL
CNN INTERNACIONAL
HEADLINE NEWS
FOX NEWS
CLARO SPORTS
ESPN
ESPN 2
ESPN 3
ESPN 4
ESPN 5
ESPN 6
ESPN 7
DISCOVERY CHANNEL
ANIMAL PLANET HD
LOVE NATURE
NAT GEO HD
HISTORY CHANNEL
HISTORY 2
DISCOVERY TURBO HD
HOME AND GARDEN
DISCOVERY SCIENCE HD
DISCOVERY THEATER HD
DISCOVERY WORLD
CANAL IBEROAMERICANO
SIN LIMITES
CONCERT CHANNEL
HTV
TELEHIT
CANAL CLARO
DISCOVERY ID HD
TLC CHANNEL
DISCOVERY HOME AND HEALTH CHANNEL
FOODNETWORK HD
EL GOURMET HD
PASIONES
AMC SERIES
AZ CLIC
E ENTERTAINMENT HD
AZTECA INTERNACIONAL
UNIVISIÓN
CANAL DE LAS ESTRELLAS HD
TLNOVELAS
TELEMUNDO HD
ADULT SWIM
WOBI
TNT SERIES
SONY CHANNEL
WARNER CHANNEL HD
STARCHANNEL
AXN
UNIVERSAL HD
AE PERÚ
LIFETIME NEW
TNT NOVELAS
CLARO CINEMA
MULTIPREMIER
FILM AND ARTS HD
TCM
FX
SONY MOVIES HD
SPACE PE
AMC
EUROCHANNEL
CINE LATINO NEW
STUDIO UNIVERSAL
TNT
GOLDEN
CINECANAL HD
CINEMAX
DHE HD
GOLDEN PLUS HD
DE PELICULA PLUS
HBO HD
HBO 2
HBO MUNDI
HBO PLUS HD
HBO FAMILY CHANNEL
HBO SIGNATURE HD NEW
HBO XTREME
HBO POP
UNIVERSAL CINEMA HD
UNIVERSAL PREMIERE HD
UNIVERSAL CRIME HD
UNIVERSAL COMEDY HD
UNIVERSAL REALITY HD
TELEFÉ INT
TVE
INTI HD
DW ESPAÑOL
TVN
FRANCE 24 HD
RT
ARIRANG INT
TELESUR
ANTENA 3 INTERNACIONAL HD
TVGLOBO
ENLACE
EWTN
ESNE
MONITOR
EDYE
HOLA TV
A3SERIES
ATRESCINE""".splitlines()
PERU_SAMPLE_EVENTS = json.loads(r'''{"DISCOVERY KIDS CHANNEL":[[1798385220,1798390920,"How To Train Your Dragon The Hidden World"],[1798390920,1798392360,"Peppa Pig"],[1798392360,1798393860,"Peppa Pig"]],"CARTOON NETWORK":[[1798386420,1798387260,"Los Jóvenes Titanes En Acción"],[1798387260,1798387920,"Los Jóvenes Titanes En Acción"],[1798387920,1798388580,"Los Jóvenes Titanes En Acción"]],"CNN EN ESPAÑOL":[[1798387200,1798389000,"Destinos CNN"],[1798389000,1798390800,"El Mundo Maravilloso De Quest"],[1798390800,1798392600,"Mercado México"]],"CLARO SPORTS":[[1798387200,1798393800,"Los Angeles Vs Jupiter - TGL - Final 2"],[1798393800,1798394400,"Filler Tna"],[1798394400,1798401600,"Boston Vs Detroit - TGL"]],"ESPN":[[1798386900,1798388400,"Sportscenter"],[1798388400,1798395900,"Manchester United vs. Nottingham Forest"],[1798395900,1798397400,"Sportscenter Argentina - Sportscenter"]],"ESPN 2":[[1798383300,1798390800,"RC Vannes vs. La Rochelle"],[1798390800,1798394400,"Espn Tenis - Las 50 Mejores Jugadas De 2026"],[1798394400,1798398000,"El Show De La Conmebol Libertadores - Los 4tos De Final"]],"ESPN 4":[[1798383600,1798390800,"Argentina vs. Australia - World Hockey - Semifinal"],[1798390800,1798394400,"Football - Nfl Live Desde México"],[1798394400,1798417800,"Football - Nfl Redzone"]],"ANIMAL PLANET HD":[[1798386480,1798389360,"Guardianes De Texas"],[1798389360,1798392240,"Guardianes De Texas"],[1798392240,1798395120,"Wild Costa Rica"]],"FOODNETWORK HD":[[1798387200,1798389900,"Todos Contra La Chef Alex"],[1798389900,1798392480,"Cupcake Wars"],[1798392480,1798395180,"En La Cocina"]],"WARNER CHANNEL HD":[[1798386000,1798387440,"Two And A Half Men"],[1798387440,1798388880,"Two And A Half Men"],[1798388880,1798394880,"Angry Birds: La Película"]],"SONY MOVIES HD":[[1798384500,1798391700,"Boxing Day"],[1798391700,1798399500,"This Christmas"],[1798399500,1798405200,"Querida Navidad"]],"STUDIO UNIVERSAL":[[1798385400,1798390800,"Los Novios De Las Navidades Pasadas"],[1798390800,1798396500,"Dónde Estás, Navidad?"],[1798396500,1798401900,"La Navidad Perfecta"]],"HBO HD":[[1798379700,1798387920,"Michael"],[1798387920,1798396440,"La Posesión De La Momia"],[1798396440,1798404840,"El Robo Perfecto: Pantera"]],"HBO PLUS HD":[[1798383300,1798391400,"Jurassic World: El Reino Caído"],[1798391400,1798397580,"El Payaso Del Maizal"],[1798397580,1798404900,"Godzilla Y Kong: El Nuevo Imperio"]],"UNIVERSAL CINEMA HD":[[1798386900,1798392300,"Tierra De Zombies"],[1798392300,1798398900,"La Monja 2"],[1798398900,1798404600,"8 Minutos Antes De Morir"]],"UNIVERSAL PREMIERE HD":[[1798386600,1798389600,"Apolo Bajo Fuego"],[1798389600,1798392600,"Señorita 89"],[1798392600,1798395600,"Señorita 89"]],"TVE":[[1798386600,1798390200,"Baserri Gourmet"],[1798390200,1798391700,"Flash Moda"],[1798391700,1798398600,"D Corazon"]],"EWTN":[[1798387200,1798390800,"Los Favoritos De Nuestra Fe En Vivo"],[1798390800,1798392600,"Vaticano"],[1798392600,1798394400,"Ni Am, Ni Fm, Ni Mp3"]],"EDYE":[[1798387200,1798389000,"Rosita Fresita: Aventuras En Tutti Frutti"],[1798389000,1798390800,"Heidi"],[1798390800,1798391700,"Plim Plim Canciones"]]}''')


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
    return bool(response.status_code == 200 and str(data.get("status")) == "0" and channels)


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

    # Cruce de group_id de los 139 canales del catálogo peruano aportado.
    # Solo se conservan IDs públicos; no se copian tokens, cookies ni user_id.
    print("\\n=== CRUCE DE GROUP_ID CON REGIONES OPERATIVAS ===")
    for region in ("colombia", "argentina", "ecuador", "mexico"):
        params = {
            "device_id": "web", "device_category": "web", "device_model": "web",
            "device_type": "web", "device_so": "Chrome", "format": "json",
            "device_manufacturer": "generic", "authpn": "webclient",
            "authpt": key, "api_version": "v5.93", "region": region,
            "date_from": "20261227100000", "date_to": "20261228100000", "quantity": "2000",
        }
        try:
            response = session.get(API, params=params, headers={
                "User-Agent": UA, "Accept": "application/json",
                "Origin": ORIGIN, "Referer": ORIGIN + "/peru/homeuser",
            }, timeout=60)
            report("REGION-" + region, response)
            try:
                data = response.json()
                regional_channels = (data.get("response") or {}).get("channels") or []
            except (ValueError, AttributeError):
                regional_channels = []
            matches = [ch for ch in regional_channels
                       if str(ch.get("group_id") or "") in PERU_GROUP_IDS]
            event_count = sum(len(ch.get("events") or []) for ch in matches)
            print(f"CROSSMATCH {region}: grupos coincidentes={len(matches)}/139; eventos={event_count}")
            def norm(value):
                value = str(value or "").upper()
                return re.sub(r"[^A-Z0-9]+", " ", value).strip()
            available = {norm(ch.get("name")): ch for ch in regional_channels}
            exact = [(name, available[norm(name)]) for name in PERU_CHANNEL_NAMES
                     if norm(name) in available]
            print(f"NAME MATCH {region}: nombres exactos={len(exact)}/139")
            for name, ch in exact:
                print(f"  {name} -> {ch.get('name')} | group={ch.get('group_id')} | "
                      f"events={len(ch.get('events') or [])}")
            exact_total = title_total = 0
            offsets = []
            for sample_name, expected_events in PERU_SAMPLE_EVENTS.items():
                channel = available.get(norm(sample_name))
                if not channel:
                    continue
                actual_events = channel.get("events") or []
                actual_by_title = {}
                for event in actual_events:
                    title_key = norm(event.get("name"))
                    actual_by_title.setdefault(title_key, []).append(event)
                exact_channel = title_channel = 0
                channel_offsets = []
                for begin, finish, title in expected_events:
                    candidates = actual_by_title.get(norm(title), [])
                    if candidates:
                        title_channel += 1
                        best = min(candidates, key=lambda e: abs(int(e.get("unix_begin") or 0) - begin))
                        delta = int(best.get("unix_begin") or 0) - begin
                        channel_offsets.append(delta // 60)
                        offsets.append(delta // 60)
                        if delta == 0 and int(best.get("unix_end") or 0) == finish:
                            exact_channel += 1
                exact_total += exact_channel
                title_total += title_channel
                print(f"SCHEDULE CHANNEL {region} | {sample_name}: exactos={exact_channel}/{len(expected_events)}; "
                      f"título={title_channel}/{len(expected_events)}; desfases={channel_offsets}")
            expected_total = sum(len(v) for v in PERU_SAMPLE_EVENTS.values())
            print(f"SCHEDULE CHECK {region}: coincidencias exactas={exact_total}/{expected_total}; "
                  f"mismo título={title_total}/{expected_total}; "
                  f"desfases(min)={sorted(set(offsets))[:12]}")
            for ch in matches[:30]:
                print(f"  {ch.get('group_id')} | {ch.get('name')} | eventos={len(ch.get('events') or [])}")
        except requests.RequestException as exc:
            print(f"CROSSMATCH {region}: ERROR {type(exc).__name__}")

    raise SystemExit("No se obtuvo programación peruana con las variantes probadas.")


if __name__ == "__main__":
    main()
