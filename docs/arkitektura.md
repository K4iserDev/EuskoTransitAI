# Arkitektura

## 1. Osagaiak

| Zatia | Fitxategia | Zer egiten du |
|---|---|---|
| Datu-basea | MongoDB (Docker) | Euskotreneko GTFS datuak, 6 bildumatan |
| Karga | `etl/datuak_kargatu.py` | GTFS → dokumentu habiaratuak → MongoDB |
| LLMa | Ollama (Docker), `qwen3:8b` | Tresnak aukeratu eta erantzuna idatzi |
| Skill-a | `assistant/SKILL.md` | LLMari tresnak nola erabili azaltzen dio: eskema, arauak, adibideak |
| Tresnak | `assistant/tresnak.py` | `kontsultatu`, `aldatu`, `ezabatu` |
| Segurtasuna | `assistant/balidatzailea.py` | Tresnaren argumentuak egiaztatu exekutatu aurretik |
| Exekuzioa | `assistant/exekutatzailea.py` | MongoDBn exekutatu; aldaketetan, aurreikuspena |
| Erregistroa | `assistant/erregistroa.py` | Galdera eta agregazio bakoitza `logs/queries.jsonl`-n |
| Interfazea | `api/zerbitzaria.py` + `web/` | FastAPI + web orria |

## 2. Galdera baten fluxua (tool calling)

```mermaid
flowchart TD
    A[👤 Erabiltzailea] --> B[web + API]
    B --> C[LLMa + SKILL.md + tresnak]
    C -->|tresnarik ez| B
    C -->|tresna-deia| D{balidatzailea}
    D -->|kontsultatu| F[exekutatzailea]
    D -->|aldatu / ezabatu| E{Baieztapena?}
    E -->|bai| F
    F --> G[(MongoDB)]
    G -->|tresnaren emaitza| H[LLMak erantzuna idazten du]
    H --> B
    F -.->|galdera eta agregazioa gorde| I[erregistroa]
```

1. Galdera LLMari bidaltzen zaio, **skill-a** (sistema-mezua) eta **tresnen** definizioarekin.
2. LLMak erabakitzen du zein tresna deitu eta zein argumenturekin (adib. `kontsultatu(bilduma="trips", pipeline=[...])`).
   Euskotreni buruzkoa ez bada, ez du tresnarik deitzen eta testuz erantzuten du.
3. Kodeak argumentuak **balidatzen** ditu.
4. `kontsultatu` → zuzenean exekutatzen da. `aldatu` / `ezabatu` → erabiltzaileari **baieztapena** eskatzen zaio,
   kaltetutako dokumentu kopuruarekin.
5. Tresnaren emaitza LLMari itzultzen zaio (`role: tool`), eta honek erantzuna idazten du **datu horiekin bakarrik**.

## 3. Tresnak

| Tresna | MongoDB | Baieztapena? |
|---|---|---|
| `kontsultatu(bilduma, pipeline, azalpena)` | `aggregate` | Ez |
| `aldatu(bilduma, iragazkia, aldaketa, azalpena)` | `update_many` | **Bai** |
| `ezabatu(bilduma, iragazkia, azalpena)` | `delete_many` | **Bai** |

## 4. Segurtasun-geruzak

1. **Skill-a**: LLMari zer egin behar duen eta zer ez esaten dio.
2. **Tresnen eskema**: bilduma baimenduak bakarrik (`enum`), derrigorrezko eremuak.
3. **Balidatzailea**: agregazio-fase baimenduak, `$where`/`$function`/`$out`/`$merge` debekatuta, iragazki hutsik ez.
4. **Baieztapena**: aldaketa guztiak erabiltzaileak onartu behar ditu.
5. **MongoDBren eskema-baliozkotzea** (`db/schemas/`).

## 5. Ereduaren aukeraketa

`probak/ereduak_konparatu.py`-k galdera berdinak eredu bakoitzari egiten dizkio eta emaitza
`docs/ereduen_konparaketa.md`-n gordetzen du (tresna zuzena, baliozkotasuna, emaitzak eta denbora).
