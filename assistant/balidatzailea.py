"""
balidatzailea.py — LLMak sortutako eragiketa segurua eta zuzena den egiaztatzen du.

Ardura:
    MongoDBn ezer exekutatu AURRETIK, eragiketa egiaztatu:
    bilduma baimendua, eragiketa baimendua, derrigorrezko eremuak
    eta operadore arriskutsurik ez.

Sarrera:  dict (kontsulta_sortzailea.sortu_kontsulta()-ren emaitza)
Irteera:  dict bera, zuzena bada. Bestela BalidazioErrorea jaurtitzen du.

Nork erabiltzen du:   laguntzailea.py
"""

BILDUMAK = {"agencies", "routes", "stations", "trips", "services", "fares"}
ERAGIKETAK = {"aggregate", "insert", "update", "delete", "ez_dagokio"}

# aggregate-n baimendutako faseak
FASEAK = {"$match", "$project", "$group", "$sort", "$limit", "$skip", "$unwind",
          "$count", "$lookup", "$addFields", "$set", "$replaceRoot","$replaceWith","$geoNear", "$sortByCount"}

# update-n baimendutako operadoreak
ALDAKETAK = {"$set", "$unset", "$inc", "$push", "$pull"}

# Inon agertu ezin diren operadoreak (kodea exekutatu edo datuak beste nonbait idazten dituzte)
DEBEKATUAK = {"$where", "$function", "$accumulator", "$out", "$merge"}


class BalidazioErrorea(Exception):
    """Eragiketa ez da baliozkoa edo ez da segurua."""


def _gakoak(objektua):
    """Hiztegi/zerrenda baten barruko gako guztiak itzultzen ditu (errekurtsiboki)."""
    if isinstance(objektua, dict):
        for gakoa, balioa in objektua.items():
            yield gakoa
            yield from _gakoak(balioa)
    elif isinstance(objektua, list):
        for elementua in objektua:
            yield from _gakoak(elementua)


def _hiztegi_ez_hutsa(eragiketa, eremua):
    balioa = eragiketa.get(eremua)
    if not isinstance(balioa, dict) or not balioa:
        raise BalidazioErrorea(f"'{eremua}' eremua falta da edo hutsik dago.")


def balidatu(eragiketa):
    """Eragiketa egiaztatzen du. Zuzena bada itzultzen du; bestela BalidazioErrorea."""
    if not isinstance(eragiketa, dict):
        raise BalidazioErrorea("Eragiketa ez da JSON objektu bat.")

    mota = eragiketa.get("operazioa")
    if mota not in ERAGIKETAK:
        raise BalidazioErrorea(f"'{mota}' eragiketa ez dago baimenduta.")

    if mota == "ez_dagokio":
        return eragiketa

    if eragiketa.get("bilduma") not in BILDUMAK:
        raise BalidazioErrorea(f"'{eragiketa.get('bilduma')}' bilduma ez da existitzen.")

    debekatuak = DEBEKATUAK.intersection(_gakoak(eragiketa))
    if debekatuak:
        raise BalidazioErrorea(f"Operadore debekatuak: {', '.join(debekatuak)}")

    if mota == "aggregate":
        pipeline = eragiketa.get("pipeline")
        if not isinstance(pipeline, list) or not pipeline:
            raise BalidazioErrorea("'pipeline' zerrenda bat izan behar da eta ez hutsik.")
        for fasea in pipeline:
            if not isinstance(fasea, dict) or len(fasea) != 1:
                raise BalidazioErrorea(f"Fase okerra: {fasea}")
            izena = next(iter(fasea))
            if izena not in FASEAK:
                raise BalidazioErrorea(f"'{izena}' fasea ez dago baimenduta.")

    elif mota == "insert":
        _hiztegi_ez_hutsa(eragiketa, "dokumentua")

    elif mota == "update":
        _hiztegi_ez_hutsa(eragiketa, "iragazkia")
        _hiztegi_ez_hutsa(eragiketa, "aldaketa")
        okerrak = set(eragiketa["aldaketa"]) - ALDAKETAK
        if okerrak:
            raise BalidazioErrorea(f"Aldaketa-operadore okerrak: {', '.join(okerrak)}")

    elif mota == "delete":
        _hiztegi_ez_hutsa(eragiketa, "iragazkia")

    return eragiketa


def aldaketa_da(eragiketa):
    """True eragiketak datuak aldatzen baditu (eta, beraz, baieztapena behar badu)."""
    return eragiketa.get("operazioa") in {"insert", "update", "delete"}


if __name__ == "__main__":
    probak = [
        ("Ona", {"operazioa": "aggregate", "bilduma": "trips",
                 "pipeline": [{"$match": {"route_short_name": "E1"}}, {"$count": "kopurua"}]}),
        ("Bilduma ez dago", {"operazioa": "aggregate", "bilduma": "users", "pipeline": [{"$match": {}}]}),
        ("$out debekatua", {"operazioa": "aggregate", "bilduma": "trips", "pipeline": [{"$out": "kopia"}]}),
        ("Delete iragazkirik gabe", {"operazioa": "delete", "bilduma": "trips", "iragazkia": {}}),
        ("Update okerra", {"operazioa": "update", "bilduma": "fares",
                           "iragazkia": {"_id": "1"}, "aldaketa": {"price": 5}}),
        ("$where ezkutuan", {"operazioa": "delete", "bilduma": "fares",
                             "iragazkia": {"$where": "this.price > 0"}}),
        ("Ez dagokio", {"operazioa": "ez_dagokio", "azalpena": "..."}),
    ]
    for izena, eragiketa in probak:
        try:
            balidatu(eragiketa)
            print(f"✅ {izena}: ondo")
        except BalidazioErrorea as e:
            print(f"❌ {izena}: {e}")
