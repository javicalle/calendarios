import requests
from ics import Calendar, Event
from ics.grammar.parse import ContentLine
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import hashlib

import asyncio
from wreq import Client, Emulation
from wreq.redirect import Policy
from AWSSolver.Solver import AwsSolver

# ==========================
# CONFIGURACIÓN
# ==========================

# calendario: https://www.fcf.cat/ca/competicio/2026-2027/cadet-primera-divisio-s15/grup-9/calendari
# detalle: https://www.fcf.cat/ca/competicio/acta/4200750
# equipo: https://www.fcf.cat/ca/clubs/40492704/categories/54313453
# equipo: https://www.fcf.cat/api/clubs/40492704/team/54313453
# partidos: https://www.fcf.cat/api/competition/partidos?grupId=59348622

# ==========================
# Otras APIs:
# ==========================
## /clubs
# https://www.fcf.cat/api/clubs/6592
# https://www.fcf.cat/api/clubs/40492704/team/54313453
# https://www.fcf.cat/api/clubs/filters
# https://www.fcf.cat/api/clubs/search?q=fundacio%20academia
## /camps
# https://www.fcf.cat/api/camps/662
# https://www.fcf.cat/api/camps/tipus
# https://www.fcf.cat/api/camps/municipios
# https://www.fcf.cat/api/camps/search?name=santa%20eulalia
## /competition
# https://www.fcf.cat/api/competition/temporadas
# https://www.fcf.cat/api/competition/disciplines
# https://www.fcf.cat/api/competition/competicions?disciplinaId=19308233&temporada=22
# https://www.fcf.cat/api/competition/equipos?grupId=59348622
# https://www.fcf.cat/api/competition/partidos?grupId=59348622

BASE_URL = "https://www.fcf.cat/"
TEMPORADA = "22"
DISCIPLINA = "19308233"
COMPETICION = "58780226"
GRUPO = "59348622"
CLUB = "40492704"  # FAF
EQUIPO = "54313453"  # Cadete S15 A
NOMBRE_EQUIPO = "FAF Cadete S15 A"

# FAF = "FUNDACIÓ ACADEMIA F. L'HOSPITALET  A"
FAF = "FUNDACIÓ ACADEMIA F."

DURACION_HORAS = 2
ZONA = ZoneInfo("Europe/Madrid")


# PARTIDOS_URL = f"{BASE_URL}api/competition/partidos?grupId={GRUPO}"
# # TODO: usar api equipo https://www.fcf.cat/api/clubs/40492704/team/54313453 filtrando partidos del GRUPO

# response = requests.get(PARTIDOS_URL)
# response.raise_for_status()

# jornadas = json.loads(response.text)
# # print("jornadas" + json.dumps(jornadas, indent=2))


# PARTIDOS_URL = f"{BASE_URL}api/competition/partidos?grupId={GRUPO}"
EQUIPO_URL = f"{BASE_URL}api/clubs/{CLUB}/team/{EQUIPO}"
REFERER_URL = f"{BASE_URL}ca/clubs/{CLUB}/categories/{EQUIPO}"  # https://www.fcf.cat/ca/competicio/2026-2027/cadet-primera-divisio-s15/grup-9/resultats
USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/155.0.0.0 Safari/537.36'
REQUEST_HEADER = {
  'Host': 'www.fcf.cat',
  'Referer': f'{REFERER_URL}',
  'User-Agent': f'{USER_AGENT}',
  'Accept-Encoding': 'gzip, deflate, br, zstd',  # new at 07/12/26
  'x-fcf-web': '2',  # new at 02/12/26
  'Sec-Fetch-Site': 'same-origin',
  'Sec-Fetch-Mode': 'cors',  # new at 07/12/26
  'Sec-Fetch-Dest': 'empty',  # new at 07/12/26
  'Accept': 'text/html,application/json',  # new at 07/12/26
  # 'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
  # 'Accept': '*/*',
  # 'Upgrade-Insecure-Requests': '1'
}
# response = requests.get(EQUIPO_URL, timeout=timedelta(seconds = 10), headers=REQUEST_HEADER)
client = Client(emulation=Emulation.Chrome143, cookie_store=True, redirect=Policy.limited(5))
response = asyncio.run(client.get(f"{EQUIPO_URL}", timeout=timedelta(seconds=10), headers=REQUEST_HEADER))
# print(f"::warning ::Status: {response.status_code}")
# print(f"::warning ::x-amzn-waf-action: {response.headers.get("x-amzn-waf-action", "not present")}")
# print(f"::warning ::aws-waf-token cookie: {response.cookies.get("aws-waf-token", "not set")}")
# print(f"::warning ::Response: {response.text}")
# response = requests.get(EQUIPO_URL)
# response.raise_for_status()

# get AWS WAF cookie
text = asyncio.run(response.text())
print(f"::warning ::Got HTML ({len(text)} bytes)")

solver = AwsSolver(user_agent=USER_AGENT, domain="www.fcf.cat")
token = asyncio.run(solver.solve(text))

print(f"::warning ::Token: {token}")
cookies = {
    "aws-waf-token": token
}
# # response = await client.request(method=getattr(Method, "GET"), url=f"{URL}", timeout=timedelta(seconds = 10), headers=HEADERS, cookies = cookies)
# response = requests.get(EQUIPO_URL, timeout=timedelta(seconds = 10), headers=REQUEST_HEADER, cookies = cookies)
# response.raise_for_status()
response = asyncio.run(client.get(f"{EQUIPO_URL}", timeout=timedelta(seconds=10), headers=REQUEST_HEADER, cookies=cookies))
text = asyncio.run(response.text())
# get AWS WAF cookie

