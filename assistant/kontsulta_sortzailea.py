"""
kontsulta_sortzailea.py — Galdera LLMari bidali, tresnekin (tool calling).

Ardura:
    Galdera + skill-a + tresnak LLMari bidali. LLMak erabakitzen du:
      - tresna bat deitu (kontsultatu / aldatu / ezabatu) → eragiketa bat itzultzen dugu
      - tresnarik ez (Euskotreni buruzkoa ez bada) → testua itzultzen dugu

Sarrera:  erabiltzailearen galdera (str)
Irteera:  Deia(eragiketa, testua, mezuak)
            eragiketa: dict {"operazioa", "bilduma", ...} edo None
            testua:    ereduaren testua, tresnarik erabili ez badu
            mezuak:    elkarrizketa osoa (tresnaren emaitza gero gehitzeko)

Nork erabiltzen du:   laguntzailea.py
"""

import json
from collections import namedtuple

from assistant.llm_bezeroa import chat, chat_tresnekin
from assistant.promptak import kontsulta_mezuak
from assistant.tresnak import TRESNAK, eragiketa_bihurtu

Deia = namedtuple("Deia", ["eragiketa", "testua", "mezuak", "tresna"])


def sortu_kontsulta(galdera, modeloa=None):
    
    """Galdera LLMari bidali tresnekin. Ereduak tresna bat deitu badu, eragiketa itzultzen du."""
    mezuak = kontsulta_mezuak(galdera)
    mezua = chat_tresnekin(mezuak, TRESNAK, modeloa)


    if not mezua.tool_calls:
        return Deia(None, mezua.content, mezuak, None)

    if not mezua.tool_calls:
        return Deia(None, mezua.content, mezuak, None)

    deia = mezua.tool_calls[0]            # tresna bakarra galdera bakoitzeko
    izena = deia.function.name
    eragiketa = eragiketa_bihurtu(izena, deia.function.arguments)

    # ereduaren mezua (tresna-deiarekin) elkarrizketan gorde, gero emaitza gehitzeko
    mezuak = mezuak + [{
        "role": "assistant",
        "content": mezua.content or "",
        "tool_calls": [{"function": {"name": izena, "arguments": deia.function.arguments}}],
    }]
    return Deia(eragiketa, None, mezuak, izena)


def erantzuna_idatzi(deia, emaitzak, modeloa=None):
    """Tresnaren emaitza LLMari itzuli, eta honek erantzuna idazten du datu horiekin bakarrik."""
    mezuak = deia.mezuak + [{
        "role": "tool",
        "tool_name": deia.tresna,
        "content": json.dumps(emaitzak, ensure_ascii=False, default=str),
    }]
    # Tresnak berriro bidaltzen ditugu (ez ditu erabiliko): horrela promptaren hasiera
    # (skill-a + tresnak) beti berdina da eta Ollamak cachean gordeta dauka → ~8 s azkarrago.
    mezua = chat_tresnekin(mezuak, TRESNAK, modeloa)
    if mezua.content:
        return mezua.content
    return chat(mezuak, temperature=0, modeloa=modeloa)   # badaezpada: tresnarik gabe


if __name__ == "__main__":
    probak = [
        "Zenbat geltoki daude Donostian?",
        "¿Cuánto cuesta ir de la zona 2 a la 3?",
        "Borra la tarifa de la zona 2 a la 41",
        "¿Quién ganó el último mundial?",
    ]
    for galdera in probak:
        deia = sortu_kontsulta(galdera)
        print(f"\n❓ {galdera}")
        if deia.eragiketa:
            print(f"🔧 {deia.tresna}:", json.dumps(deia.eragiketa, ensure_ascii=False))
        else:
            print("💬", deia.testua)
