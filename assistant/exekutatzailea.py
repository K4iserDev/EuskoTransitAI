"""
exekutatzailea.py — Balidatutako eragiketak MongoDBn exekutatzen ditu.

Ardura:
    1. aurreikusi(): aldaketa bat exekutatu AURRETIK, zenbat dokumenturi
       eragingo dion kalkulatu (baieztapen-mezurako).
    2. exekutatu(): eragiketa MongoDBn benetan exekutatu eta emaitza itzuli.

Sarrera:  dict (balidatzailea.balidatu()-k onartutako eragiketa)
Irteera:  dict {"emaitzak": list, "kopurua": int, "denbora_ms": int}

Nork erabiltzen du:   ui/aplikazioa.py
"""

import json
import time
from bson import json_util
from pymongo.errors import PyMongoError
from db.konexioa import get_db

MUGA = 50   # aggregate batek gehienez itzultzen dituen dokumentuak


class ExekuzioErrorea(Exception):
    """MongoDBk errore bat itzuli du."""


def _bson(objektua):
    """LLMaren JSONa BSON bihurtzen du: {"$date": "..."} → datetime, etab."""
    return json_util.loads(json.dumps(objektua))


def aurreikusi(eragiketa):
    """Aldaketa batek zenbat dokumenturi eragingo dien kalkulatzen du (ez du ezer aldatzen)."""
    mota = eragiketa["operazioa"]
    if mota == "insert":
        kopurua = 1
    else:
        bilduma = get_db()[eragiketa["bilduma"]]
        kopurua = bilduma.count_documents(_bson(eragiketa["iragazkia"]))
    return {"mota": mota, "kopurua": kopurua, "azalpena": eragiketa.get("azalpena", "")}


def exekutatu(eragiketa):
    """Eragiketa MongoDBn exekutatzen du eta emaitza itzultzen du."""
    mota = eragiketa["operazioa"]
    bilduma = get_db()[eragiketa["bilduma"]]
    hasiera = time.time()

    try:
        if mota == "aggregate":
            pipeline = _bson(eragiketa["pipeline"])
            if not any("$limit" in fasea or "$count" in fasea for fasea in pipeline):
                pipeline.append({"$limit": MUGA})      # segurtasuna: emaitza gehiegi ez
            emaitzak = list(bilduma.aggregate(pipeline))
            kopurua = len(emaitzak)

        elif mota == "insert":
            emaitza = bilduma.insert_one(_bson(eragiketa["dokumentua"]))
            emaitzak, kopurua = [{"_id": emaitza.inserted_id}], 1

        elif mota == "update":
            emaitza = bilduma.update_many(_bson(eragiketa["iragazkia"]), _bson(eragiketa["aldaketa"]))
            emaitzak, kopurua = [], emaitza.modified_count

        elif mota == "delete":
            emaitza = bilduma.delete_many(_bson(eragiketa["iragazkia"]))
            emaitzak, kopurua = [], emaitza.deleted_count

        else:
            raise ExekuzioErrorea(f"'{mota}' eragiketa ezin da exekutatu.")

    except PyMongoError as e:
        raise ExekuzioErrorea(f"MongoDB errorea: {e}") from e

    return {
        "emaitzak": emaitzak,
        "kopurua": kopurua,
        "denbora_ms": round((time.time() - hasiera) * 1000),
    }


if __name__ == "__main__":
    # 1. Kontsulta bat (irakurri bakarrik)
    kontsulta = {"operazioa": "aggregate", "bilduma": "stations",
                 "pipeline": [{"$match": {"municipality": {"$regex": "donostia", "$options": "i"}}},
                              {"$project": {"_id": 0, "name": 1}}]}
    emaitza = exekutatu(kontsulta)
    print(f"🔎 {emaitza['kopurua']} emaitza ({emaitza['denbora_ms']} ms):")
    for dok in emaitza["emaitzak"]:
        print("   ", dok)

    # 2. Aurreikuspena (EZ du ezer ezabatzen)
    ezabatu = {"operazioa": "delete", "bilduma": "trips",
               "iragazkia": {"route_short_name": "E4", "direction_id": 1},
               "azalpena": "E4 linearen itzulerako bidaiak ezabatu"}
    print("\n⚠️ ", aurreikusi(ezabatu))
