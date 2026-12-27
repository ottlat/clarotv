#!/usr/bin/env python3
"""Prueba de autenticación y parámetros EPG de Claro Video Perú."""
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin
from zoneinfo import ZoneInfo
import re
import json
import gzip
import unicodedata
import xml.etree.ElementTree as ET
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
PERU_SAMPLE_EVENTS = json.loads(r'''{"L1MAX MOVIL":[[1798382700,1798390800,"L1 2026: CD MOQUEGUA VS FBC MELGAR"]],"CANAL 1 HD":[[1798369200,1798390800,"Canal 1"]],"L 1":[[1798382700,1798390800,"L1 2026: ADT TARMA VS UNIVERSITARIO"]],"PANAMERICANA":[[1798387200,1798388100,"Rejuvenece Con La Dra. Ruth Guerra"]],"RPP":[[1798385400,1798394400,"Siempre En Casa"]],"TV PERÚ":[[1798387200,1798390800,"Misa Dominical"]],"A LA COCINA TV":[[1798386000,1798387800,"Ponlo A La Parrilla"]],"ATV":[[1798387200,1798389000,"Don Gato Y Su Pandilla"]],"L1MAX":[[1798382700,1798390800,"L1 2026: CD MOQUEGUA VS FBC MELGAR"]],"VIVA TV":[[1798387200,1798390800,"Bioprost"]],"WILLAX":[[1798385400,1798389000,"Udm"]],"GLOBAL":[[1798383600,1798390800,"Un Amor Indomable"]],"TV PERÚ 7.3":[[1798383600,1798390800,"Noticias Mañana"]],"IPE":[[1798387200,1798389000,"Valientemente, Una Aventura Interior"]],"TVLIBERTAD":[[1798387200,1798389000,"Informe Semanal"]],"ATV PLUS":[[1798387200,1798394400,"Geoherbal"]],"TRIVU":[[1798387200,1798390800,"Nadie Sabe"]],"EXITOSA":[[1798387200,1798390800,"Construyendo"]],"LA TELE":[[1798387200,1798390800,"Geoherbal"]],"CANAL JUSTICIA":[[1798387200,1798390800,"Casos Judiciales Emblemáticos"]],"CANAL DEL CONGRESO PERÚ":[[1798380000,1798394400,"Entrevista Del Programa Debate Democrático"]],"PBO":[[1798387200,1798390800,"La Chola Capitalista"]],"JUNTOS TV":[[1798387200,1798389000,"En La Cocina"]],"ATV SUR NEW":[[1798380000,1798390800,"Nuevo Día"]],"SOL TV PLUS":[[1798387200,1798390800,"Misa"]],"NATIVA":[[1798387200,1798390800,"Infomercial"]],"DISCOVERY KIDS CHANNEL":[[1798385220,1798390920,"How To Train Your Dragon The Hidden World"]],"DISNEY JR":[[1798387200,1798393080,"Frozen: Una Aventura Congelada"]],"BABYFIRST":[[1798387200,1798389000,"El Doble De Diversión"]],"DISNEY CHANNEL HD":[[1798385940,1798387320,"Los Hechiceros De Waverly Place"]],"CARTOON NETWORK":[[1798386420,1798387260,"Los Jóvenes Titanes En Acción"]],"MARÍA VISIÓN":[[1798387200,1798389000,"Especial: San José 884"]],"CARTOONITO":[[1798386720,1798387260,"Lu Y Sus Amigos"]],"BABY TV":[[1798387200,1798387320,"El Mundo De Charlie"]],"PLIM PLIM":[[1798387200,1798388100,"La Hora Del Baño"]],"CNN EN ESPAÑOL":[[1798387200,1798389000,"Destinos CNN"]],"CNN INTERNACIONAL":[[1798387200,1798390800,"Inside Politics"]],"HEADLINE NEWS":[[1798387200,1798389900,"CNN Special Report"]],"FOX NEWS":[[1798387200,1798390800,"Mediabuzz"]],"CLARO SPORTS":[[1798387200,1798393800,"Los Angeles Vs Jupiter - TGL - Final 2"]],"ESPN":[[1798386900,1798388400,"Sportscenter"]],"ESPN 2":[[1798383300,1798390800,"RC Vannes vs. La Rochelle"]],"ESPN 3":[[1798386600,1798394400,"Al Nassr KSA vs. Al Wasl FC UAE - Soccer Afc Champions League"]],"ESPN 4":[[1798383600,1798390800,"Argentina vs. Australia - World Hockey - Semifinal"]],"ESPN 5":[[1798383600,1798390800,"Australia vs. Irlanda - Nations Championship"]],"ESPN 6":[[1798380000,1798390800,"Washington Commanders vs. Minnesota Vikings - NFL"]],"ESPN 7":[[1798387200,1798390800,"Friburgo vs. Braga - Compactos"]],"DISCOVERY CHANNEL":[[1798386600,1798389600,"Joyas Sobre Ruedas: Por El Mundo"]],"ANIMAL PLANET HD":[[1798386480,1798389360,"Guardianes De Texas"]],"LOVE NATURE":[[1798387200,1798390200,"Insectos Al Poder"]],"NAT GEO HD":[[1798383780,1798387620,"Gordon Ramsay: Sabores Extremos"]],"HISTORY CHANNEL":[[1798386000,1798389000,"Operación De Espionaje"]],"HISTORY 2":[[1798383000,1798388700,"101 Objetos Que Cambiaron Al Mundo"]],"DISCOVERY TURBO HD":[[1798385760,1798388520,"Justin Y Nick: Supermecánicos"]],"HOME AND GARDEN":[[1798387200,1798388580,"Negocios En Juego"]],"DISCOVERY SCIENCE HD":[[1798386480,1798389360,"Quién Será El Más Rudo?"]],"DISCOVERY THEATER HD":[[1798386480,1798389360,"Clandestinos: El Maestro Destilador"]],"DISCOVERY WORLD":[[1798386480,1798387920,"Buying Alaska"]],"CANAL IBEROAMERICANO":[[1798387200,1798389000,"Apantallados"]],"SIN LIMITES":[[1798387200,1798405200,"Claro Musica Rock"]],"CONCERT CHANNEL":[[1798387200,1798394400,"Dua Lipa - Live In England 2024"]],"HTV":[[1798387200,1798390800,"Fórmula HTV"]],"TELEHIT":[[1798387200,1798390800,"Rocoola"]],"CANAL CLARO":[[1798387200,1798389000,"Captain Tsubasa"]],"DISCOVERY ID HD":[[1798386960,1798389960,"El Caso De Chandra Levy"]],"TLC CHANNEL":[[1798386780,1798389720,"4 Esposas, 1 Marido"]],"DISCOVERY HOME AND HEALTH CHANNEL":[[1798385760,1798388760,"Hermanos A La Obra: Bajo Presión"]],"FOODNETWORK HD":[[1798387200,1798389900,"Todos Contra La Chef Alex"]],"EL GOURMET HD":[[1798387200,1798390800,"Celebrando Juntos Con Jamie"]],"PASIONES":[[1798387200,1798390800,"Un Mundo Maravilloso"]],"AMC SERIES":[[1798384800,1798387800,"Ride With Norman Reedus"]],"AZ CLIC":[[1798385400,1798389000,"Azteca Fit"]],"E ENTERTAINMENT HD":[[1798384500,1798387500,"Vanderpump Rules"]],"AZTECA INTERNACIONAL":[[1798383600,1798390800,"Venga La Alegría Domingo"]],"UNIVISIÓN":[[1798387200,1798390800,"Esta Semana Con Ilia Calderón"]],"CANAL DE LAS ESTRELLAS HD":[[1798385400,1798391400,"Como Dice El Dicho"]],"TLNOVELAS":[[1798380600,1798395000,"El Privilegio De Amar"]],"TELEMUNDO HD":[[1798386600,1798389900,"Enemigo Intimo"]],"ADULT SWIM":[[1798386660,1798388280,"Dragon Ball Z"]],"WOBI":[[1798387200,1798389000,"Ad Factory"]],"TNT SERIES":[[1798385460,1798389180,"CSI"]],"SONY CHANNEL":[[1798386600,1798393800,"Una Esposa De Mentira"]],"WARNER CHANNEL HD":[[1798386000,1798387440,"Two And A Half Men"]],"STARCHANNEL":[[1798380240,1798390380,"Terremoto 8.5"]],"AXN":[[1798386000,1798389000,"CSI: Miami"]],"UNIVERSAL HD":[[1798387200,1798390200,"Chicago Fire"]],"AE PERÚ":[[1798385700,1798389300,"Falco"]],"LIFETIME NEW":[[1798385400,1798391100,"El Desfile De Navidad"]],"TNT NOVELAS":[[1798384320,1798387320,"Traicionada"]],"CLARO CINEMA":[[1798381800,1798390800,"Píntame Angelitos Blancos Mi Color Me Condena"]],"MULTIPREMIER":[[1798385100,1798393500,"Un Camino De Fe"]],"FILM AND ARTS HD":[[1798380000,1798391100,"Vox Luminis: Purcell: La Reina De Las Hadas"]],"TCM":[[1798382340,1798390680,"Crows Zero"]],"FX":[[1798385520,1798394700,"Avion Presidencial"]],"SONY MOVIES HD":[[1798384500,1798391700,"Boxing Day"]],"SPACE PE":[[1798387080,1798393740,"Red De Corrupción"]],"AMC":[[1798386300,1798394700,"La Saga Crepúsculo: Luna Nueva"]],"EUROCHANNEL":[[1798386900,1798392600,"El Aspirante"]],"CINE LATINO NEW":[[1798383000,1798388700,"Súper Familia"]],"STUDIO UNIVERSAL":[[1798385400,1798390800,"Los Novios De Las Navidades Pasadas"]],"TNT":[[1798386420,1798393560,"MasterChef Chile"]],"GOLDEN":[[1798386780,1798392480,"Minions 2: Nace Un Villano"]],"CINECANAL HD":[[1798385700,1798392600,"Sólo Se Vive Una Vez"]],"CINEMAX":[[1798386420,1798395480,"Aquaman"]],"DHE HD":[[1798384500,1798390500,"La Torre Oscura"]],"GOLDEN PLUS HD":[[1798384980,1798392600,"Máxima Traición"]],"DE PELICULA PLUS":[[1798384440,1798390500,"Me Gustan Valentones"]],"HBO HD":[[1798379700,1798387920,"Michael"]],"HBO 2":[[1798384560,1798392120,"Locamente Millonarios"]],"HBO MUNDI":[[1798383600,1798391400,"El Gran Pez"]],"HBO PLUS HD":[[1798383300,1798391400,"Jurassic World: El Reino Caído"]],"HBO FAMILY CHANNEL":[[1798384560,1798390440,"Lluvia De Hamburguesas 2: La Venganza De Las Sobras"]],"HBO SIGNATURE HD NEW":[[1798383360,1798387260,"Game Of Thrones"]],"HBO XTREME":[[1798381800,1798389960,"Titanes Del Pacífico"]],"HBO POP":[[1798381500,1798389300,"Downton Abbey: El Gran Final"]],"UNIVERSAL CINEMA HD":[[1798386900,1798392300,"Tierra De Zombies"]],"UNIVERSAL PREMIERE HD":[[1798386600,1798389600,"Apolo Bajo Fuego"]],"UNIVERSAL CRIME HD":[[1798386300,1798389000,"Parejas Asesinas"]],"UNIVERSAL COMEDY HD":[[1798386000,1798387500,"Parks And Recreation"]],"UNIVERSAL REALITY HD":[[1798385700,1798388700,"The Traitors"]],"TELEFÉ INT":[[1798383600,1798389000,"Por El Mundo"]],"TVE":[[1798386600,1798390200,"Baserri Gourmet"]],"INTI HD":[[1798387200,1798389000,"Vive Simple Edición Galápagos"]],"DW ESPAÑOL":[[1798387200,1798387380,"DW Noticias"]],"TVN":[[1798381800,1798389000,"El Barrendero Cantinflas En Tvn"]],"FRANCE 24 HD":[[1798387200,1798388100,"Noticias"]],"RT":[[1798387200,1798389000,"Noticias"]],"ARIRANG INT":[[1798387200,1798390800,"Gugak The Music Of Korea"]],"TELESUR":[[1798387200,1798387800,"Titulares"]],"ANTENA 3 INTERNACIONAL HD":[[1798384140,1798389000,"El Hormiguero"]],"TVGLOBO":[[1798387200,1798389300,"Terra De Minas"]],"ENLACE":[[1798387200,1798389000,"Más Vida"]],"EWTN":[[1798387200,1798390800,"Los Favoritos De Nuestra Fe En Vivo"]],"ESNE":[[1798387200,1798389000,"Videos Musicales"]],"MONITOR":[[1798383600,1798389000,"Compendio Semanal"]],"EDYE":[[1798387200,1798389000,"Rosita Fresita: Aventuras En Tutti Frutti"]],"HOLA TV":[[1798387200,1798389000,"Coronas Y Palacios"]],"A3SERIES":[[1798377960,1798387440,"Pop Up Aquí No Hay Quién Viva"]],"ATRESCINE":[[1798384500,1798390500,"Varietés"]]}''')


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

    # Fuente pública alternativa para canales peruanos, solo como cobertura complementaria.
    print("\\n=== CONTROL FREEEPG PERÚ ===")
    try:
        free = session.get("https://free-epg.de/api/epg/pe.xml.gz",
                           headers={"User-Agent": UA, "Accept": "application/gzip"},
                           timeout=90)
        free.raise_for_status()
        raw = free.content
        if raw.startswith(b"\\x1f\\x8b"):
            raw = gzip.decompress(raw)
        guide = ET.fromstring(raw)
        id_aliases = {}
        def norm_free(value):
            value = re.sub(r"\\.[a-z]{2}$", "", str(value or ""), flags=re.I)
            value = re.sub(r"([a-z])([A-Z])", r"\\1 \\2", value)
            value = unicodedata.normalize("NFKD", value)
            value = "".join(ch for ch in value if not unicodedata.combining(ch))
            return re.sub(r"[^A-Z0-9]+", " ", value.upper()).strip()
        for channel in guide.findall("channel"):
            cid = channel.get("id")
            display = [node.text for node in channel.findall("display-name") if node.text]
            aliases = display + [cid or ""]
            for alias in aliases:
                normalized = norm_free(alias)
                if normalized:
                    id_aliases[normalized] = cid
                    id_aliases[re.sub(r"\\s+(PE|PERU)$", "", normalized)] = cid
                    id_aliases[re.sub(r"^(PE|PERU)\\s+", "", normalized)] = cid
                    id_aliases[re.sub(r"\\s+TV$", "", normalized)] = cid
        programmes = guide.findall("programme")
        programmes_by_id = {}
        for programme in programmes:
            programmes_by_id.setdefault(programme.get("channel"), []).append(programme)
        by_name = {alias: programmes_by_id.get(cid, []) for alias, cid in id_aliases.items()}
        print("FREEEPG SAMPLE IDS: " + ", ".join(list(id_aliases)[:25]))
        exact_names = exact_events = title_matches = 0
        def xmltv_epoch(value):
            try:
                return int(datetime.strptime(value, "%Y%m%d%H%M%S %z").timestamp())
            except (ValueError, TypeError):
                return None
        for sample_name, expected_events in PERU_SAMPLE_EVENTS.items():
            candidate = by_name.get(norm_free(sample_name), [])
            if candidate:
                exact_names += 1
            for begin, finish, title in expected_events:
                for programme in candidate:
                    ptitle = norm_free((programme.findtext("title") or ""))
                    if ptitle != norm_free(title):
                        continue
                    title_matches += 1
                    pbegin = xmltv_epoch(programme.get("start"))
                    pfinish = xmltv_epoch(programme.get("stop"))
                    if pbegin == begin and pfinish == finish:
                        exact_events += 1
                        break
        print(f"FREEEPG: HTTP={free.status_code}; canales={len(programmes_by_id)}; "
              f"programas={len(programmes)}; nombres coincidentes={exact_names}/139; "
              f"eventos exactos={exact_events}/139; mismo título={title_matches}/139")
    except Exception as exc:
        print(f"FREEEPG: ERROR {type(exc).__name__}: {str(exc)[:160]}")

    # Fuente comunitaria EPGShare Perú (PE1), contraste por canal y evento.
    print("\\n=== CONTROL EPGSHARE PERÚ ===")
    try:
        share = session.get("https://epgshare01.online/epgshare01/epg_ripper_PE1.xml.gz",
                            headers={"User-Agent": UA, "Accept": "application/gzip"},
                            timeout=90)
        share.raise_for_status()
        share_raw = share.content
        print(f"EPGSHARE RESPONSE: HTTP={share.status_code}; type={share.headers.get('Content-Type')}; "
              f"encoding={share.headers.get('Content-Encoding')}; bytes={len(share_raw)}; "
              f"sample={share_raw[:120]!r}")
        if share_raw[:2] == bytes((31, 139)):
            share_raw = gzip.decompress(share_raw)
        share_guide = ET.fromstring(share_raw)
        def norm_share(value):
            value = unicodedata.normalize("NFKD", str(value or ""))
            value = "".join(ch for ch in value if not unicodedata.combining(ch))
            return re.sub(r"[^A-Z0-9]+", " ", value.upper()).strip()
        alias_to_id = {}
        for channel in share_guide.findall("channel"):
            cid = channel.get("id") or ""
            display = [node.text for node in channel.findall("display-name") if node.text]
            aliases = list(display)
            inside = re.search(r"\\(([^()]*)\\)", cid)
            if inside:
                aliases.append(inside.group(1).replace(".", " "))
            aliases.append(cid.split("(")[0].replace(".", " ").replace("_", " "))
            for alias in aliases:
                normalized = norm_share(alias)
                if normalized:
                    alias_to_id[normalized] = cid
                    alias_to_id[re.sub(r"\\s+PE$", "", normalized)] = cid
                    alias_to_id[re.sub(r"^PE\\s+", "", normalized)] = cid
        share_programmes = share_guide.findall("programme")
        share_by_id = {}
        for programme in share_programmes:
            share_by_id.setdefault(programme.get("channel"), []).append(programme)
        share_by_name = {alias: share_by_id.get(cid, []) for alias, cid in alias_to_id.items()}
        def share_epoch(value):
            try:
                return int(datetime.strptime(value, "%Y%m%d%H%M%S %z").timestamp())
            except (ValueError, TypeError):
                return None
        matched_names = matched_events = matched_titles = 0
        for sample_name, expected_events in PERU_SAMPLE_EVENTS.items():
            candidates = share_by_name.get(norm_share(sample_name), [])
            if candidates:
                matched_names += 1
            for begin, finish, title in expected_events:
                for programme in candidates:
                    if norm_share(programme.findtext("title") or "") != norm_share(title):
                        continue
                    matched_titles += 1
                    if (share_epoch(programme.get("start")) == begin and
                            share_epoch(programme.get("stop")) == finish):
                        matched_events += 1
                        break
        print(f"EPGSHARE: HTTP={share.status_code}; canales={len(share_by_id)}; "
              f"programas={len(share_programmes)}; nombres coincidentes={matched_names}/139; "
              f"eventos exactos={matched_events}/139; mismo título={matched_titles}/139")
    except Exception as exc:
        print(f"EPGSHARE: ERROR {type(exc).__name__}: {str(exc)[:160]}")

    # Última alternativa pública: Open-EPG Perú.
    print("\\n=== CONTROL OPEN-EPG PERÚ ===")
    try:
        opened = session.get("https://www.open-epg.com/files/peru.xml.gz",
                             headers={"User-Agent": UA, "Accept": "application/gzip"},
                             timeout=90)
        opened.raise_for_status()
        open_raw = opened.content
        if open_raw[:2] == bytes((31, 139)):
            open_raw = gzip.decompress(open_raw)
        open_guide = ET.fromstring(open_raw)
        open_aliases = {}
        for channel in open_guide.findall("channel"):
            cid = channel.get("id") or ""
            display = [node.text for node in channel.findall("display-name") if node.text]
            aliases = display + [cid.split(".")[0].replace("_", " ")]
            for alias in aliases:
                normalized = norm_share(alias)
                if normalized:
                    open_aliases[normalized] = cid
                    open_aliases[re.sub(r"\\s+(PE|PERU)$", "", normalized)] = cid
        open_programmes = open_guide.findall("programme")
        open_by_id = {}
        for programme in open_programmes:
            open_by_id.setdefault(programme.get("channel"), []).append(programme)
        open_by_name = {alias: open_by_id.get(cid, []) for alias, cid in open_aliases.items()}
        open_names = open_exact = open_titles = 0
        for sample_name, expected_events in PERU_SAMPLE_EVENTS.items():
            candidates = open_by_name.get(norm_share(sample_name), [])
            if candidates:
                open_names += 1
            for begin, finish, title in expected_events:
                for programme in candidates:
                    if norm_share(programme.findtext("title") or "") != norm_share(title):
                        continue
                    open_titles += 1
                    if (share_epoch(programme.get("start")) == begin and
                            share_epoch(programme.get("stop")) == finish):
                        open_exact += 1
                        break
        print(f"OPEN-EPG: HTTP={opened.status_code}; canales={len(open_by_id)}; "
              f"programas={len(open_programmes)}; nombres coincidentes={open_names}/139; "
              f"eventos exactos={open_exact}/139; mismo título={open_titles}/139")
    except Exception as exc:
        print(f"OPEN-EPG: ERROR {type(exc).__name__}: {str(exc)[:160]}")

    raise SystemExit("No se obtuvo programación peruana con las variantes probadas.")


if __name__ == "__main__":
    main()
