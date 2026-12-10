"""
setup_db.py — Datu-basearen egitura: baliozkotzaileak ($jsonSchema) eta indizeak

db/schemas/ karpetako .json fitxategi bakoitza bere bildumari aplikatzen dio
(fitxategiaren izena = bildumaren izena) eta beharrezko indizeak sortzen ditu.
Hainbat aldiz exekutatu daiteke arazorik gabe.

Exekutatu ETL-a baino LEHEN, proiektuaren erroan:  python3 -m db.setup_db
"""

import json
from pathlib import Path

from pymongo import ASCENDING, GEOSPHERE
from db.konexioa import get_db

SCHEMAS = Path(__file__).resolve().parent / "schemas"


def aplikatu_baliozkotzaileak(db):
    existitzen_dira = db.list_collection_names()

    for fitxategia in sorted(SCHEMAS.glob("*.json")):    #.json fitxategi guztiak
        izena = fitxategia.stem                                 # "routes.json" → "routes"
        eskema = json.loads(fitxategia.read_text(encoding="utf-8"))

        if izena in existitzen_dira:
            db.command("collMod", izena, validator=eskema,
                       validationLevel="strict", validationAction="error")
            print(f"✔ {izena}: baliozkotzailea eguneratuta")
        else:
            db.create_collection(izena, validator=eskema,
                                 validationLevel="strict", validationAction="error")
            print(f"✔ {izena}: bilduma sortuta baliozkotzailearekin")


# 2) Indizeak (datu-ereduan erabakitakoak)
def sortu_indizeak(db):
    db.routes.create_index("short_name", unique=True)

    db.trips.create_index("route_id")
    db.trips.create_index("service_id")
    db.trips.create_index("stops.station_id")                  # multikey: array barruan
    db.trips.create_index("start_time_s")

    db.stations.create_index([("location", GEOSPHERE)])        # 2dsphere: hurbiltasun-kontsultak
    db.stations.create_index("name")
    db.stations.create_index("municipality")

    db.fares.create_index([("origin_zone", ASCENDING), ("destination_zone", ASCENDING)])
    db.trips.create_index("route_short_name")                  # LLMak gehien erabiltzen duena ("E1", "T1"...)

    print("✔ indizeak sortuta")


if __name__ == "__main__":
    db = get_db()
    aplikatu_baliozkotzaileak(db)
    sortu_indizeak(db)