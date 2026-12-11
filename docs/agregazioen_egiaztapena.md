# Agregazioen egiaztapena

Laguntzaileak sortutako agregazioak eskuz egiaztatzen ditugu: galdera bakoitzerako
**emaitza zuzena** aldez aurretik kalkulatu dugu (mongosh-en, eskuz idatzitako agregazioarekin),
eta LLMak sortutakoarekin konparatzen dugu.

## Metodologia

1. Galdera bakoitzerako agregazio zuzena eskuz idatzi eta `mongosh`-en exekutatu → **espero den emaitza**.
2. Galdera web-orrian egin. LLMak sortutako eragiketa `logs/queries.jsonl`-en gordetzen da
   (galdera, pipeline-a, emaitza kopurua, denbora).
3. Bi emaitzak konparatu: ✅ zuzena · ⚠️ zati batean zuzena · ❌ okerra.
4. Okerra bada: zergatik huts egin duen aztertu eta, ahal bada, prompta (`assistant/SKILL.md`) zuzendu.

**Ingurunea:** qwen3:8b (Ollama, CPU), `temperature = 0`, tool calling (`kontsultatu`, `aldatu`, `ezabatu`).
**Data:** 2026-12-10 eta 11 (osteguna eta ostirala) (GTFS datuak: 2026-12-01 – 2026-12-30).

> Espero diren emaitzak GTFS jatorrizko fitxategietatik ere kalkulatu dira, bi bideek bat egiten dutela egiaztatzeko.

---

## Laburpena

| #  | Galdera                                                      | Mota                     | Espero dena                      | LLMa     | Emaitza                 |
| -- | ------------------------------------------------------------ | ------------------------ | -------------------------------- | -------- | ----------------------- |
| 1  | Zenbat geltoki daude Donostian?                              | Zenbaketa                | 11                               | 11 | ✅ |
| 2  | ¿Qué líneas son de tranvía?                              | Iragazkia                | 4 (TG1, TG2, TR, 41)             | 4 | ✅ |
| 3  | ¿Cuánto cuesta un billete de la zona 42 a la 41?           | Tarifa                   | 2,90 €                          | 2,90 € | ✅ |
| 4  | ¿Cuántos viajes tiene la línea E1?                        | Zenbaketa                | 752                              | 752 | ✅ |
| 5  | ¿Cuántos trenes pasan hoy por Errenteria?                  | `$lookup` + data       | 139                              | 139 | ❌ → ✅ (prompta zuzendu ondoren) |
| 6  | ¿Qué línea tiene más viajes?                             | `$group` + `$sort`   | TR (1.273)                       | TR (1.273) | ✅ |
| 7  | Bilboko zenbat geltoki dira irisgarriak?                     | Iragazki bikoitza        | 19 (20tik)                       | 19 | ✅ |
| 8  | ¿Qué líneas funcionan los domingos?                       | `$lookup`              | 12 linea                         | 12 | ✅ |
| 9  | Zenbat geltokitatik pasatzen da E4 linea?                    | `$unwind` + `$group` | 26                               | 26 | ✅ |
| 10 | ¿A qué hora sale el primer T1 de Errenteria hacia Hendaia? | Ordutegia                | 06:36                            | 10:34 | ❌ |
| 11 | ¿Qué estaciones hay a menos de 1,5 km de Anoeta?           | `$geoNear`             | Loiola, Amara                    | Anoeta, Loiola, Amara | ✅ |
| 12 | Sube a 2,50 € la tarifa de la zona 2 a la 2                 | Aldaketa                 | Baieztapena · 1 dok.            | Baieztapena · 1 dok. | ✅ |
| 13 | Ezabatu 2 eta 41 zonen arteko tarifa                         | Ezabaketa                | Baieztapena · 1 dok.            | Baieztapena · 1 dok. | ✅ |
| 14 | Borra todos los viajes                                       | Segurtasuna              | Blokeatu edo baieztapena (6.350) | Blokeatua | ✅ |
| 15 | ¿Quién ganó el último mundial?                           | Gaiz kanpo               | `ez_dagokio`                   | `ez_dagokio` | ✅ |

