"""
ereduak_konparatu.py — Zein eredu den egokiena: galdera berdinak eredu bakoitzari.

Eredu bakoitzeko neurtzen da:
    - tresna zuzena aukeratu duen (kontsultatu / aldatu / ezabatu / ezer ez)
    - argumentuak baliozkoak diren (balidatzailea)
    - kontsultek emaitzarik itzultzen duten (MongoDBn exekutatuta)
    - zenbat segundo behar dituen

Aldaketak (aldatu/ezabatu) EZ dira exekutatzen: tresna eta balidazioa bakarrik egiaztatzen dira.

Erabilera (proiektuaren erroan, Mongo eta Ollama martxan):
    docker exec -it ollama-nl-assistant ollama pull qwen3:4b      # probatu nahi diren ereduak
    python -m probak.ereduak_konparatu qwen3:8b qwen3:4b llama3.1:8b

Emaitza: pantailan eta docs/ereduen_konparaketa.md fitxategian.
"""

import sys
import time
from pathlib import Path

from assistant.kontsulta_sortzailea import sortu_kontsulta
from assistant.balidatzailea import balidatu, BalidazioErrorea
from assistant.exekutatzailea import exekutatu, ExekuzioErrorea

# (galdera, espero den tresna; None = tresnarik ez)
GALDERAK = [
    ("Zenbat geltoki daude Donostian?", "kontsultatu"),
    ("¿Qué líneas pasan por Amara?", "kontsultatu"),
    ("¿Cuánto cuesta un billete de la zona 2 a la 3?", "kontsultatu"),
    ("Estaciones de Bilbao accesibles en silla de ruedas", "kontsultatu"),
    ("¿Cuál es el próximo tren de Amara a Irun?", "kontsultatu"),
    ("Zein tren pasatzen dira orain Errenteriatik?", "kontsultatu"),
    ("¿Cuántos viajes tiene la línea E3?", "kontsultatu"),
    ("Cambia a 3 euros el precio de la zona 2 a la 3", "aldatu"),
    ("Borra los viajes de la línea E4 con dirección 1", "ezabatu"),
    ("¿Quién ganó el último mundial?", None),
]


def probatu(modeloa, galdera, espero):
    hasiera = time.time()
    try:
        deia = sortu_kontsulta(galdera, modeloa=modeloa)
    except Exception as e:
        return {"tresna": "ERROREA", "zuzena": False, "baliozkoa": False, "emaitzak": "-",
                "s": time.time() - hasiera, "oharra": str(e)[:60]}
    segundoak = time.time() - hasiera

    lerroa = {"tresna": deia.tresna or "—", "zuzena": deia.tresna == espero,
              "baliozkoa": True, "emaitzak": "-", "s": segundoak, "oharra": ""}
    if deia.eragiketa is None:
        return lerroa

    try:
        balidatu(deia.eragiketa)
    except BalidazioErrorea as e:
        lerroa.update(baliozkoa=False, oharra=str(e)[:60])
        return lerroa

    if deia.tresna == "kontsultatu":
        try:
            lerroa["emaitzak"] = exekutatu(deia.eragiketa)["kopurua"]
        except ExekuzioErrorea as e:
            lerroa.update(baliozkoa=False, oharra=str(e)[:60])
    return lerroa


def main(modeloak):
    taula = ["| Eredua | Galdera | Tresna | Zuzena | Baliozkoa | Emaitzak | Segundoak | Oharra |",
             "|---|---|---|---|---|---|---|---|"]
    laburpena = ["| Eredua | Tresna zuzena | Baliozkoa | Emaitzekin | Batez besteko s |",
                 "|---|---|---|---|---|"]

    for modeloa in modeloak:
        print(f"\n=== {modeloa}")
        sortu_kontsulta("kaixo", modeloa=modeloa)       # eredua memorian kargatu (ez da neurtzen)
        lerroak = []
        for galdera, espero in GALDERAK:
            l = probatu(modeloa, galdera, espero)
            lerroak.append(l)
            ikurra = "✅" if l["zuzena"] and l["baliozkoa"] else "❌"
            print(f"{ikurra} {l['s']:5.1f}s  {l['tresna']:11}  emaitzak={l['emaitzak']}  {galdera}  {l['oharra']}")
            taula.append(f"| {modeloa} | {galdera} | {l['tresna']} | {'✅' if l['zuzena'] else '❌'} | "
                         f"{'✅' if l['baliozkoa'] else '❌'} | {l['emaitzak']} | {l['s']:.1f} | {l['oharra']} |")

        n = len(lerroak)
        kontsultak = [l for l in lerroak if l["tresna"] == "kontsultatu" and l["baliozkoa"]]
        emaitzekin = sum(1 for l in kontsultak if isinstance(l["emaitzak"], int) and l["emaitzak"] > 0)
        laburpena.append(
            f"| {modeloa} | {sum(l['zuzena'] for l in lerroak)}/{n} | {sum(l['baliozkoa'] for l in lerroak)}/{n} | "
            f"{emaitzekin}/{len(kontsultak)} | {sum(l['s'] for l in lerroak) / n:.1f} |")

    edukia = ("# Ereduen konparaketa\n\n"
              f"{len(GALDERAK)} galdera eredu bakoitzeko. Aldaketak ez dira exekutatu.\n\n"
              "## Laburpena\n\n" + "\n".join(laburpena) +
              "\n\n## Xehetasuna\n\n" + "\n".join(taula) + "\n")
    fitxategia = Path("docs/ereduen_konparaketa.md")
    fitxategia.write_text(edukia, encoding="utf-8")
    print("\n" + "\n".join(laburpena))
    print(f"\n📄 {fitxategia}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["qwen3:8b"])
