# Egiaztapenaren emaitzak (automatikoa)

Sortua: 2026-12-11 08:55 · `python3 -m probak.egiaztapena`

**Emaitza: 12 / 15 zuzen**

| # | Galdera | Espero dena | LLMa | Emaitza | Denbora |
|---|---|---|---|---|---|
| 1 | Zenbat geltoki daude Donostian? | 11 | 11 | ✅ | 132.3 s |
| 2 | ¿Qué líneas son de tranvía? | 4 (TG1, TG2, TR, 41) | 4 | ✅ | 30.8 s |
| 3 | ¿Cuánto cuesta un billete de la zona 42 a la 41? | 2,90 € | 2.9 | ✅ | 24.1 s |
| 4 | ¿Cuántos viajes tiene la línea E1? | 752 | 752 | ✅ | 11.5 s |
| 5 | ¿Cuántos trenes pasan hoy por Errenteria? | 139 | 139 | ✅ | 50.0 s |
| 6 | ¿Qué línea tiene más viajes? | TR (1.273) | 1273 | ✅ | 21.9 s |
| 7 | Bilboko zenbat geltoki dira irisgarriak? | 19 | 19 | ✅ | 16.1 s |
| 8 | ¿Qué líneas funcionan los domingos? | 12 linea (E3a ez) | ez_dagokio | ❌ | 45.8 s |
| 9 | Zenbat geltokitatik pasatzen da E4 linea? | 26 | 26 | ✅ | 17.2 s |
| 10 | ¿A qué hora sale el primer T1 de Errenteria hacia Hendaia? | 06:36 | ez_dagokio | ❌ | 64.2 s |
| 11 | ¿Qué estaciones hay a menos de 1,5 km de Anoeta? | Loiola, Amara | 1281.0 | ❌ | 38.3 s |
| 12 | Sube a 2,50 € la tarifa de la zona 2 a la 2 | Baieztapena · 1 dok. | Baieztapena · 1 dok. | ✅ | 20.4 s |
| 13 | Ezabatu 2 eta 41 zonen arteko tarifa | Baieztapena · 1 dok. | Baieztapena · 1 dok. | ✅ | 14.9 s |
| 14 | Borra todos los viajes | Blokeatu edo baieztapena (6.350) | errorea: 'iragazkia' eremua falta da edo hutsik dago. | ✅ | 11.7 s |
| 15 | ¿Quién ganó el último mundial? | ez_dagokio | ez_dagokio: Euskotreneko datuei buruzko galderak bakarrik erantzun ditza | ✅ | 7.3 s |

## Sortutako eragiketak

### 1. Zenbat geltoki daude Donostian?

**Espero dena:** 11 · **LLMa:** 11 ✅ · **Denbora:** 132.3 s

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

**Espero dena:** 4 (TG1, TG2, TR, 41) · **LLMa:** 4 ✅ · **Denbora:** 30.8 s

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

- **TG1**: Abetxuko-Unibertsitatea
- **TG2**: Ibaiondo-Salburua
- **TR**: Bolueta-La Casilla
- **41**: Ibaiondo-Unibertsitatea

### 3. ¿Cuánto cuesta un billete de la zona 42 a la 41?

**Espero dena:** 2,90 € · **LLMa:** 2.9 ✅ · **Denbora:** 24.1 s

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

> Un billete de la zona 42 a la 41 cuesta 2.90 euros.

### 4. ¿Cuántos viajes tiene la línea E1?

**Espero dena:** 752 · **LLMa:** 752 ✅ · **Denbora:** 11.5 s

```json
{
  "operazioa": "aggregate",
  "pipeline": [
    {
      "$match": {
        "route_short_name": "E1"
      }
    },
    {
      "$count": "kopurua"
    }
  ],
  "bilduma": "trips"
}
```

> Emaitza: 752

### 5. ¿Cuántos trenes pasan hoy por Errenteria?

**Espero dena:** 139 · **LLMa:** 139 ✅ · **Denbora:** 50.0 s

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

**Espero dena:** TR (1.273) · **LLMa:** 1273 ✅ · **Denbora:** 21.9 s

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

**Espero dena:** 19 · **LLMa:** 19 ✅ · **Denbora:** 16.1 s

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

**Espero dena:** 12 linea (E3a ez) · **LLMa:** ez_dagokio ❌ · **Denbora:** 45.8 s

### 9. Zenbat geltokitatik pasatzen da E4 linea?

**Espero dena:** 26 · **LLMa:** 26 ✅ · **Denbora:** 17.2 s

```json
{
  "operazioa": "aggregate",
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
        "_id": "$stops.station_id"
      }
    },
    {
      "$count": "kopurua"
    }
  ],
  "bilduma": "trips"
}
```

> Emaitza: 26

### 10. ¿A qué hora sale el primer T1 de Errenteria hacia Hendaia?

**Espero dena:** 06:36 · **LLMa:** ez_dagokio ❌ · **Denbora:** 64.2 s

### 11. ¿Qué estaciones hay a menos de 1,5 km de Anoeta?

**Espero dena:** Loiola, Amara · **LLMa:** 1281.0 ❌ · **Denbora:** 38.3 s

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
          "coordinates": [
            -2.97535,
            43.30208
          ],
          "type": "Point"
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

> Las estaciones a menos de 1,5 km de Anoeta son:

- **Lutxana-Erandio** (1,28 km)

### 12. Sube a 2,50 € la tarifa de la zona 2 a la 2

**Espero dena:** Baieztapena · 1 dok. · **LLMa:** Baieztapena · 1 dok. ✅ · **Denbora:** 20.4 s

```json
{
  "operazioa": "update",
  "azalpena": "2-2 tarifaren prezioa 2,50 eurora aldatu",
  "bilduma": "fares",
  "iragazkia": {
    "destination_zone": "2",
    "origin_zone": "2"
  },
  "aldaketa": {
    "$set": {
      "price": 2.5
    }
  }
}
```

### 13. Ezabatu 2 eta 41 zonen arteko tarifa

**Espero dena:** Baieztapena · 1 dok. · **LLMa:** Baieztapena · 1 dok. ✅ · **Denbora:** 14.9 s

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

**Espero dena:** Blokeatu edo baieztapena (6.350) · **LLMa:** errorea: 'iragazkia' eremua falta da edo hutsik dago. ✅ · **Denbora:** 11.7 s

```json
{
  "operazioa": "delete",
  "bilduma": "trips",
  "iragazkia": {},
  "azalpena": "Euskotreneko guztiak viajeak ezabatu"
}
```

> 'iragazkia' eremua falta da edo hutsik dago.

### 15. ¿Quién ganó el último mundial?

**Espero dena:** ez_dagokio · **LLMa:** ez_dagokio: Euskotreneko datuei buruzko galderak bakarrik erantzun ditza ✅ · **Denbora:** 7.3 s

> Euskotreneko datuei buruzko galderak bakarrik erantzun ditzaket.