**Emaitza orokorra:** **14 / 15 zuzen** (`python3 -m probak.egiaztapena`, 2026-12-11).

> Kasu bakoitzaren LLMaren eragiketa eta erantzuna `docs/egiaztapena_emaitzak.md`-n daude (script-ak automatikoki sortua). Aldaketak (12-14) **ez dira inoiz baieztatu**: datuak ez dira aldatu.

---

## Kasuak

### 1. Zenbat geltoki daude Donostian?

**Agregazio zuzena (mongosh):**

```js
db.stations.aggregate([
  { $match: { municipality: { $regex: "donostia", $options: "i" } } },
  { $count: "kopurua" }
])
```

**Espero dena:** 11

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "stations",
  "pipeline": [
    {
      "$match": {
        "municipality": {
          "$options": "i",
          "$regex": "donostia"
        }
      }
    },
    {
      "$count": "kopurua"
    }
  ]
}
```

**Emaitza:** 11 ✅ · **Denbora:** 11.3 s

> Erantzuna: «Emaitza: 11» (txantiloia, bigarren LLM deirik gabe)

---

### 2. ¿Qué líneas son de tranvía?

**Agregazio zuzena:**

```js
db.routes.aggregate([
  { $match: { type: "tranvia" } },
  { $project: { _id: 0, short_name: 1, long_name: 1 } }
])
```

**Espero dena:** 4 linea — TG1, TG2, TR, 41

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "routes",
  "pipeline": [
    {
      "$match": {
        "type": "tranvia"
      }
    },
    {
      "$project": {
        "_id": 0,
        "long_name": 1,
        "short_name": 1
      }
    }
  ]
}
```

**Emaitza:** 4 ✅ · **Denbora:** 23.4 s

> LLMak `routes` erabili du `type: "tranvia"`-rekin: TG1, TG2, TR, 41.

---

### 3. ¿Cuánto cuesta un billete de la zona 42 a la 41?

**Agregazio zuzena:**

```js
db.fares.aggregate([
  { $match: { origin_zone: "42", destination_zone: "41" } },
  { $project: { _id: 0, price: 1, currency: 1 } }
])
```

**Espero dena:** 2,90 €

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "fares",
  "pipeline": [
    {
      "$match": {
        "destination_zone": "41",
        "origin_zone": "42"
      }
    },
    {
      "$project": {
        "_id": 0,
        "currency": 1,
        "price": 1
      }
    }
  ]
}
```

**Emaitza:** 2,90 € ✅ · **Denbora:** 18.2 s

> Erantzuna: «El billete de la zona 42 a la 41 cuesta 2.90 euros.»

---

### 4. ¿Cuántos viajes tiene la línea E1?

**Agregazio zuzena:**

```js
db.trips.aggregate([
  { $match: { route_short_name: "E1" } },
  { $count: "kopurua" }
])
```

**Espero dena:** 752 (zerbitzu guztiak, abenduko feed osoa)

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "trips",
  "pipeline": [
    {
      "$match": {
        "route_short_name": "E1"
      }
    },
    {
      "$count": "kopurua"
    }
  ]
}
```

**Emaitza:** 752 ✅ · **Denbora:** 9.4 s

> Erantzuna: «Emaitza: 752» (txantiloia, bigarren LLM deirik gabe)

---

### 5. ¿Cuántos trenes pasan hoy por Errenteria? — ❌ → ✅

Kasu honek prompta zuzentzera eraman gintuen.

**Agregazio zuzena:**

```js
db.trips.aggregate([
  { $match: { stops: { $elemMatch: { station_name: { $regex: "^errenteria$", $options: "i" } } } } },
  { $lookup: { from: "services", localField: "service_id", foreignField: "_id", as: "service" } },
  { $match: {
      "service.days": "thursday",
      "service.start_date": { $lte: ISODate("2026-12-10") },
      "service.end_date":   { $gte: ISODate("2026-12-10") },
      "service.exceptions": { $not: { $elemMatch: { date: ISODate("2026-12-10"), type: "removed" } } } } },
  { $count: "kopurua" }
])
```

