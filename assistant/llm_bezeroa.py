"""
llm_bezeroa.py — Ollamako ereduarekin hitz egiteko bezeroa.

Ardura:
    LLMari mezuak bidali eta haren erantzuna testu gisa itzuli.

Sarrera:  mezuen zerrenda [{"role": ..., "content": ...}]
Irteera:  ereduaren erantzuna (str)

Nork erabiltzen du:   kontsulta_sortzailea.py, api/zerbitzaria.py
"""

import os
from dotenv import load_dotenv
from ollama import Client

load_dotenv()

MODELO = os.getenv("LLM_MODEL", "qwen3:8b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

cliente = Client(host=OLLAMA_URL)   # behin sortzen da eta berrerabiltzen da


def _neurtu(respuesta):
    """Zenbat denbora behar izan duen ereduak (prompta irakurtzen eta erantzuna idazten)."""
    print("prompt:", respuesta.prompt_eval_count, "tokens,", (respuesta.prompt_eval_duration or 0) / 1e9, "s",
          "| salida:", respuesta.eval_count, "tokens,", (respuesta.eval_duration or 0) / 1e9, "s")


def chat(mensajes, formato=None, temperature=0, modeloa=None):
    """Mezuen zerrenda bat ereduari bidali eta erantzunaren testua itzultzen du."""
    respuesta = cliente.chat(
        model=modeloa or MODELO,
        messages=mensajes,
        keep_alive="60m",
        think=False,        # arrazoiketa ikusgairik gabe → azkarrago
        format=formato,
        options={"temperature": temperature, "num_ctx": 10240},
    )
    _neurtu(respuesta)
    return respuesta.message.content   # testua bakarrik


def chat_tresnekin(mensajes, tresnak, modeloa=None):
    """
    Mezuak eta tresnak (tools) ereduari bidali. Mezu osoa itzultzen du:
    mezua.tool_calls → ereduak deitu nahi dituen tresnak (edo None)
    mezua.content    → testua, tresnarik erabiltzen ez badu
    """
    respuesta = cliente.chat(
        model=modeloa or MODELO,
        messages=mensajes,
        tools=tresnak,
        keep_alive="60m",
        think=False,
        options={"temperature": 0, "num_ctx": 10240},
    )
    _neurtu(respuesta)
    return respuesta.message


def chat_stream(mensajes, temperature=0.3):
    """chat() bezala, baina erantzuna zatika itzultzen du (streaming)."""
    zatiak = cliente.chat(
        model=MODELO,
        messages=mensajes,
        keep_alive="60m",
        think=False,
        stream=True,
        options={"temperature": temperature, "num_ctx": 8192},
    )
    for zatia in zatiak:
        yield zatia.message.content


if __name__ == "__main__":
    import json

    # sistema-mezuen proba
    print(chat([
        {"role": "system", "content": (
            "Eres un asistente amable. "
            "Responde SIEMPRE en castellano, aunque el usuario escriba en euskera u otro idioma. "
            "Contesta a lo que te pregunta, no repitas su mensaje."
        )},
        {"role": "user", "content": "kaixo, zer moduz?"},
    ]))

    # JSON erantzunaren proba
    texto = chat([
        {"role": "user", "content": "Devuelve un json con un claves 'ciudad' y 'pais' para Bilbao."}],
        formato="json",
    )
    print(texto)
    print(json.loads(texto))    # honek errorerik ematen ez badu, JSONa baliozkoa da.
