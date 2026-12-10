"""
zerbitzaria.py — APIa (FastAPI): web orriaren eta laguntzailearen arteko zubia.

Ardura:
    Nabigatzaileak HTTP bidez egiten dituen eskaerak jaso, assistant/laguntzailea.py-ri
    deitu eta emaitza JSON gisa itzuli. Gainera, web/ karpetako orria zerbitzatzen du.

Endpointak:
    GET  /api/egoera      → MongoDB eta ereduaren egoera + bilduma bakoitzeko dokumentuak
    POST /api/galdera     → {"galdera": "..."}           → laguntzailea.galdetu()
    POST /api/baieztatu   → {"id": "...", "bai": true}   → laguntzailea.baieztatu()
    GET  /                → web/index.html
    GET  /docs            → APIaren dokumentazio automatikoa (FastAPI)

Exekutatu proiektuaren erroan:
    uvicorn api.zerbitzaria:app --reload
"""

from contextlib import asynccontextmanager
from pathlib import Path
from assistant.promptak import kontsulta_mezuak
from assistant.tresnak import TRESNAK
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from db.konexioa import client, get_db
from assistant.llm_bezeroa import chat_tresnekin, MODELO
from assistant.laguntzailea import galdetu, baieztatu

BILDUMAK = ["agencies", "routes", "services", "fares", "stations", "trips"]
WEB = Path(__file__).resolve().parent.parent / "web"


# ----- abiaraztea: eredua memorian kargatu (lehen galdera ez da 40 s motelago izango) -----

@asynccontextmanager
async def bizitza(app):
    try:
        print("⏳ Eredua berotzen...")
        chat_tresnekin(kontsulta_mezuak("kaixo"), TRESNAK)   # skill-a eta tresnak cachean
        print("✅ Eredua prest")
    except Exception as e:
        print(f"⚠️  Ezin izan da eredua berotu: {e}")
    yield


app = FastAPI(title="EuskoTransitAI", lifespan=bizitza)


# ----- eskaeren formatua (FastAPIk automatikoki balidatzen ditu) -----

class GalderaEskaera(BaseModel):
    galdera: str


class BaieztapenEskaera(BaseModel):
    id: str
    bai: bool


# ----- endpointak -----

@app.get("/api/egoera")
def egoera():
    """Alboko barrarako: konexioa, eredua eta dokumentu kopuruak."""
    try:
        client.admin.command("ping")
        db = get_db()
        kopuruak = {izena: db[izena].count_documents({}) for izena in BILDUMAK}
        return {"mongo": True, "eredua": MODELO, "bildumak": kopuruak}
    except Exception as e:
        return {"mongo": False, "eredua": MODELO, "errorea": str(e)}


@app.post("/api/galdera")
def galdera(eskaera: GalderaEskaera):
    """Galdera bat prozesatu. 'mota' gakoak esaten dio webari zer marraztu."""
    testua = eskaera.galdera.strip()
    if not testua:
        return {"mota": "errorea", "mezua": "Galdera hutsik dago."}
    return galdetu(testua)


@app.post("/api/baieztatu")
def baieztatu_aldaketa(eskaera: BaieztapenEskaera):
    """Zain dagoen aldaketa bat onartu edo baztertu, bere id-arekin."""
    return baieztatu(eskaera.id, eskaera.bai)


# ----- web orria (BUKAERAN: lehenik /api/... bideak, gero gainerakoa) -----

if WEB.exists():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")