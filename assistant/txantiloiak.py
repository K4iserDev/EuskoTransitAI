"""
txantiloiak.py — Emaitza sinpleentzako erantzun azkarrak, LLMa berriro deitu gabe.

Ardura:
    Emaitza sinplea bada (zenbaki bat, izen bat edo izen-zerrenda laburra), erantzuna
    Python-en txantiloi batekin idazten da. Horrela bigarren LLM deia saihesten da
    (~3-13 s gutxiago). Emaitza konplexua bada, None itzultzen du eta LLMak idazten du.

Funtzioak:
    erantzun_azkarra(emaitzak) → str | None

Nork erabiltzen du:   laguntzailea.py
"""

MAX_ZERRENDA = 10       # hortik gora, LLMak laburtzen du


def _formatua(balioa):
    """2.9 → '2.90', 139 → '139', True → 'bai'."""
    if isinstance(balioa, bool):
        return "bai" if balioa else "ez"
    if isinstance(balioa, float):
        return f"{balioa:.2f}"
    return str(balioa)


def erantzun_azkarra(emaitzak):
    """Dokumentu bakoitzak balio sinple BAKARRA badu, erantzuna zuzenean idazten du."""
    if not emaitzak:
        return "Ez da emaitzarik aurkitu."
    if len(emaitzak) > MAX_ZERRENDA:
        return None

    balioak = []
    for dok in emaitzak:
        if len(dok) != 1:                                   # eremu bat baino gehiago → konplexua
            return None
        balioa = next(iter(dok.values()))
        if isinstance(balioa, (dict, list)):                # objektu habiaratuak → konplexua
            return None
        balioak.append(_formatua(balioa))

    if len(balioak) == 1:
        return f"Emaitza: {balioak[0]}"
    return f"{len(balioak)} emaitza: " + ", ".join(balioak)


if __name__ == "__main__":
    probak = [
        [{"kopurua": 139}],                                  # → Emaitza: 139
        [{"price": 2.9}],                                    # → Emaitza: 2.90
        [{"_id": "E1"}, {"_id": "E2"}, {"_id": "TR"}],       # → 3 emaitza: E1, E2, TR
        [],                                                  # → Ez da emaitzarik aurkitu.
        [{"name": "Loiola", "distantzia_m": 1054}],          # → None (LLMak idatziko du)
        [{"_id": {"ordua": "06:36", "helmuga": "Hendaia"}}], # → None
    ]
    for p in probak:
        print(p, "→", erantzun_azkarra(p))