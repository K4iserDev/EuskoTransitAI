# Arkitektura
 
## 1. Datuen karga (behin)
```mermaid
flowchart LR
    A[data/raw] --> B[datuak_kargatu.py] --> C[(MongoDB)]
```
 
## 2. Galdera baten fluxua
```mermaid
flowchart TD
    A[👤 Erabiltzailea] --> B[aplikazioa.py]
    B --> C[kontsulta_sortzailea.py<br>LLMak kontsulta sortzen du]
    C --> D{balidatzailea.py}
    D -->|aldaketa bada| E{Baieztapena?}
    E -->|bai| F
    D -->|kontsulta bada| F[exekutatzailea.py]
    F --> G[(MongoDB)]
    G --> H[LLMak erantzuna idazten du]
    H --> B
    F -.->|galdera eta agregazioa gorde| I[erregistroa.py]
```
 
## 3. Eragiketak
 
| Erabiltzaileak eskatzen duena | `operazioa` | Baieztapena? |
|---|---|---|
| Galdetu / bilatu | `aggregate` | Ez (irakurri bakarrik) |
| Gehitu | `insert` | **Bai** |
| Aldatu | `update` | **Bai** |
| Ezabatu | `delete` | **Bai** |
| Euskotrenekin zerikusirik ez | `ez_dagokio` | — |
 
Kontsulta guztiak `aggregate` dira (`find` ez da erabiltzen): formatu bakarra, balidatzaile errazagoa, eta erregistroan beti agregazio bat gordetzen da.
 
## 4. LLMaren JSON formatua (kontratua)
 
LLMak beti JSON objektu bat itzultzen du. Eremu komunak: `operazioa`, `bilduma` eta `azalpena`.
 
**Galdetu**
```json
{
  "operazioa": "aggregate",
  "bilduma": "trips",
  "pipeline": [ {"$match": {"route_short_name": "E1"}}, {"$count": "kopurua"} ],
  "azalpena": "E1 linearen bidaiak zenbatu"
}
```
 
**Gehitu**
```json
{
  "operazioa": "insert",
  "bilduma": "fares",
  "dokumentua": { "_id": "999", "price": 3.5, "currency": "EUR", "origin_zone": "2", "destination_zone": "3" },
  "azalpena": "Tarifa berria gehitu 2 eta 3 zonen artean"
}
```
 
**Aldatu**
```json
{
  "operazioa": "update",
  "bilduma": "fares",
  "iragazkia": { "origin_zone": "2", "destination_zone": "41" },
  "aldaketa": { "$set": { "price": 7.5 } },
  "azalpena": "2-41 tarifaren prezioa 7.5era aldatu"
}
```
 
**Ezabatu**
```json
{
  "operazioa": "delete",
  "bilduma": "trips",
  "iragazkia": { "route_short_name": "E4", "direction_id": 1 },
  "azalpena": "E4 linearen itzulerako bidaiak ezabatu"
}
```
 
**Ez dagokio**
```json
{
  "operazioa": "ez_dagokio",
  "azalpena": "Euskotreneko datuei buruzko galderak bakarrik erantzun ditzaket."
}
```
 
## 5. Arauak
 
- `azalpena` baieztapen-mezuan erakusten da, baita kaltetutako dokumentu kopurua ere. Kopurua ez du LLMak ematen: kodeak kalkulatzen du `iragazkia` erabiliz.
- `update` eta `delete` beti `iragazkia` batekin; hutsik badago, balidatzaileak baztertu egiten du.
- `insert` dokumentuak MongoDBren eskema-baliozkotzeak egiaztatzen ditu.
- `ez_dagokio` denean, mezua erakusten da eta ez da MongoDB ukitzen.
 