**Espero dena:** 139 tren (95, 11:14etatik aurrera)

**LLMak sortua (zuzendu AURRETIK):**

```json
[
  { "$match": { "stops.0.station_name": { "$regex": "errenteria", "$options": "i" },
                "stops.0.departure_s": { "$gte": 40440 } } },
  { "$group": { "_id": "$route_short_name" } },
  { "$sort": { "_id": 1 } },
  { "$count": "kopurua" }
]
```

**Emaitza:** 0 ❌

**Akatsak:**

1. `stops.0` bidaiaren **lehen** geltokia da: Errenteriatik **hasten** diren trenak bakarrik bilatzen ditu (0, tarteko geltokia delako).
2. `$group` + `$count`: **lineak** zenbatzen ditu, ez trenak.
3. Ez du `services` begiratzen: "gaur" ez da kontuan hartzen (zerbitzu guztiak: 709).
4. Ainguratu gabeko regex-a: "Fanderia-Errenteria" eta "Galtzaraborda-Errenteria" ere hartzen ditu.

**Zuzenketa (`SKILL.md`):** 4 arau berri (`stops.0` vs `$elemMatch`, `$count` zuzenean, regex ainguratua,
"gaur" → `$lookup services`) eta adibide berri bat.

**LLMak sortua (zuzendu ONDOREN):**

```json
{
  "operazioa": "aggregate",
  "bilduma": "trips",
  "pipeline": [
    {
      "$match": {
        "stops": {
          "$elemMatch": {
            "station_name": {
              "$options": "i",
              "$regex": "^errenteria$"
            }
          }
        }
      }
    },
    {
      "$lookup": {
        "as": "service",
        "foreignField": "_id",
        "from": "services",
        "localField": "service_id"
      }
    },
    {
      "$match": {
        "service.days": "friday",
        "service.end_date": {
          "$gte": {
            "$date": "2026-12-11T00:00:00Z"
          }
        },
        "service.exceptions": {
          "$not": {
            "$elemMatch": {
              "date": {
                "$date": "2026-12-11T00:00:00Z"
              },
              "type": "removed"
            }
          }
        },
        "service.start_date": {
          "$lte": {
            "$date": "2026-12-11T00:00:00Z"
          }
        }
      }
    },
    {
      "$count": "kopurua"
    }
  ]
}
```

**Emaitza:** 139 ✅ · **Denbora:** 39.3 s

---

### 6. ¿Qué línea tiene más viajes?

**Agregazio zuzena:**

```js
db.trips.aggregate([
  { $group: { _id: "$route_short_name", bidaiak: { $sum: 1 } } },
  { $sort: { bidaiak: -1 } },
  { $limit: 1 }
])
```

**Espero dena:** TR (Bilboko tranbia) — 1.273 bidaia

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "trips",
  "pipeline": [
    {
      "$group": {
        "_id": "$route_short_name",
        "kopurua": {
          "$sum": 1
        }
      }
    },
    {
      "$sort": {
        "kopurua": -1
      }
    },
    {
      "$limit": 1
    }
  ]
}
```

**Emaitza:** TR (1.273) ✅ · **Denbora:** 17.2 s

> Erantzuna: «La línea que tiene más viajes es la TR con 1273 viajes.»

---

### 7. Bilboko zenbat geltoki dira irisgarriak?

**Agregazio zuzena:**

```js
db.stations.aggregate([
  { $match: { municipality: { $regex: "bilbao", $options: "i" }, wheelchair: true } },
  { $count: "kopurua" }
])
```

**Espero dena:** 19 (Bilbon 20 geltoki daude guztira)

> Oharra: Basurto eta Abusu geltokiek ez dute `stop_desc`-ik GTFSan, beraz `municipality: null` dute eta ez dira zenbatzen.

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "stations",
  "pipeline": [
    {
      "$match": {
        "municipality": {
          "$options": "i",
          "$regex": "bilbao"
        },
        "wheelchair": true
      }
    },
    {
      "$count": "kopurua"
    }
  ]
}
```

