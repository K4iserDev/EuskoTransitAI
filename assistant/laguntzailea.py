"""
laguntzailea.py — Laguntzailearen fluxu osoa, interfazerik gabe (Python hutsa).

Ardura:
    Galdera bat jaso eta urrats guztiak egin: kontsulta sortu (LLM) → balidatu →
    exekutatu edo baieztapena eskatu → erantzuna idatzi (LLM) → erregistratu.
    Emaitza beti dict bat da, "mota" gakoarekin, webak zer marraztu jakin dezan.

Funtzioak:
    galdetu(galdera)    → {"mota": "erantzuna" | "baieztapena" | "ez_dagokio" | "errorea", ...}
    baieztatu(id, bai)  → {"mota": "eginda" | "ezeztatuta" | "errorea", ...}

Nork erabiltzen du:   api/zerbitzaria.py
Proba:                python3 -m assistant.laguntzailea
"""

import json
import time
import uuid

from bson import json_util

from assistant.kontsulta_sortzailea import sortu_kontsulta
from assistant.balidatzailea import balidatu, aldaketa_da, BalidazioErrorea
from assistant.exekutatzailea import aurreikusi, exekutatu, ExekuzioErrorea
from assistant.promptak import erantzun_mezuak
from assistant.llm_bezeroa import chat
from assistant.erregistroa import erregistratu


# Baieztapenaren zain dauden aldaketak: {id: (galdera, eragiketa)}
# Zerbitzarian gordetzen dira: webak id-a bakarrik bidaltzen du, ez eragiketa.
ZAIN = {}


def _json_seguru(objektua):
    """MongoDBren motak (ObjectId, datetime...) JSON arruntera bihurtu, webera bidaltzeko."""
    return json.loads(json_util.dumps(objektua))


def galdetu(galdera):
    """Galdera bat prozesatu eta webak marrazteko dict bat itzultzen du."""

    # 1) Kontsulta sortu (LLM) eta balidatu
    hasiera = time.time()
    try:
        eragiketa = balidatu(sortu_kontsulta(galdera))
    except (BalidazioErrorea, ValueError) as e:
        erregistratu(galdera, errorea=str(e))
        return {"mota": "errorea", "mezua": str(e)}
    llm_ms = round((time.time() - hasiera) * 1000)

    # 2) Euskotreni buruzkoa ez bada
    if eragiketa["operazioa"] == "ez_dagokio":
        erregistratu(galdera, eragiketa)
        return {"mota": "ez_dagokio", "mezua": eragiketa.get("azalpena", "")}

    # 3) Aldaketa bada: ez exekutatu, baieztapena eskatu
    if aldaketa_da(eragiketa):
        id_ = uuid.uuid4().hex
        ZAIN[id_] = (galdera, eragiketa)
        return {
            "mota": "baieztapena",
            "id": id_,
            "aurreikuspena": aurreikusi(eragiketa),
            "eragiketa": _json_seguru(eragiketa),
        }

    # 4) Kontsulta: exekutatu
    try:
        emaitza = exekutatu(eragiketa)
    except ExekuzioErrorea as e:
        erregistratu(galdera, eragiketa, errorea=str(e))
        return {"mota": "errorea", "mezua": str(e), "eragiketa": _json_seguru(eragiketa)}

    erregistratu(galdera, eragiketa, emaitza)

    # 5) Erantzuna hizkuntza naturalean, datu errealekin (LLM)
    emaitzak = _json_seguru(emaitza["emaitzak"])
    erantzuna = chat(erantzun_mezuak(galdera, emaitzak), temperature=0.3)

    return {
        "mota": "erantzuna",
        "erantzuna": erantzuna,
        "eragiketa": _json_seguru(eragiketa),
        "emaitzak": emaitzak,
        "kopurua": emaitza["kopurua"],
        "denbora_ms": emaitza["denbora_ms"],     # MongoDBren denbora
        "llm_ms": llm_ms,                        # kontsulta sortzeko LLMaren denbora
    }


def baieztatu(id_, bai):
    """Zain dagoen aldaketa bat exekutatu (bai=True) edo baztertu (bai=False)."""
    zain = ZAIN.pop(id_, None)          # atera eta ezabatu: ezin da bi aldiz baieztatu
    if zain is None:
        return {"mota": "errorea", "mezua": "Ez dago aldaketarik id horrekin (iraungita edo erabilita)."}

    galdera, eragiketa = zain

    if not bai:
        erregistratu(galdera, eragiketa, baieztatua=False)
        return {"mota": "ezeztatuta"}

    try:
        emaitza = exekutatu(eragiketa)
    except ExekuzioErrorea as e:
        erregistratu(galdera, eragiketa, baieztatua=True, errorea=str(e))
        return {"mota": "errorea", "mezua": str(e)}

    erregistratu(galdera, eragiketa, emaitza, baieztatua=True)
    return {"mota": "eginda", "kopurua": emaitza["kopurua"], "denbora_ms": emaitza["denbora_ms"]}


if __name__ == "__main__":
    def erakutsi(izenburua, emaitza):
        print(f"\n=== {izenburua}")
        print(json.dumps(emaitza, ensure_ascii=False, indent=2))

    # 1. Kontsulta arrunta
    erakutsi("Kontsulta", galdetu("Zenbat geltoki daude Donostian?"))

    # 2. Aldaketa → baieztapena eskatzen du (EZ du ezer ezabatzen oraindik)
    aldaketa = galdetu("Borra la tarifa de la zona 2 a la 41")
    erakutsi("Aldaketa", aldaketa)

    if aldaketa["mota"] == "baieztapena":
        # 3. Ezeztatu (False) → datuak ez dira aldatzen
        erakutsi("Ezeztatu", baieztatu(aldaketa["id"], False))
        # 4. Berriro id berarekin → errorea (jada erabilita)
        erakutsi("Berriro", baieztatu(aldaketa["id"], False))

    # 5. Euskotreni buruzkoa ez dena
    erakutsi("Ez dagokio", galdetu("¿Quién ganó el último mundial?"))