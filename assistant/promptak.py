"""
promptak.py — LLMari bidaltzen zaizkion testuak (promptak).

Ardura:
    1. Kontsulta sortzeko mezuak prestatu: eskema + arauak + adibideak + galdera.
    2. Erantzuna idazteko mezuak prestatu: galdera + MongoDBren emaitza errealak.

Sarrera:  erabiltzailearen galdera (str) eta, erantzunerako, emaitzak (list)
Irteera:  mezuen zerrenda [{"role": ..., "content": ...}], llm_bezeroa.chat()-erako

Nork erabiltzen du:   kontsulta_sortzailea.py, ui/aplikazioa.py
"""

import json
from datetime import datetime

# Erantzun naturalaren hizkuntza. Eredu txikiak euskara txarto idazten du,
# beraz gaztelania erabiltzen dugu (aldatu hemen nahi izanez gero).
ERANTZUN_HIZKUNTZA = "castellano"


# ----- datu basearen eskema (laburpena LLMarentzat) ------------------------------

ESKEMA = """
Base de datos MongoDB con los horarios de Euskotren (trenes, tranvías y funicular del País Vasco).
Datos válidos del 1 al 30 de diciembre de 2026.

COLECCIONES:

agencies — operadores (4)
  _id: "EUS_Tren" | "EUS_TrBi" | "EUS_TrGa" | "EUS_Funi", name, url, phone, email

routes — líneas (13)
  _id: str, short_name: "E1" | "E3" | "E4" | "T1" | "TR" | "TG1" ..., long_name: "Matiko (Bilbao)-Pasaia",
  type: "tren" | "tranvia" | "funicular", color, agency_id → agencies._id

stations — estaciones (130)
  _id: str, name: "Amara-Donostia", municipality: "Donostia", address, zone_id: str,
  wheelchair: bool, location: GeoJSON Point [lon, lat],
  quays: [ {stop_id, level} ], entrances: [ {stop_id, name, location} ],
  transfers: [ {to_station_id, min_time_s} ]

trips — viajes concretos de un tren (6350). LA COLECCIÓN PRINCIPAL.
  _id: str, route_id → routes._id, route_short_name: "E1", service_id → services._id,
  headsign: str (destino), direction_id: 0 | 1, wheelchair_accessible: bool,
  start_time_s: int, end_time_s: int, num_stops: int,
  stops: [ {seq: int, station_id → stations._id, station_name: str,
            arrival: "HH:MM:SS", arrival_s: int, departure_s: int} ]

services — calendario de cada servicio (23)
  _id: str, days: ["monday", ..., "sunday"], start_date: Date, end_date: Date,
  exceptions: [ {date: Date, type: "added" | "removed"} ]

fares — precios entre zonas (122)
  _id: str, price: float (EUR), currency: "EUR", agency_id,
  origin_zone: str, destination_zone: str   (relación: stations.zone_id)
"""



# ----- arauak eta json formatua -------------------------------------------------

ARAUAK = """
Eres un traductor de preguntas en lenguaje natural (euskera o castellano) a operaciones de MongoDB.
Responde SOLO con un objeto JSON, sin texto adicional.

FORMATO (las claves siempre en euskera):
- Consultar:  {"operazioa": "aggregate", "bilduma": "...", "pipeline": [...], "azalpena": "..."}
- Añadir:     {"operazioa": "insert", "bilduma": "...", "dokumentua": {...}, "azalpena": "..."}
- Modificar:  {"operazioa": "update", "bilduma": "...", "iragazkia": {...}, "aldaketa": {"$set": {...}}, "azalpena": "..."}
- Borrar:     {"operazioa": "delete", "bilduma": "...", "iragazkia": {...}, "azalpena": "..."}
- Si la pregunta no trata de Euskotren: {"operazioa": "ez_dagokio", "azalpena": "..."}

REGLAS:
1. Usa SOLO las colecciones y campos del esquema. No inventes campos.
2. Para consultar usa SIEMPRE "aggregate" (nunca find).
3. Los nombres de estaciones se buscan con regex sin distinguir mayúsculas:
   {"stops.station_name": {"$regex": "amara", "$options": "i"}}
4. Las horas se comparan en segundos desde medianoche: 08:30 = 30600. Pueden pasar de 24h (25:10 = 90600).
5. Las fechas se escriben así: {"$date": "2026-12-08T00:00:00Z"}.
6. Limita los resultados largos con {"$limit": 20}.
7. "azalpena" es una frase corta en euskera que explica qué hace la operación.
8. update y delete SIEMPRE con un "iragazkia" concreto; nunca vacío.
9. "stops.0" es SOLO la primera parada del viaje. Para "pasa por" o "sale de" una estación
   usa {"stops": {"$elemMatch": {"station_name": {...}}}}.
10. Para contar trenes usa "$count" directamente, sin "$group" antes.
11. Para una estación concreta ancla el regex: "^errenteria$" (si no, coincide con
    "Fanderia-Errenteria" y "Galtzaraborda-Errenteria").
12. "Hoy" o un día concreto: haz $lookup con "services" y filtra por el día de la semana,
    start_date/end_date y que no haya una excepción "removed" ese día. Usa la fecha de [Ahora: ...].
13. "topo", "tren", "tranvía" y "euskotren" significan lo mismo: viajes de la colección trips.
14. En stops SOLO existen: seq, station_id, station_name, arrival, arrival_s, departure_s (NO existe "departure").
15. "Próximo", "siguiente" o "ahora" se refieren a la hora actual que viene al principio de la pregunta.
16. Para ir de una estación A a otra B, el viaje debe pasar por A ANTES que por B (seq menor). Mira el ejemplo.
"""