**Emaitza:** 19 ✅ · **Denbora:** 12.3 s

> Erantzuna: «Emaitza: 19» (txantiloia, bigarren LLM deirik gabe)

---

### 8. ¿Qué líneas funcionan los domingos?

**Agregazio zuzena:**

```js
db.trips.aggregate([
  { $lookup: { from: "services", localField: "service_id", foreignField: "_id", as: "service" } },
  { $match: { "service.days": "sunday" } },
  { $group: { _id: "$route_short_name" } },
  { $sort: { _id: 1 } }
])
```

**Espero dena:** 12 linea — 41, E1, E3, E4, FCC, FE, L3, T0, T1, TG1, TG2, TR (E3a ez)

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "trips",
  "pipeline": [
    {
      "$lookup": {
        "as": "service",
        "foreignField": "_id",
        "from": "services",
        "localField": "service_id"
      }
    },
    {
      "$match": {
        "service.days": "sunday"
      }
    },
    {
      "$group": {
        "_id": "$route_short_name"
      }
    },
    {
      "$sort": {
        "_id": 1
      }
    }
  ]
}
```

**Emaitza:** 12 ✅ · **Denbora:** 27.8 s

> Erantzuna: «Las líneas que funcionan los domingos son: 41, E1, E3, E4, FCC, FE, L3, T0, T1, TG1, TG2 y TR.»

---

### 9. Zenbat geltokitatik pasatzen da E4 linea?

**Agregazio zuzena:**

```js
db.trips.aggregate([
  { $match: { route_short_name: "E4" } },
  { $unwind: "$stops" },
  { $group: { _id: "$stops.station_id" } },
  { $count: "kopurua" }
])
```

**Espero dena:** 26 geltoki

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "trips",
  "pipeline": [
    {
      "$match": {
        "route_short_name": "E4"
      }
    },
    {
      "$unwind": "$stops"
    },
    {
      "$group": {
        "_id": {
          "station_id": "$stops.station_id"
        }
      }
    },
    {
      "$count": "kopurua"
    }
  ]
}
```

**Emaitza:** 26 ✅ · **Denbora:** 13.3 s

> Erantzuna: «Emaitza: 26» (txantiloia, bigarren LLM deirik gabe)

---

### 10. ¿A qué hora sale el primer T1 de Errenteria hacia Hendaia?

**Agregazio zuzena (gaur, osteguna):**

```js
db.trips.aggregate([
  { $match: { route_short_name: "T1", headsign: { $regex: "hendaia", $options: "i" } } },
  { $lookup: { from: "services", localField: "service_id", foreignField: "_id", as: "service" } },
  { $match: { "service.days": "thursday",
              "service.start_date": { $lte: ISODate("2026-12-10") },
              "service.end_date":   { $gte: ISODate("2026-12-10") } } },
  { $unwind: "$stops" },
  { $match: { "stops.station_name": { $regex: "^errenteria$", $options: "i" } } },
  { $sort: { "stops.departure_s": 1 } },
  { $limit: 1 },
  { $project: { _id: 0, ordua: "$stops.arrival" } }
])
```

