# MongoDBrako hizkuntza naturaleko laguntzailea — Euskotren

## Urratsak

1. Biltegia klonatu:

   ```bash
   git clone https://github.com/K4iserDev/EuskoTransitAI.git
   cd EuskoTransitAI
   ```
2. `.env` fitxategia sortu eta bete:

   ```bash
   cp .env.example .env
   ```
3. MongoDB eta Ollama abiarazi:

   ```bash
   docker compose up -d
   ```
   Ollama ordenagailuan instalatuta baduzu (11434 portua hartuta), abiarazi MongoDB bakarrik
   eta deskargatu eredua:
   ```bash
   docker compose up -d mongo
   ollama pull qwen3:8b
   ```

4. Mendekotasunak instalatu:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
5. Datu-basea prestatu (baliozkotzaileak eta indizeak) eta datuak kargatu:

   ```bash
   python -m db.bildumak_sortu
   python -m etl.datuak_kargatu
   ```
6. Aplikazioa abiarazi eta ireki http://localhost:8000:

   ```bash
   uvicorn api.zerbitzaria:app
   ```
7. Agregazioen egiaztapena exekutatu (15 galdera, emaitza `docs/egiaztapena_emaitzak.md`-n):

   ```bash
   python -m probak.egiaztapena
   ```