# ----- adibideak (few-shot): galdera → JSON zuzena ----------------------------------------

ADIBIDEAK = [
    (
        "¿Cuántos viajes tiene la línea E1?",
        {"operazioa": "aggregate", "bilduma": "trips",
         "pipeline": [{"$match": {"route_short_name": "E1"}}, {"$count": "kopurua"}],
         "azalpena": "E1 linearen bidaiak zenbatu"},
    ),
    (
        "Zein linea pasatzen dira Amaratik?",
        {"operazioa": "aggregate", "bilduma": "trips",
         "pipeline": [{"$match": {"stops.station_name": {"$regex": "amara", "$options": "i"}}},
                      {"$group": {"_id": "$route_short_name"}},
                      {"$sort": {"_id": 1}}],
         "azalpena": "Amaratik pasatzen diren lineak zerrendatu"},
    ),
    (
        "¿A qué hora sale el primer tren de Bermeo?",
        {"operazioa": "aggregate", "bilduma": "trips",
         "pipeline": [{"$match": {"stops.0.station_name": {"$regex": "bermeo", "$options": "i"}}},
                      {"$sort": {"start_time_s": 1}},
                      {"$limit": 1},
                      {"$project": {"_id": 0, "linea": "$route_short_name", "helmuga": "$headsign",
                                    "irteera": {"$arrayElemAt": ["$stops.arrival", 0]}}}],
         "azalpena": "Bermeotik abiatzen den lehen trena bilatu"},
    ),
    (
        "¿A qué horas pasa la E1 por Amara a partir de las 20:00?",
        {"operazioa": "aggregate", "bilduma": "trips",
         "pipeline": [{"$match": {"route_short_name": "E1"}},
                      {"$unwind": "$stops"},
                      {"$match": {"stops.station_name": {"$regex": "amara", "$options": "i"},
                                  "stops.departure_s": {"$gte": 72000}}},
                      {"$group": {"_id": {"ordua": "$stops.arrival", "helmuga": "$headsign"}}},
                      {"$sort": {"_id.ordua": 1}},
                      {"$limit": 20}],
         "azalpena": "E1ak Amaratik 20:00etatik aurrera dituen pasaerak zerrendatu"},
    ),
    (
        "Estaciones de Bilbao accesibles en silla de ruedas",
        {"operazioa": "aggregate", "bilduma": "stations",
         "pipeline": [{"$match": {"municipality": {"$regex": "bilbao", "$options": "i"}, "wheelchair": True}},
                      {"$project": {"_id": 0, "name": 1}},
                      {"$sort": {"name": 1}}],
         "azalpena": "Bilboko geltoki irisgarriak zerrendatu"},
    ),
    (
        "¿Cuánto cuesta un billete de la zona 2 a la 41?",
        {"operazioa": "aggregate", "bilduma": "fares",
         "pipeline": [{"$match": {"origin_zone": "2", "destination_zone": "41"}},
                      {"$project": {"_id": 0, "price": 1, "currency": 1}}],
         "azalpena": "2 eta 41 zonen arteko prezioa bilatu"},
    ),
    (
        "Sube a 7.50 euros el precio de la zona 2 a la 41",
        {"operazioa": "update", "bilduma": "fares",
         "iragazkia": {"origin_zone": "2", "destination_zone": "41"},
         "aldaketa": {"$set": {"price": 7.5}},
         "azalpena": "2-41 tarifaren prezioa 7.50 eurora aldatu"},
    ),
    (
        "Ezabatu E4 linearen itzulerako bidaiak",
        {"operazioa": "delete", "bilduma": "trips",
         "iragazkia": {"route_short_name": "E4", "direction_id": 1},
         "azalpena": "E4 linearen itzulerako bidaiak ezabatu"},
    ),
    (
        "Añade una tarifa de 2 euros entre la zona 3 y la 4",
        {"operazioa": "insert", "bilduma": "fares",
         "dokumentua": {"_id": "berria_3_4", "price": 2.0, "currency": "EUR", "agency_id": "EUS_Tren",
                        "origin_zone": "3", "destination_zone": "4"},
         "azalpena": "3 eta 4 zonen arteko tarifa berria gehitu"},
    ),
    (
        "¿Qué tiempo hará mañana en Bilbao?",
        {"operazioa": "ez_dagokio",
         "azalpena": "Euskotreneko datuei buruzko galderak bakarrik erantzun ditzaket."},
    ),
    (
        "[Ahora: lunes 2026-12-07 08:15 = 29700 s]\n¿Cuál es el próximo tren de Amara a Irun?",
        {"operazioa": "aggregate", "bilduma": "trips",
         "pipeline": [{"$match": {"$and": [{"stops.station_name": {"$regex": "amara", "$options": "i"}},
                                           {"stops.station_name": {"$regex": "irun", "$options": "i"}}]}},
                      {"$addFields": {
                          "jatorria": {"$arrayElemAt": [{"$filter": {"input": "$stops", "cond": {
                              "$regexMatch": {"input": "$$this.station_name", "regex": "amara", "options": "i"}}}}, 0]},
                          "helmuga": {"$arrayElemAt": [{"$filter": {"input": "$stops", "cond": {
                              "$regexMatch": {"input": "$$this.station_name", "regex": "irun", "options": "i"}}}}, 0]}}},
                      {"$match": {"$expr": {"$lt": ["$jatorria.seq", "$helmuga.seq"]},
                                  "jatorria.departure_s": {"$gte": 29700}}},
                      {"$group": {"_id": {"linea": "$route_short_name", "norantza": "$headsign",
                                          "irteera": "$jatorria.arrival", "iristea": "$helmuga.arrival"}}},
                      {"$sort": {"_id.irteera": 1}},
                      {"$limit": 3}],
         "azalpena": "Amaratik Irunera doan hurrengo trena bilatu"},
    ),
        (
        "[Ahora: jueves 2026-12-10 11:14 = 40440 s]\n¿Cuántos trenes pasan hoy por Errenteria?",
        {"operazioa": "aggregate", "bilduma": "trips",
         "pipeline": [
             {"$match": {"stops": {"$elemMatch": {
                 "station_name": {"$regex": "^errenteria$", "$options": "i"}}}}},
             {"$lookup": {"from": "services", "localField": "service_id",
                          "foreignField": "_id", "as": "service"}},
             {"$match": {
                 "service.days": "thursday",
                 "service.start_date": {"$lte": {"$date": "2026-12-10T00:00:00Z"}},
                 "service.end_date": {"$gte": {"$date": "2026-12-10T00:00:00Z"}},
                 "service.exceptions": {"$not": {"$elemMatch": {
                     "date": {"$date": "2026-12-10T00:00:00Z"}, "type": "removed"}}}}},
             {"$count": "kopurua"}],
         "azalpena": "Gaur Errenteriatik pasatzen diren trenak zenbatu"},
    )
]