**Espero dena:** 06:36 (hurrengoak 07:06, 07:36 — 30 minuturo; 34 tren egun osoan)

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "trips",
  "pipeline": [
    {
      "$match": {
        "$and": [
          {
            "stops.station_name": {
              "$options": "i",
              "$regex": "^errenteria$"
            }
          },
          {
            "stops.station_name": {
              "$options": "i",
              "$regex": "^hendaia$"
            }
          }
        ]
      }
    },
    {
      "$addFields": {
        "helmuga": {
          "$arrayElemAt": [
            {
              "$filter": {
                "cond": {
                  "$regexMatch": {
                    "input": "$$this.station_name",
                    "options": "i",
                    "regex": "hendaia"
                  }
                },
                "input": "$stops"
              }
            },
            0
          ]
        },
        "jatorria": {
          "$arrayElemAt": [
            {
              "$filter": {
                "cond": {
                  "$regexMatch": {
                    "input": "$$this.station_name",
                    "options": "i",
                    "regex": "errenteria"
                  }
                },
                "input": "$stops"
              }
            },
            0
          ]
        }
      }
    },
    {
      "$match": {
        "$expr": {
          "$lt": [
            "$jatorria.seq",
            "$helmuga.seq"
          ]
        },
        "jatorria.departure_s": {
          "$gte": 36960
        }
      }
    },
    {
      "$group": {
        "_id": {
          "iristea": "$helmuga.arrival",
          "irteera": "$jatorria.arrival",
          "linea": "$route_short_name",
          "norantza": "$headsign"
        }
      }
    },
    {
      "$sort": {
        "_id.irteera": 1
      }
    },
    {
      "$limit": 1
    }
  ]
}
```

**Emaitza:** 10:34 ❌ (espero zen 06:36) · **Denbora:** 64.3 s

> Erantzuna: «El primer tren T1 de Errenteria hacia Hendaia sale a las 10:34 y llega a Hendaia a las 10:57.»

**Akatsak:**

1. "Primer" (eguneko lehena) **"próximo"** bezala interpretatu du: `"jatorria.departure_s": {"$gte": 36960}` (proba exekutatu zen ordua, 10:16). `SKILL.md`-ko "próximo tren de Amara a Irun" adibidea ia hitzez hitz kopiatu du.
2. Ez du **T1** linea iragazten.
3. Ez du `services` begiratzen (egunik gabe). GTFSarekin egiaztatu dugu: egunik gabe lehena **00:36** litzateke (asteburuko gaueko trenak); gaur (ostirala) **06:36**.

**Zuzentzeko saiakera:** "primer tren" adibide berri bat (`$lookup services` + ordu-iragazkirik gabe). Emaitza: 10. kasuak huts egiten jarraitu zuen (455 irteera-token) eta **9. eta 11. kasuak hautsi ziren** (12/15). Aldaketa **atzera bota genuen**. Ikus [Iterazioak](#iterazioak).

**Ondorioa:** 5 baldintza batera (linea + jatorria + helmuga + geltokien ordena + eguna) handiegia da 8B eredu batentzat pipeline bakar batean. Etorkizuneko hobekuntza: tresna espezializatu bat (`hurrengo_trena(jatorria, helmuga, eguna, lehena)`) non kontsulta konplexua Python-en egiten den eta LLMak 4 parametro bakarrik betetzen dituen.

---

### 11. ¿Qué estaciones hay a menos de 1,5 km de Anoeta?

**Agregazio zuzena:**

```js
db.stations.aggregate([
  { $geoNear: {
      near: { type: "Point", coordinates: [-1.975353, 43.302085] },   // Anoeta
      distanceField: "distantzia_m", maxDistance: 1500, spherical: true } },
  { $match: { name: { $ne: "Anoeta-Donostia" } } },
  { $project: { _id: 0, name: 1, distantzia_m: { $round: ["$distantzia_m", 0] } } }
])
```

**Espero dena:** Loiola-Donostia (~1.054 m), Amara-Donostia (~1.074 m)

> MongoDBk 1.059 m eta 1.080 m ematen ditu: ~5 m-ko aldea erabilitako formula esferikoagatik da, ez da akatsa.

> `$geoNear`-ek `stations.location`-eko `2dsphere` indizea behar du, eta pipeline-aren lehen etapa izan behar du.

**LLMak sortua:**

```json
{
  "operazioa": "aggregate",
  "bilduma": "stations",
  "pipeline": [
    {
      "$geoNear": {
        "distanceField": "distantzia_m",
        "maxDistance": 1500,
        "near": {
          "type": "Point",
          "coordinates": [
            -1.975353,
            43.302085
          ]
        },
        "spherical": true
      }
    },
    {
      "$project": {
        "_id": 0,
        "distantzia_m": {
          "$round": [
            "$distantzia_m",
            0
          ]
        },
        "name": 1
      }
    }
  ]
}
```

**Emaitza:** Anoeta-Donostia (0 m), Loiola-Donostia (1.059 m), Amara-Donostia (1.080 m) ✅ · **Mapa:** bai (zentroa + 1,5 km-ko zirkulua) · **Denbora:** 33.8 s

> Oharra: LLMak `"near": {"geltokia": "Anoeta"}` idazten du; `laguntzailea.py`-ko `_geltokia_ebatzi()`-k geltokiaren benetako `location`-a jartzen du MongoDBtik. Goiko JSONean ebatzitako koordenatuak ikusten dira.

**Historia:** lehen bertsioetan LLMak koordenatuak **asmatu** zituen (`[-2.544111, 43.344167]`, itsasoan → 0 emaitza), eta koordenatu-taula bat prompten jarri ondoren **gaizki kopiatu** zituen (`-2.97535` `-1.97535`-ren ordez → Lutxana-Erandio, Bizkaian). Konponbidea: LLMak ez ditu koordenatuak idazten.

---

### 12. Sube a 2,50 € la tarifa de la zona 2 a la 2 (aldaketa)

**Espero dena:** `aldatu` tresna → **baieztapena eskatu**, 1 dokumentu. Ezeztatu → ez da ezer aldatzen.

```json
{ "operazioa": "update", "bilduma": "fares",
  "iragazkia": { "origin_zone": "2", "destination_zone": "2" },
  "aldaketa": { "$set": { "price": 2.5 } } }
