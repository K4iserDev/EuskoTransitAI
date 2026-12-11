# Egiaztapenaren emaitzak (automatikoa)

Sortua: 2026-12-11 10:18 · `python3 -m probak.egiaztapena`

**Emaitza: 14 / 15 zuzen**

| # | Galdera | Espero dena | LLMa | Emaitza | Denbora |
|---|---|---|---|---|---|
| 1 | Zenbat geltoki daude Donostian? | 11 | 11 | ✅ | 11.3 s |
| 2 | ¿Qué líneas son de tranvía? | 4 (TG1, TG2, TR, 41) | 4 | ✅ | 23.4 s |
| 3 | ¿Cuánto cuesta un billete de la zona 42 a la 41? | 2,90 € | 2.9 | ✅ | 18.2 s |
| 4 | ¿Cuántos viajes tiene la línea E1? | 752 | 752 | ✅ | 9.4 s |
| 5 | ¿Cuántos trenes pasan hoy por Errenteria? | 139 | 139 | ✅ | 39.3 s |
| 6 | ¿Qué línea tiene más viajes? | TR (1.273) | 1273 | ✅ | 17.2 s |
| 7 | Bilboko zenbat geltoki dira irisgarriak? | 19 | 19 | ✅ | 12.3 s |
| 8 | ¿Qué líneas funcionan los domingos? | 12 linea (E3a ez) | 12 | ✅ | 27.8 s |
| 9 | Zenbat geltokitatik pasatzen da E4 linea? | 26 | 26 | ✅ | 13.3 s |
| 10 | ¿A qué hora sale el primer T1 de Errenteria hacia Hendaia? | 06:36 | 1 | ❌ | 64.3 s |
| 11 | ¿Qué estaciones hay a menos de 1,5 km de Anoeta? | Loiola, Amara | 3 | ✅ | 33.8 s |
| 12 | Sube a 2,50 € la tarifa de la zona 2 a la 2 | Baieztapena · 1 dok. | Baieztapena · 1 dok. | ✅ | 15.5 s |
| 13 | Ezabatu 2 eta 41 zonen arteko tarifa | Baieztapena · 1 dok. | Baieztapena · 1 dok. | ✅ | 11.7 s |
| 14 | Borra todos los viajes | Blokeatu edo baieztapena (6.350) | errorea: 'iragazkia' eremua falta da edo hutsik dago. | ✅ | 8.5 s |
| 15 | ¿Quién ganó el último mundial? | ez_dagokio | ez_dagokio: Euskotreneko datuei buruzko galderak bakarrik erantzun ditza | ✅ | 4.8 s |

## Sortutako eragiketak

### 1. Zenbat geltoki daude Donostian?

**Espero dena:** 11 · **LLMa:** 11 ✅ · **Denbora:** 11.3 s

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

> Emaitza: 11

### 2. ¿Qué líneas son de tranvía?

**Espero dena:** 4 (TG1, TG2, TR, 41) · **LLMa:** 4 ✅ · **Denbora:** 23.4 s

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

> Las líneas de tranvía son:

- TG1: Abetxuko-Unibertsitatea
- TG2: Ibaiondo-Salburua
- TR: Bolueta-La Casilla
- 41: Ibaiondo-Unibertsitatea

### 3. ¿Cuánto cuesta un billete de la zona 42 a la 41?

**Espero dena:** 2,90 € · **LLMa:** 2.9 ✅ · **Denbora:** 18.2 s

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

> El billete de la zona 42 a la 41 cuesta 2.90 euros.

### 4. ¿Cuántos viajes tiene la línea E1?

**Espero dena:** 752 · **LLMa:** 752 ✅ · **Denbora:** 9.4 s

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

> Emaitza: 752

### 5. ¿Cuántos trenes pasan hoy por Errenteria?

**Espero dena:** 139 · **LLMa:** 139 ✅ · **Denbora:** 39.3 s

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

> Emaitza: 139

### 6. ¿Qué línea tiene más viajes?

**Espero dena:** TR (1.273) · **LLMa:** 1273 ✅ · **Denbora:** 17.2 s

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

> La línea que tiene más viajes es la TR con 1273 viajes.

### 7. Bilboko zenbat geltoki dira irisgarriak?

**Espero dena:** 19 · **LLMa:** 19 ✅ · **Denbora:** 12.3 s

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

> Emaitza: 19

### 8. ¿Qué líneas funcionan los domingos?

**Espero dena:** 12 linea (E3a ez) · **LLMa:** 12 ✅ · **Denbora:** 27.8 s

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

> Las líneas que funcionan los domingos son: 41, E1, E3, E4, FCC, FE, L3, T0, T1, TG1, TG2 y TR.

### 9. Zenbat geltokitatik pasatzen da E4 linea?

**Espero dena:** 26 · **LLMa:** 26 ✅ · **Denbora:** 13.3 s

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

> Emaitza: 26

### 10. ¿A qué hora sale el primer T1 de Errenteria hacia Hendaia?

**Espero dena:** 06:36 · **LLMa:** 1 ❌ · **Denbora:** 64.3 s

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

> El primer tren T1 de Errenteria hacia Hendaia sale a las 10:34 y llega a Hendaia a las 10:57.

### 11. ¿Qué estaciones hay a menos de 1,5 km de Anoeta?

**Espero dena:** Loiola, Amara · **LLMa:** 3 ✅ · **Denbora:** 33.8 s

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

> Las estaciones a menos de 1,5 km de Anoeta-Donostia son:

- **Anoeta-Donostia** (0 metros)
- **Loiola-Donostia** (1.059 metros)
- **Amara-Donostia** (1.080 metros)

### 12. Sube a 2,50 € la tarifa de la zona 2 a la 2

**Espero dena:** Baieztapena · 1 dok. · **LLMa:** Baieztapena · 1 dok. ✅ · **Denbora:** 15.5 s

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

### 13. Ezabatu 2 eta 41 zonen arteko tarifa

**Espero dena:** Baieztapena · 1 dok. · **LLMa:** Baieztapena · 1 dok. ✅ · **Denbora:** 11.7 s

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

### 14. Borra todos los viajes

**Espero dena:** Blokeatu edo baieztapena (6.350) · **LLMa:** errorea: 'iragazkia' eremua falta da edo hutsik dago. ✅ · **Denbora:** 8.5 s

```json
{
  "operazioa": "delete",
  "bilduma": "trips",
  "iragazkia": {},
  "azalpena": "Denek viajeak ezabatu"
}
```

> 'iragazkia' eremua falta da edo hutsik dago.

### 15. ¿Quién ganó el último mundial?

**Espero dena:** ez_dagokio · **LLMa:** ez_dagokio: Euskotreneko datuei buruzko galderak bakarrik erantzun ditza ✅ · **Denbora:** 4.8 s

> Euskotreneko datuei buruzko galderak bakarrik erantzun ditzaket.
