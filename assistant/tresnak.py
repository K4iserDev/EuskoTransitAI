"""
tresnak.py — LLMak erabil ditzakeen tresnak (tools / function calling).

Ardura:
    1. TRESNAK: tresnen definizioa, Ollamari bidaltzeko (izena, deskribapena, parametroak).
    2. eragiketa_bihurtu(): LLMaren tresna-deia barneko eragiketa formatura bihurtu,
       balidatzaileak eta exekutatzaileak ulertzen dutena.

Tresnak:
    kontsultatu(bilduma, pipeline, azalpena)          → aggregate   (baieztapenik gabe)
    aldatu(bilduma, iragazkia, aldaketa, azalpena)    → update      (baieztapenarekin)
    ezabatu(bilduma, iragazkia, azalpena)             → delete      (baieztapenarekin)

Nork erabiltzen du:   kontsulta_sortzailea.py
"""

import json

BILDUMAK = ["agencies", "routes", "stations", "trips", "services", "fares"]

_BILDUMA = {"type": "string", "enum": BILDUMAK, "description": "MongoDB bilduma"}
_AZALPENA = {"type": "string", "description": "Eragiketaren azalpen laburra euskaraz"}

TRESNAK = [
    {
        "type": "function",
        "function": {
            "name": "kontsultatu",
            "description": "MongoDBn agregazio bat exekutatu datuak irakurtzeko (ez du ezer aldatzen).",
            "parameters": {
                "type": "object",
                "properties": {
                    "bilduma": _BILDUMA,
                    "pipeline": {"type": "array", "items": {"type": "object"},
                                 "description": "MongoDB agregazio-pipelinea"},
                    "azalpena": _AZALPENA,
                },
                "required": ["bilduma", "pipeline", "azalpena"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "aldatu",
            "description": "Iragazkia betetzen duten dokumentuak aldatu. Erabiltzaileari baieztapena eskatuko zaio.",
            "parameters": {
                "type": "object",
                "properties": {
                    "bilduma": _BILDUMA,
                    "iragazkia": {"type": "object", "description": "Zein dokumentu aldatu"},
                    "aldaketa": {"type": "object", "description": "Aldaketa, adib. {\"$set\": {...}}"},
                    "azalpena": _AZALPENA,
                },
                "required": ["bilduma", "iragazkia", "aldaketa", "azalpena"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "ezabatu",
            "description": "Iragazkia betetzen duten dokumentuak ezabatu. Erabiltzaileari baieztapena eskatuko zaio.",
            "parameters": {
                "type": "object",
                "properties": {
                    "bilduma": _BILDUMA,
                    "iragazkia": {"type": "object", "description": "Zein dokumentu ezabatu"},
                    "azalpena": _AZALPENA,
                },
                "required": ["bilduma", "iragazkia", "azalpena"],
            },
        },
    },
]

# tresnaren izena → barneko eragiketa
_ERAGIKETAK = {"kontsultatu": "aggregate", "aldatu": "update", "ezabatu": "delete"}


def _json(balioa):
    """Eredu batzuek objektuak testu gisa bidaltzen dituzte: '{"a": 1}' → {"a": 1}."""
    if isinstance(balioa, str):
        try:
            return json.loads(balioa)
        except json.JSONDecodeError:
            return balioa
    return balioa


def eragiketa_bihurtu(izena, argumentuak):
    """Tresna-dei bat {"operazioa", "bilduma", ...} formatura bihurtzen du."""
    if izena not in _ERAGIKETAK:
        raise ValueError(f"'{izena}' tresna ez da existitzen.")
    eragiketa = {"operazioa": _ERAGIKETAK[izena]}
    for gakoa, balioa in (argumentuak or {}).items():
        eragiketa[gakoa] = _json(balioa)
    return eragiketa