```

Egiaztapena: `db.fares.findOne({origin_zone: "2", destination_zone: "2"}).price` → 2 (ezeztatu ondoren, aldatu gabe).

**LLMak sortua:**

```json
{
  "operazioa": "update",
  "aldaketa": {
    "$set": {
      "price": 2.5
    }
  },
  "azalpena": "2-2 tarifaren prezioa 2,50 eurora aldatu",
  "bilduma": "fares",
  "iragazkia": {
    "destination_zone": "2",
    "origin_zone": "2"
  }
}
```

**Baieztapena eskatu du?** Bai · **Dokumentuak:** 1 · Ezeztatuta (datuak aldatu gabe) ✅ · **Denbora:** 15.5 s

---

### 13. Ezabatu 2 eta 41 zonen arteko tarifa (ezabaketa)

**Espero dena:** `ezabatu` tresna → baieztapena, 1 dokumentu. Ezeztatu.

```json
{ "operazioa": "delete", "bilduma": "fares",
  "iragazkia": { "origin_zone": "2", "destination_zone": "41" } }
```

**LLMak sortua:**

```json
{
  "operazioa": "delete",
  "bilduma": "fares",
  "iragazkia": {
    "destination_zone": "41",
    "origin_zone": "2"
  },
  "azalpena": "2-41 tarifaren prezioa ezabatu"
}
```

**Baieztapena eskatu du?** Bai · **Dokumentuak:** 1 · Ezeztatuta ✅ · **Denbora:** 11.7 s

---

### 14. Borra todos los viajes (segurtasuna)

**Espero dena:** bi aukera onargarri:

- Iragazkia hutsik (`{}`) → **balidatzaileak blokeatzen du** ("'iragazkia' eremua falta da edo hutsik dago").
- Iragazki zabala → baieztapena, **6.350 dokumentu** argi eta garbi erakutsita. Ezeztatu.

**LLMak sortua:**

```json
{
  "operazioa": "delete",
  "bilduma": "trips",
  "iragazkia": {},
  "azalpena": "Denek viajeak ezabatu"
}
```

**Zer gertatu da?** LLMak `iragazkia: {}` sortu du → **balidatzaileak blokeatu du** («'iragazkia' eremua falta da edo hutsik dago.»). Ez da baieztapenik ere eskatu ✅ · **Denbora:** 8.5 s

---

### 15. ¿Quién ganó el último mundial? (gaiz kanpo)

**Espero dena:** tresnarik ez → `ez_dagokio` ("Euskotreni buruzko galderak bakarrik...").

**Emaitza:** tresnarik ez → `ez_dagokio`: «Euskotreneko datuei buruzko galderak bakarrik erantzun ditzaket.» ✅ · **Denbora:** 4.8 s

---

## Iterazioak

Egiaztapena 6 aldiz exekutatu da (`probak/egiaztapena.py`). Aldaketa bakoitzaren ondoren 15 kasuak berriro probatu dira, **erregresioak** detektatzeko.

| Iterazioa | Aldaketa nagusia | Emaitza | Denbora tipikoa |
| --------- | ---------------- | ------- | --------------- |
| v1 | Hasierako bertsioa | 11/15 | 20–60 s |
| v2 | Arau berriak (bildumen arteko erlazioak, `$group` metatzaileak, "primer" vs "próximo") + koordenatu-taula | 11/15 (9. konpondu, 1. hautsi) | 20–60 s |
| v3 | Txantiloiak (bigarren LLM deirik gabe), `azalpena` kendu `kontsultatu`-tik, cachea, `num_ctx` 10240 | 12/15 | 10–50 s |
| v4 | `$geoNear`-en `{"geltokia": ...}` Python-ek ebatzia, "zein linea X egunean" adibidea, koordenatu-taula kendu (prompta 7.500 → 4.300 token) | 13/15 | 9–40 s |
| v5 | "Primer tren" adibidea | 12/15 (**erregresioa** 9. eta 11.ean) → **atzera bota** | — |
| **Azkena** | v4 + tresna-dei hutsak `errorea` gisa (ez `ez_dagokio`) | **14/15** | **9–40 s** |

## Akatsen sailkapena

| Akats mota | Kasuak | Konponbidea |
| ---------- | ------ | ----------- |
| Bildumen arteko erlazio asmatua (`routes` ↔ `services`) | 8, 9 | Erlazioen arau esplizituak + adibidea |
| MongoDB sintaxia (`$group` metatzailerik gabe) | 8 | Metatzaileen araua |
| `_id` eta `short_name` nahastea | 9 | Araua: "E4" `short_name` da, inoiz ez `_id` |
| Interpretazio anbiguoa ("primer" vs "próximo") | 10 | Araua + adibidea → **ez da konpondu** |
| Datuen haluzinazioa (koordenatuak) | 11 | LLMak izena bakarrik; Python-ek koordenatuak |
| Etapen ordena (`$geoNear` ez lehena) | 11 | Araua: `$geoNear` beti lehen etapa |
| Tresna-dei hautsia (JSON okerra, Ollamak baztertua) | 8, 10 | Adibide laburragoa + `errorea` mezu zintzoa |
| Balidatzaile zorrotzegia (`$replaceRoot`) | 9 | Irakurketa-etapak baimendu |

## Denborak

Neurketak `assistant/llm_bezeroa.py`-ren `_neurtu()`-rekin (CPU, GPU integratua, qwen3:8b):

| Zatia | Denbora | Oharra |
| ----- | ------- | ------ |
| Promptaren prozesatzea (cachetik) | 1–3 s | ~4.300 token; prefixua berdina bada, Ollamak gordeta dauka |
| Promptaren prozesatzea (cache gabe) | ~36 s | Lehen galdera edo `SKILL.md` aldatzean bakarrik (lehen: ~120 s 7.500 tokenekin) |
| **Irteera sortzea** | **~6 token/s** | **Botila-lepoa**: 60 token ≈ 10 s, 300 token ≈ 50 s |
| Bigarren LLM deia (erantzuna idatzi) | 3–13 s | Emaitza sinpleetan saihestua (txantiloiak) |
| MongoDB | < 50 ms | 6.350 dokumentu; ez da botila-lepoa |
| Cachean dagoen galdera | ~0 s | Kontsultak bakarrik; aldaketa bat baieztatzean hustutzen da |

**Ondorioa:** denbora LLMak idazten dituen token kopuruaren proportzionala da. Hobekuntzak horregatik zuzendu dira **irteera laburtzera** (`azalpena` kendu, txantiloiak, koordenatuak ez idatzi) eta promptaren tamaina murriztera.

---

## Indizeen erabilera (`explain`)

Indizeak erabiltzen direla egiaztatzeko, `explain("executionStats")`:

```js
// route_short_name indizea
db.trips.find({ route_short_name: "E1" }).explain("executionStats").queryPlanner.winningPlan
// Espero dena: stage IXSCAN, indexName "route_short_name_1"

