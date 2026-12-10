"""
promptak.py — LLMari bidaltzen zaizkion mezuak prestatu.

Ardura:
    SKILL.md irakurri (laguntzaileak tresnak nola erabili behar dituen) eta
    galdera bakoitzerako mezuak prestatu: sistema-mezua (skill-a) + uneko ordua + galdera.

Sarrera:  erabiltzailearen galdera (str)
Irteera:  mezuen zerrenda [{"role": ..., "content": ...}]

Nork erabiltzen du:   kontsulta_sortzailea.py
"""

from datetime import datetime
from pathlib import Path

SKILL = (Path(__file__).parent / "SKILL.md").read_text(encoding="utf-8")

EGUNAK = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def orain():
    """Uneko ordua, LLMak "hurrengo trena" bezalako galderak uler ditzan."""
    une = datetime.now()
    segundoak = une.hour * 3600 + une.minute * 60
    return f"[Ahora: {EGUNAK[une.weekday()]} {une:%Y-%m-%d %H:%M} = {segundoak} s]"


def kontsulta_mezuak(galdera):
    """Sistema-mezua (skill-a) + erabiltzailearen galdera, uneko orduarekin."""
    return [
        {"role": "system", "content": SKILL},
        {"role": "user", "content": f"{orain()}\n{galdera}"},
    ]


if __name__ == "__main__":
    mezuak = kontsulta_mezuak("¿Qué trenes pasan por Zarautz?")
    print(mezuak[-1]["content"])
    karaktereak = sum(len(m["content"]) for m in mezuak)
    print(f"\n~{karaktereak} karaktere (~{karaktereak // 3} token)")
