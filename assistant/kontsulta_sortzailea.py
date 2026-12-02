"""
kontsulta_sortzailea.py — Hizkuntza naturaleko galdera MongoDB eragiketa bihurtzen du.

Ardura:
    Galdera jaso, LLMari mezuak bidali (promptak + llm_bezeroa) eta
    erantzuneko JSONa hiztegi bihurtu.

Sarrera:  erabiltzailearen galdera (str)
Irteera:  dict {"operazioa", "bilduma", "pipeline" | "iragazkia" | ..., "azalpena"}

Nork erabiltzen du:   ui/aplikazioa.py
"""

import json
from assistant.llm_bezeroa import chat
from assistant.promptak import kontsulta_mezuak


def sortu_kontsulta(galdera, saiakerak=2):
    """Galdera bat LLMari bidali eta eragiketa itzultzen du (dict)."""
    mezuak = kontsulta_mezuak(galdera)

    for saiakera in range(saiakerak):
        erantzuna = chat(mezuak, formato="json", temperature=0)
        try:
            return json.loads(erantzuna)
        except json.JSONDecodeError as e:
            # JSON txarra: errorea LLMari esan eta berriro saiatu
            mezuak = mezuak + [
                {"role": "assistant", "content": erantzuna},
                {"role": "user", "content": f"Ese JSON no es válido ({e}). Devuelve solo el JSON corregido."},
            ]

    raise ValueError("LLMak ez du JSON baliozkorik itzuli.")


if __name__ == "__main__":
    probak = [
        "¿Qué trenes pasan por Zarautz?",
        "Zenbat geltoki daude Donostian?",
        "¿Cuánto cuesta ir de la zona 2 a la 3?",
        "Borra la tarifa de la zona 2 a la 41",
        "¿Quién ganó el último mundial?",
    ]
    for galdera in probak:
        print(f"\n❓ {galdera}")
        print(json.dumps(sortu_kontsulta(galdera), ensure_ascii=False, indent=2))