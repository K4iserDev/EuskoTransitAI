# Asistente en lenguaje natural para MongoDB — Euskotren

## Pasos

1. Clonar el repo:

   ```bash
   git clone https://github.com/K4iserDev/Proiektua.git
   cd Proiektua
   ```
2. Crear el `.env` y rellenarlo:

   ```bash
   cp .env.example .env
   ```
3. Levantar MongoDB y Ollama:

   ```bash
   docker compose up -d
   ```
4. Instalar dependencias:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
5. Cargar los datos:

   ```bash
   python -m etl.load
   ```
6. Lanzar la app:

   ```bash
   streamlit run ui/app.py
   ```
