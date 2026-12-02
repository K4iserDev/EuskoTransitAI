"""
llm_client.py — Cliente para hablar con el modelo de Ollama.

Responsabilidad:
    Enviar mensajes al LLM y devolver su respuesta en texto.

Entrada:  lista de mensajes [{"role": ..., "content": ...}]
Salida:   str con la respuesta del modelo

Lo usa:   query_generator.py, ui/app.py
"""

import os
from dotenv import load_dotenv
from ollama import Client

load_dotenv()

MODELO = os.getenv("LLM_MODEL", "qwen3:8b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

cliente = Client(host=OLLAMA_URL)   # se crea una vez y se reutiliza


def chat(mensajes, formato=None, temperature=0):
    """Envía una lista de mensajes al modelo y devuelve el texto de la respuesta."""
    respuesta = cliente.chat(
        model=MODELO,
        messages=mensajes,
        think=False,        # sin razonamiento visible → más rápido
        format=formato,
        options={"temperature": temperature}

    )
    return respuesta.message.content   # solo el texto


if __name__ == "__main__":
    import json

    # prueba mensajes del sistema
    print(chat([
        {"role": "system", "content": (
            "Eres un asistente amable. "
            "Responde SIEMPRE en castellano, aunque el usuario escriba en euskera u otro idioma. "
            "Contesta a lo que te pregunta, no repitas su mensaje."
        )},
        {"role": "user", "content": "kaixo, zer moduz?"},
    ]))

    # prueba respuesta en json
    texto = chat([
        {"role": "user", "content": "Devuelve un json con un claves 'ciudad' y 'pais' para Bilbao."}],
        formato="json",
    )
    print(texto)
    print(json.loads(texto))    # si esto no da error, el JSON es válido.