# try:
#     response = requests.get('https://httpbin.org/status/403')
#     response.raise_for_status()
# except requests.exceptions.RequestException as e:
#     print(e.request)
#     print(e.response)


equipo = json.loads(text)
# print("equipo: " + json.dumps(equipo, indent=2))

data = equipo["data"]
if not data:
  print(f"::warning ::NO se ha podido recuperar los datos del equipo {EQUIPO}.")
  # return

partidos = data["matches"]
if not partidos:
  print(f"::warning ::NO se ha podido recuperar los partidos del equipo {EQUIPO}.")
  # return

# filter current season matches
array_partidos = [p for p in partidos if p["CODGRUPO"] == GRUPO]
# print("array_partidos: " + json.dumps(array_partidos, indent=2))

calendar = Calendar()
calendar.scale= "GREGORIAN"

# partido:
# {
#   "CODGRUPO": "59348622",
#   "JORNADA": "1",
#   "CODACTA": "4200750",
#   "CODEQUIPO_CASA": "54316909",
#   "NOMBRE_CASA": "HORTA, U.AT. A",
#   "ESCUDO_CASA": null,
#   "CODEQUIPO_FUERA": "54313453",
#   "NOMBRE_FUERA": "FUNDACIÓ ACADEMIA F. L'HOSPITALET  A",
#   "ESCUDO_FUERA": "00100_0001226166_FAF.png",
#   "CAMPO": "CAMP DE FUTBOL MPAL. HORTA ",
#   "GOLES_CASA": null,
#   "GOLES_FUERA": null,
#   "COMIENZO1": "2026-09-27 12:00:00",
#   "CERRADA": "0",
#   "ESTADO": "0",
#   "GRUPO": "GRUP 9",
#   "LATITUD": "41.434667",
#   "LONGITUD": "2.160872",
#   "CODIGO_CAMPO": "384",
#   "CODCLUB_CASA": "1049",
#   "CODCLUB_FUERA": "40492704"
# },

ESTADOS_PARTIDO = {0: "no jugado", 1: "jugado", 3: "suspendido"}

# for array_partidos in jornadas.values():
for partido in array_partidos:
    jornada = partido["JORNADA"]
    fecha = partido["COMIENZO1"]
    # hora = partido["")
    nombre_campo = partido["CAMPO"]
    codigo_campo = partido["CODIGO_CAMPO"]
    latitud = partido["LATITUD"]
    longitud = partido["LONGITUD"]
    
    local = partido["NOMBRE_CASA"]
    cod_local = partido["CODEQUIPO_CASA"]
    visitante = partido["NOMBRE_FUERA"]
    cod_visit = partido["CODEQUIPO_FUERA"]
    acta = partido["CODACTA"]
    # resultado = partido["GOLES_CASA"] + " - " + partido["GOLES_CASA"]  # solo si el partido ha acabado (¿ESTADO?)

    # print(f"--> Jornada {jornada} {fecha} - {local} vs {visitante}")

    if FAF not in local and FAF not in visitante:
        continue

    # print(f"--> Jornada {jornada} {fecha} - {local} vs {visitante}")

    # ---- Fecha con zona horaria ----
    fecha = datetime.strptime(fecha, "%Y-%m-%d %H:%M:%S")
    fecha = fecha.replace(tzinfo=ZONA)

    # ---- Determinar condición ----
    if EQUIPO == partido["CODEQUIPO_CASA"]:
        icono = "🏠"
        condicion = "Local"
    else:
        icono = "🚗"
        condicion = "Visitante"

    enlace_maps = f"https://www.google.com/maps/search/?api=1&query={latitud},{longitud}"

    # ---- Enlace detalle partido ----
    # enlace_detalle = f"{BASE_URL}acta/{TEMPORADA}/{DISCIPLINA}/{COMPETICION}/{GRUPO}/{local_link}/{visitante_link}"
    enlace_detalle = f"{BASE_URL}competicio/acta/{acta}"
    
    # ---- Crear evento ----
    evento = Event()

    evento.name = f"{icono} {local} vs {visitante}"

    evento.begin = fecha
    evento.end = fecha + timedelta(hours=DURACION_HORAS)

    if nombre_campo:
        evento.location = f"{nombre_campo}"
    # evento.geo = (float(latitud), float(longitud))  # problem in mobile Google Calendar

    evento.url = enlace_detalle

    evento.description = (
        f"Jornada {jornada}"
        f"\n\nCondición: {condicion}"
        f"\nLocal: {local}"
        f"\nVisitante: {visitante}"
        f"\n\nGoogle Maps: {enlace_maps}"
        f"\nCampo: {nombre_campo}, {BASE_URL}camps/{codigo_campo}"
        f"\n\nDetalle del partido:\n{enlace_detalle}"
    )

    uid_source = f"{TEMPORADA}-{jornada}-{cod_local}-{cod_visit}-{acta}"  # add acta: partidos suspendidos generan nueva acta
    evento.uid = hashlib.md5(uid_source.encode()).hexdigest()

    # # ---- Recordatorio automático (2 horas antes) ----
    # evento.alarms.append(
    #     {
    #         "action": "display",
    #         "trigger": timedelta(hours=-2),
    #         "description": "Recordatorio partido"
    #     }
    # )

    calendar.events.add(evento)

calendar.extra.append(ContentLine(name="X-WR-CALNAME", value=f"{NOMBRE_EQUIPO}"))
calendar.extra.append(ContentLine(name="X-WR-TIMEZONE", value="Europe/Madrid"))

with open("site/faf_s15a_calendar.ics", "w", encoding="utf-8", newline='') as f:
    f.write(calendar.serialize())

print(f"::notice ::Calendario {NOMBRE_EQUIPO} generado correctamente.")
