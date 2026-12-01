"""
query_generator.py — Traduce la petición en lenguaje natural a un pipeline de MongoDB.

Responsabilidad:
    Recibe el texto del usuario y el esquema de la BD, llama al LLM y devuelve
    la operación a ejecutar (aggregate / update / delete) como dict.

Entrada:  str con la petición del usuario
Salida:   dict {"tipo": "aggregate"|"update"|"delete", "coleccion": str, "pipeline": list}

Usa:      llm_client.py, prompts.py
Lo usa:   ui/app.py

TODO:
    - [ ] Prompt con ejemplos (few-shot)
    - [ ] Reintentar si el LLM devuelve JSON inválido
"""