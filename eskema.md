
# Arquitectura

## 1. Carga de datos (se ejecuta una vez)

```mermaid
flowchart LR
    A[data/raw<br>GTFS .txt] --> B[etl/load_data.py<br>transformar y anidar]
    S[db/setup_db.py<br>colecciones + validadores] --> D[(MongoDB)]
    B --> D
    I[db/index.py<br>índices] --> D
```

## 2. Flujo de una pregunta

```mermaid
flowchart TD
    U[👤 Usuario] -->|pregunta| UI[ui/app.py]
    UI --> QG[assistant/query_generator.py]
    P[prompts.py<br>esquema + ejemplos] --> QG
    QG <-->|mensajes / JSON| LLM[llm_client.py<br>Ollama]
    QG -->|operación JSON| V{validator.py<br>¿es segura?}
    V -->|no| UI
    V -->|find / aggregate| EX[executor.py]
    V -->|update / delete| C{¿El usuario<br>confirma?}
    C -->|no| UI
    C -->|sí| EX
    EX <--> DB[(MongoDB)]
    EX -->|resultados reales| R[llm_client.py<br>redactar respuesta]
    R --> UI
    QG -.-> LOG[logger.py<br>logs/queries.jsonl]
    EX -.-> LOG
```
