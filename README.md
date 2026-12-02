# MongoDBrako hizkuntza naturaleko laguntzailea — Euskotren

## Urratsak

1. Biltegia klonatu:

   ```bash
   git clone https://github.com/K4iserDev/Proiektua.git
   cd Proiektua
   ```
2. `.env` fitxategia sortu eta bete:

   ```bash
   cp .env.example .env
   ```
3. MongoDB eta Ollama abiarazi:

   ```bash
   docker compose up -d
   ```
4. Mendekotasunak instalatu:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
5. Datuak kargatu:

   ```bash
   python -m etl.datuak_kargatu
   ```
6. Aplikazioa abiarazi:

   ```bash
   streamlit run ui/aplikazioa.py
   ```
