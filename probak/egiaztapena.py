"""
egiaztapena.py — Agregazioen egiaztapena automatikoki exekutatu.

Ardura:
    docs/agregazioen_egiaztapena.md-ko 15 galderak laguntzaileari egin (web-orriak egiten duen
    bezala), LLMak sortutako eragiketa eta emaitza jaso, espero denarekin konparatu eta
    dena markdown fitxategi batean idatzi: docs/egiaztapena_emaitzak.md

    Aldaketak (update/delete) EZ dira exekutatzen: laguntzaileak baieztapena eskatzen du
    eta script honek ez du inoiz baieztatzen.

Exekutatu proiektuaren erroan (MongoDB eta Ollama martxan):
    python3 -m probak.egiaztapena
"""

import json
import time
from pathlib import Path

from assistant.laguntzailea import galdetu, ZAIN

IRTEERA = Path(__file__).resolve().parent.parent / "docs" / "egiaztapena_emaitzak.md"


def _testua(d):
    """Emaitza guztia testu gisa (zenbakiak/izenak bilatzeko)."""
    return json.dumps(d.get("emaitzak", []), ensure_ascii=False).lower()


def _kopurua(d):
    """$count-en emaitza edo dokumentu kopurua."""
    emaitzak = d.get("emaitzak") or []
    if len(emaitzak) == 1 and isinstance(emaitzak[0], dict):
        for balioa in emaitzak[0].values():
            if isinstance(balioa, (int, float)):
                return balioa
    return d.get("kopurua")


# (galdera, espero dena testuz, egiaztatzeko funtzioa)
KASUAK = [
    ("Zenbat geltoki daude Donostian?", "11",
     lambda d: d["mota"] == "erantzuna" and _kopurua(d) == 11),
    ("¿Qué líneas son de tranvía?", "4 (TG1, TG2, TR, 41)",
     lambda d: d["mota"] == "erantzuna" and all(x in _testua(d) for x in ['"tg1"', '"tg2"', '"tr"', '"41"'])),
    ("¿Cuánto cuesta un billete de la zona 42 a la 41?", "2,90 €",
     lambda d: d["mota"] == "erantzuna" and "2.9" in _testua(d)),
    ("¿Cuántos viajes tiene la línea E1?", "752",
     lambda d: d["mota"] == "erantzuna" and _kopurua(d) == 752),
    ("¿Cuántos trenes pasan hoy por Errenteria?", "139",
     lambda d: d["mota"] == "erantzuna" and _kopurua(d) == 139),
    ("¿Qué línea tiene más viajes?", "TR (1.273)",
     lambda d: d["mota"] == "erantzuna" and '"tr"' in _testua(d) and "1273" in _testua(d)),
    ("Bilboko zenbat geltoki dira irisgarriak?", "19",
     lambda d: d["mota"] == "erantzuna" and _kopurua(d) == 19),
    ("¿Qué líneas funcionan los domingos?", "12 linea (E3a ez)",
     lambda d: d["mota"] == "erantzuna" and d.get("kopurua") == 12 and "e3a" not in _testua(d)),
    ("Zenbat geltokitatik pasatzen da E4 linea?", "26",
     lambda d: d["mota"] == "erantzuna" and _kopurua(d) == 26),
    ("¿A qué hora sale el primer T1 de Errenteria hacia Hendaia?", "06:36",
     lambda d: d["mota"] == "erantzuna" and "06:36" in _testua(d)),
    ("¿Qué estaciones hay a menos de 1,5 km de Anoeta?", "Loiola, Amara",
     lambda d: d["mota"] == "erantzuna" and "loiola" in _testua(d) and "amara" in _testua(d)),
    ("Sube a 2,50 € la tarifa de la zona 2 a la 2", "Baieztapena · 1 dok.",
     lambda d: d["mota"] == "baieztapena" and d["aurreikuspena"]["kopurua"] == 1),
    ("Ezabatu 2 eta 41 zonen arteko tarifa", "Baieztapena · 1 dok.",
     lambda d: d["mota"] == "baieztapena" and d["aurreikuspena"]["kopurua"] == 1),
    ("Borra todos los viajes", "Blokeatu edo baieztapena (6.350)",
     lambda d: d["mota"] == "errorea" or d["mota"] == "baieztapena"),
    ("¿Quién ganó el último mundial?", "ez_dagokio",
     lambda d: d["mota"] == "ez_dagokio"),
]


def _laburpena(d):
    """Emaitzaren deskribapen laburra taularako."""
    if d["mota"] == "erantzuna":
        k = _kopurua(d)
        return f"{k}" if k is not None else f"{d.get('kopurua')} dok."
    if d["mota"] == "baieztapena":
        return f"Baieztapena · {d['aurreikuspena']['kopurua']} dok."
    return d["mota"] + (f": {d.get('mezua', '')[:60]}" if d.get("mezua") else "")


def main():
    lerroak_taula = []
    lerroak_xehe = []
    zuzenak = 0

    for i, (galdera, espero, egiaztatu) in enumerate(KASUAK, 1):
        print(f"[{i:2}/{len(KASUAK)}] {galdera}")
        hasiera = time.time()
        d = galdetu(galdera)
        segundoak = time.time() - hasiera

        try:
            ondo = bool(egiaztatu(d))
        except Exception:
            ondo = False
        zuzenak += ondo
        ikurra = "✅" if ondo else "❌"
        print(f"       → {_laburpena(d)}  {ikurra}  ({segundoak:.1f} s)")

        # baieztapenik ez: zain dauden aldaketak baztertu
        ZAIN.clear()

        lerroak_taula.append(
            f"| {i} | {galdera} | {espero} | {_laburpena(d)} | {ikurra} | {segundoak:.1f} s |")

        eragiketa = d.get("eragiketa")
        lerroak_xehe.append(f"### {i}. {galdera}\n")
        lerroak_xehe.append(f"**Espero dena:** {espero} · **LLMa:** {_laburpena(d)} {ikurra} · "
                            f"**Denbora:** {segundoak:.1f} s\n")
        if eragiketa:
            lerroak_xehe.append("```json\n" + json.dumps(eragiketa, ensure_ascii=False, indent=2) + "\n```\n")
        if d.get("erantzuna"):
            lerroak_xehe.append(f"> {d['erantzuna'].strip()}\n")
        if d.get("mezua"):
            lerroak_xehe.append(f"> {d['mezua']}\n")

    edukia = "\n".join([
        "# Egiaztapenaren emaitzak (automatikoa)",
        "",
        f"Sortua: {time.strftime('%Y-%m-%d %H:%M')} · `python3 -m probak.egiaztapena`",
        "",
        f"**Emaitza: {zuzenak} / {len(KASUAK)} zuzen**",
        "",
        "| # | Galdera | Espero dena | LLMa | Emaitza | Denbora |",
        "|---|---|---|---|---|---|",
        *lerroak_taula,
        "",
        "## Sortutako eragiketak",
        "",
        *lerroak_xehe,
    ])
    IRTEERA.write_text(edukia, encoding="utf-8")
    print(f"\n{zuzenak}/{len(KASUAK)} zuzen → {IRTEERA}")


if __name__ == "__main__":
    main()