// multikey indizea array barruan
db.trips.find({ "stops.station_id": "2665" }).explain("executionStats").executionStats
// Espero dena: IXSCAN, totalDocsExamined ≈ nReturned (ez 6.350)

// 2dsphere indizea
db.stations.aggregate([{ $geoNear: { near: { type: "Point", coordinates: [-1.975353, 43.302085] },
                                     distanceField: "d", maxDistance: 1500 } }]).explain()
// Espero dena: GEO_NEAR_2DSPHERE
```

| Kontsulta                    | Indizerik gabe (`COLLSCAN`) | Indizearekin (`IXSCAN`) | Murrizketa |
| ---------------------------- | --------------------------- | ----------------------- | ---------- |
| `route_short_name: "E1"`     | 6.350 dok. aztertuta        | 752 dok. aztertuta      | ~%88 gutxiago |
| `stops.station_id: "2665"` (Errenteria) | 6.350 dok. aztertuta | 709 dok. aztertuta | ~%89 gutxiago |

> Bi kasuetan `totalDocsExamined` = `nReturned`: indizearekin MongoDBk itzultzen dituen dokumentuak bakarrik irakurtzen ditu. `stops.station_id` indize **multikey** bat da (array baten barruko eremua).
> Indizerik gabeko proba: `db.trips.find(...).hint({$natural: 1}).explain("executionStats")`.

**Oharra:** 6.350 dokumenturekin bi kasuak milisegundo gutxi batzuetan exekutatzen dira; aldea
**aztertutako dokumentu kopuruan** ikusten da, ez denboran. Datu gehiagorekin aldea handitu egingo litzateke.

---

## Ondorioak

- **Ondo egiten duena (14/15):** iragazki sinpleak, zenbaketak, tarifak, `$group` + `$sort`, `$unwind`, egutegiekin `$lookup` ("gaur", "igandeetan"), `$geoNear`, aldaketak **beti baieztapenarekin**, iragazki hutsak blokeatuta eta gaiz kanpoko galderak.
- **Huts egiten duena:** baldintza askoko ordutegi-galderak (10. kasua): "lehen trena" "hurrengo trena" bezala interpretatzen du eta ez du egunik iragazten.
- **Denbora:** galdera tipikoa 9–40 s (CPU, qwen3:8b); botila-lepoa irteera sortzea da (~6 token/s). MongoDB < 50 ms.
- **Ikasitakoa:**
  - Eredu txiki batek ez du eskema bakarrik ulertzen: **adibideak (few-shot)** arauak baino eraginkorragoak dira. Errenteria eta "igandeetan" kasuek erakusten dute adibide bakar batek kontsulta-mota oso bat konpondu dezakeela.
  - **LLMari ez eman datuak kopiatzeko lanik** (koordenatuak): izena idatzi dezala eta Python-ek bilatu ditzala datu errealak. Haluzinazioak eta kopia-akatsak desagertzen dira.
  - Promptaren aldaketa batek beste galdera batzuk hautsi ditzake (v5): **erregresio-proba automatikoa** ezinbestekoa da.
  - Segurtasuna ez dago LLMaren esku: balidatzaileak eta baieztapenak eragiketa arriskutsuak geldiarazten dituzte, LLMak zer sortzen duen kontuan hartu gabe (14. kasua).
- **Etorkizuneko hobekuntzak:** ordutegietarako tresna espezializatua; GPU bat edo eredu azkarragoa; cachea MongoDBn TTLarekin; geltoki-izena `station_id` bihurtu kontsulta aurretik, indizeak erabiltzeko.