"""
erregistroa.py — Eskaera bakoitza eta sortutako agregazioa erregistratzen ditu.

Ardura:
    Galdera bakoitzeko lerro bat gehitu logs/queries.jsonl fitxategian
    (JSON Lines: lerro bakoitza JSON objektu bat), agregazioen
    eraginkortasuna gero eskuz egiaztatu ahal izateko.

Sarrera:  galdera, eragiketa eta emaitza (edo errorea)
Irteera:  ezer ez (fitxategian idazten du)

Nork erabiltzen du:   ui/aplikazioa.py
"""

import json
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

LOG_FITXATEGIA = Path(os.getenv("LOG_FILE") or "logs/queries.jsonl")


def erregistratu(galdera, eragiketa=None, emaitza=None, baieztatua=None, errorea=None):
    """
    Lerro bat gehitzen du erregistroan.

    galdera:     erabiltzailearen testua
    eragiketa:   LLMak sortutako dict-a (bilduma, pipeline, iragazkia...)
    emaitza:     exekutatzailea.exekutatu()-ren dict-a (kopurua, denbora_ms)
    baieztatua:  True/False aldaketetan (erabiltzaileak onartu zuen?), None kontsultetan
    errorea:     errore-mezua, egon bada
    """
    eragiketa = eragiketa or {}
    emaitza = emaitza or {}

    lerroa = {
        "data": datetime.now().isoformat(timespec="seconds"),
        "galdera": galdera,
        "operazioa": eragiketa.get("operazioa"),
        "bilduma": eragiketa.get("bilduma"),
        "pipeline": eragiketa.get("pipeline"),
        "iragazkia": eragiketa.get("iragazkia"),
        "aldaketa": eragiketa.get("aldaketa"),
        "dokumentua": eragiketa.get("dokumentua"),
        "azalpena": eragiketa.get("azalpena"),
        "kopurua": emaitza.get("kopurua"),
        "denbora_ms": emaitza.get("denbora_ms"),
        "baieztatua": baieztatua,
        "errorea": errorea,
    }
    # Hutsik dauden eremuak kendu, lerroa irakurterrazagoa izan dadin
    lerroa = {gakoa: balioa for gakoa, balioa in lerroa.items() if balioa is not None}

    LOG_FITXATEGIA.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FITXATEGIA, "a", encoding="utf-8") as f:
        f.write(json.dumps(lerroa, ensure_ascii=False, default=str) + "\n")


def irakurri(azkenak=10):
    """Erregistroaren azken lerroak itzultzen ditu (dict zerrenda)."""
    if not LOG_FITXATEGIA.exists():
        return []
    with open(LOG_FITXATEGIA, encoding="utf-8") as f:
        lerroak = f.readlines()
    return [json.loads(lerroa) for lerroa in lerroak[-azkenak:]]


if __name__ == "__main__":
    erregistratu(
        "Zenbat geltoki daude Donostian?",
        {"operazioa": "aggregate", "bilduma": "stations",
         "pipeline": [{"$match": {"municipality": {"$regex": "donostia", "$options": "i"}}}, {"$count": "kopurua"}],
         "azalpena": "Donostiako geltokiak zenbatu"},
        {"kopurua": 1, "denbora_ms": 17},
    )
    erregistratu(
        "Ezabatu E4ko itzulerako bidaiak",
        {"operazioa": "delete", "bilduma": "trips",
         "iragazkia": {"route_short_name": "E4", "direction_id": 1}},
        baieztatua=False,
    )
    for lerroa in irakurri(2):
        print(json.dumps(lerroa, ensure_ascii=False))
    print(f"\n📄 {LOG_FITXATEGIA}")
