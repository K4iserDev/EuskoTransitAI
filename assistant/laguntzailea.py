"""
laguntzailea.py — Laguntzailearen fluxu osoa, interfazerik gabe (Python hutsa).

Ardura:
    Galdera bat jaso eta urrats guztiak egin: LLMak tresna bat deitzen du (tool calling) →
    balidatu → exekutatu edo baieztapena eskatu → emaitza LLMari itzuli eta honek
    erantzuna idazten du → erregistratu.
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

from assistant.kontsulta_sortzailea import sortu_kontsulta, erantzuna_idatzi
from assistant.balidatzailea import balidatu, aldaketa_da, BalidazioErrorea
from assistant.exekutatzailea import aurreikusi, exekutatu, ExekuzioErrorea
from assistant.erregistroa import erregistratu
from assistant.mapa import mapako_datuak
from assistant.txantiloiak import erantzun_azkarra
import re      # con los demás imports
from db.konexioa import get_db



# Baieztapenaren zain dauden aldaketak: {id: (galdera, eragiketa)}
# Zerbitzarian gordetzen dira: webak id-a bakarrik bidaltzen du, ez eragiketa.
ZAIN = {}


# Galdera → erantzun osoa. Kontsultak bakarrik (aldaketak inoiz ez).
CACHE = {}
# Orduaren araberako galderak ez dira gordetzen (erantzuna aldatzen da)
_DENBORAZKOAK = re.compile(r"(hoy|ahora|próxim|proxim|siguiente|mañana|gaur|orain|hurrengo|bihar)", re.I)


def _gakoa(galdera):
    """'¿Cuántos  viajes tiene la E1?' → 'cuántos viajes tiene la e1'"""
    return re.sub(r"[¿?¡!.,]", "", " ".join(galdera.lower().split()))


def _json_seguru(objektua):
    """MongoDBren motak (ObjectId, datetime...) JSON arruntera bihurtu, webera bidaltzeko."""
    return json.loads(json_util.dumps(objektua))

def _geltokia_ebatzi(eragiketa):          # ← NUEVA
    """$geoNear-en {"geltokia": "Anoeta"} → geltokiaren benetako koordenatuak (MongoDBtik)."""
    pipeline = eragiketa.get("pipeline") or []
    if not pipeline or "$geoNear" not in pipeline[0]:
        return
    near = pipeline[0]["$geoNear"].get("near", {})
    izena = near.get("geltokia") if isinstance(near, dict) else None
    if izena:
        g = get_db().stations.find_one({"name": {"$regex": "^" + re.escape(izena), "$options": "i"}},
                                       {"location": 1})
        if g is None:
            raise ExekuzioErrorea(f"'{izena}' geltokia ez da aurkitu.")
        pipeline[0]["$geoNear"]["near"] = g["location"]
    
def galdetu(galdera):
    """Galdera bat prozesatu eta webak marrazteko dict bat itzultzen du."""
    gakoa = _gakoa(galdera)
    if gakoa in CACHE:
        erantzuna = {**CACHE[gakoa], "cache": True, "llm_ms": 0}
        erregistratu(galdera, erantzuna["eragiketa"], {"kopurua": erantzuna["kopurua"]})
        return erantzuna
    # 1) LLMari galdetu tresnekin (tool calling)
    hasiera = time.time()
    try:
        deia = sortu_kontsulta(galdera)
    except Exception as e:
        erregistratu(galdera, errorea=str(e))
        return {"mota": "errorea", "mezua": f"LLM errorea: {e}"}
    llm_tresna_ms = round((time.time() - hasiera) * 1000)        # 1. deia: tresna aukeratu

    # 2) Tresnarik ez: Euskotreni buruzkoa ez da (ereduak testuz erantzun du
    if deia.eragiketa is None:
        if not (deia.testua or "").strip():
            erregistratu(galdera, errorea="Ereduak ez du tresna-dei baliozkorik sortu")
            return {"mota": "errorea", "mezua": "Ezin izan da kontsulta sortu. Saiatu galdera beste modu batera."}
        eragiketa = {"operazioa": "ez_dagokio", "azalpena": deia.testua}
        erregistratu(galdera, eragiketa)                      # ← FALTA
        return {"mota": "ez_dagokio", "mezua": deia.testua}   # ← FALTA

    # 3) Tresnaren argumentuak balidatu
    try:
        eragiketa = balidatu(deia.eragiketa)
    except BalidazioErrorea as e:
        erregistratu(galdera, deia.eragiketa, errorea=str(e))
        return {"mota": "errorea", "mezua": str(e), "eragiketa": _json_seguru(deia.eragiketa)}

    # 3b) Geltokiaren izena → koordenatuak (LLMak ez ditu kopiatzen)      ← NUEVO
    try:
        _geltokia_ebatzi(eragiketa)
    except ExekuzioErrorea as e:
        erregistratu(galdera, eragiketa, errorea=str(e))
        return {"mota": "errorea", "mezua": str(e)}

    # 4) Aldaketa bada: ez exekutatu, baieztapena eskatu
    if aldaketa_da(eragiketa):
        id_ = uuid.uuid4().hex
        ZAIN[id_] = (galdera, eragiketa)
        return {
            "mota": "baieztapena",
            "id": id_,
            "aurreikuspena": aurreikusi(eragiketa),
            "eragiketa": _json_seguru(eragiketa),
        }

    # 5) Kontsulta: exekutatu
    try:
        emaitza = exekutatu(eragiketa)
    except ExekuzioErrorea as e:
        erregistratu(galdera, eragiketa, errorea=str(e))
        return {"mota": "errorea", "mezua": str(e), "eragiketa": _json_seguru(eragiketa)}

    erregistratu(galdera, eragiketa, emaitza)

    # 6) Tresnaren emaitza LLMari itzuli: erantzuna idazten du datu errealekin bakarrik
    
    emaitzak = _json_seguru(emaitza["emaitzak"])
    hasiera2 = time.time()
    erantzuna = erantzun_azkarra(emaitzak)
    if erantzuna is None:
        erantzuna = erantzuna_idatzi(deia, emaitzak)
    llm_erantzuna_ms = round((time.time() - hasiera2) * 1000)   # 2. deia: erantzuna idatzi
    erantzuna_osoa =  {
        "mota": "erantzuna",
        "erantzuna": erantzuna,
        "eragiketa": _json_seguru(eragiketa),
        "emaitzak": emaitzak,
        "kopurua": emaitza["kopurua"],
        "denbora_ms": emaitza["denbora_ms"],     # MongoDBren denbora
        "llm_ms": llm_tresna_ms + llm_erantzuna_ms,     # LLMaren denbora osoa (bi deiak)
        "llm_tresna_ms": llm_tresna_ms,                  # 1. deia: tresna aukeratu
        "llm_erantzuna_ms": llm_erantzuna_ms,            # 2. deia: erantzuna idatzi                       # tresna aukeratzeko LLMaren denbora,                        # tresna aukeratzeko LLMaren denbora
        "tresna": deia.tresna,
        "mapa": mapako_datuak(eragiketa, emaitzak),     # geltokirik ez badago → None

    }
    if not _DENBORAZKOAK.search(galdera):
        CACHE[gakoa] = erantzuna_osoa
    return erantzuna_osoa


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
        CACHE.clear()        # datuak aldatu dira → gordetako erantzunak zaharkituta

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