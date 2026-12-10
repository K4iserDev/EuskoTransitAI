"""
mapa.py — Kontsulta baten emaitzetatik mapako puntuak atera (LLMrik gabe).

Ardura:
    MongoDBren emaitzetan geltokiak bilatu (station_id, station_name, name, _id...),
    bere koordenatuak `stations` bildumatik hartu eta webak Leaflet-ekin marrazteko
    datuak itzuli. Pipeline-a $geoNear-ekin hasten bada, zentroa eta erradioa ere bai.

Sarrera:  eragiketa (dict) eta emaitzak (list, JSON segurua)
Irteera:  {"puntuak": [{izena, lat, lon, distantzia_m}], "zentroa": [lat, lon] | None,
           "erradioa_m": int | None}   edo None (geltokirik ez badago)

Nork erabiltzen du:   laguntzailea.py
Proba:                python3 -m assistant.mapa
"""

from db.konexioa import get_db

GAKO_ID = {"station_id", "to_station_id", "_id"}
GAKO_IZENA = {"station_name", "name", "geltokia", "izena"}
GEHIENEZ = 60            # marka gehiegi ez marrazteko


def _bildu(balioa, idak, izenak, distantziak):
    """Emaitzak errekurtsiboki arakatu eta geltoki izan daitezkeen balioak bildu."""
    if isinstance(balioa, list):
        for elementua in balioa:
            _bildu(elementua, idak, izenak, distantziak)
    elif isinstance(balioa, dict):
        izena = None
        for gakoa, b in balioa.items():
            if isinstance(b, str):
                if gakoa in GAKO_ID:
                    idak.add(b)
                    izenak.add(b)            # $group-en ondoren _id izena izan daiteke
                if gakoa in GAKO_IZENA:
                    izenak.add(b)
                    izena = b
            else:
                _bildu(b, idak, izenak, distantziak)
        if izena and isinstance(balioa.get("distantzia_m"), (int, float)):
            distantziak[izena] = round(balioa["distantzia_m"])


def _geo_zentroa(eragiketa):
    """Pipeline-aren lehen etapa $geoNear bada: (zentroa [lat, lon], erradioa metrotan)."""
    pipeline = eragiketa.get("pipeline") or []
    if not pipeline or "$geoNear" not in pipeline[0]:
        return None, None
    geo = pipeline[0]["$geoNear"]
    koord = (geo.get("near") or {}).get("coordinates")
    zentroa = [koord[1], koord[0]] if koord and len(koord) == 2 else None   # GeoJSON [lon, lat] → [lat, lon]
    return zentroa, geo.get("maxDistance")


def mapako_datuak(eragiketa, emaitzak):
    """Mapan marrazteko datuak, edo None emaitzetan geltokirik ez badago."""
    if eragiketa.get("operazioa") != "aggregate":
        return None

    idak, izenak, distantziak = set(), set(), {}
    _bildu(emaitzak, idak, izenak, distantziak)
    if not idak and not izenak:
        return None

    geltokiak = get_db().stations.find(
        {"$or": [{"_id": {"$in": list(idak)}}, {"name": {"$in": list(izenak)}}]},
        {"name": 1, "location": 1},
    ).limit(GEHIENEZ)

    puntuak = []
    for g in geltokiak:
        lon, lat = g["location"]["coordinates"]
        puntuak.append({
            "izena": g["name"],
            "lat": lat,
            "lon": lon,
            "distantzia_m": distantziak.get(g["name"]),
        })

    if not puntuak:
        return None

    zentroa, erradioa = _geo_zentroa(eragiketa)
    return {"puntuak": puntuak, "zentroa": zentroa, "erradioa_m": erradioa}


if __name__ == "__main__":
    import json

    # 1. Izenak dituzten emaitzak (adib. "Zein geltoki daude Donostian?")
    print(json.dumps(mapako_datuak(
        {"operazioa": "aggregate", "pipeline": []},
        [{"name": "Amara-Donostia"}, {"name": "Anoeta-Donostia"}],
    ), ensure_ascii=False, indent=2))

    # 2. Geltokirik gabeko emaitza (adib. prezio bat) → None
    print(mapako_datuak({"operazioa": "aggregate", "pipeline": []}, [{"price": 2.2}]))