# ----- mezuak sortzeko funtzioak ----------------------------------------

def kontsulta_mezuak(galdera):
    """Kontsulta sortzeko mezuak: sistema-mezua + adibideak + erabiltzailearen galdera."""
    mezuak = [{"role": "system", "content": ARAUAK + "\n" + ESKEMA}]
    for adib_galdera, adib_json in ADIBIDEAK:
        mezuak.append({"role": "user", "content": adib_galdera})
        mezuak.append({"role": "assistant", "content": json.dumps(adib_json, ensure_ascii=False)})
    orain = datetime.now()
    egunak = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    segundoak = orain.hour * 3600 + orain.minute * 60
    testuingurua = f"[Ahora: {egunak[orain.weekday()]} {orain:%Y-%m-%d %H:%M} = {segundoak} s]"
    mezuak.append({"role": "user", "content": f"{testuingurua}\n{galdera}"})
    return mezuak


def erantzun_mezuak(galdera, emaitzak):
    """Erantzuna idazteko mezuak: galdera + MongoDBk itzulitako datu errealak."""
    sistema = (
        f"Eres el asistente de Euskotren. Responde SIEMPRE en {ERANTZUN_HIZKUNTZA}, de forma breve y clara. "
        "Usa ÚNICAMENTE los datos de la base de datos que se te dan. "
        "NO inventes ni añadas información que no esté en los datos. "
        "Si los datos están vacíos, di que no se ha encontrado nada. "
        "Las horas en segundos conviértelas a HH:MM."
    )
    datuak = json.dumps(emaitzak, ensure_ascii=False, default=str)
    return [
        {"role": "system", "content": sistema},
        {"role": "user", "content": f"Pregunta: {galdera}\n\nDatos de la base de datos:\n{datuak}"},
    ]


if __name__ == "__main__":
    # Proba: mezuak inprimatu eta tamaina gutxi gorabehera kalkulatu
    mezuak = kontsulta_mezuak("¿Qué trenes pasan por Zarautz?")
    for m in mezuak[-3:]:
        print(f"[{m['role']}] {m['content'][:120]}")
    karaktereak = sum(len(m["content"]) for m in mezuak)
    print(f"\n{len(mezuak)} mezu, ~{karaktereak} karaktere (~{karaktereak // 3} token)")
