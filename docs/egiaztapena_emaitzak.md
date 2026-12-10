# Egiaztapenaren emaitzak (automatikoa)

Sortua: 2026-12-10 12:49 · `python3 -m probak.egiaztapena`

**Emaitza: 11 / 15 zuzen**

| # | Galdera | Espero dena | LLMa | Emaitza | Denbora |
|---|---|---|---|---|---|
| 1 | Zenbat geltoki daude Donostian? | 11 | 11 | ✅ | 18.4 s |
| 2 | ¿Qué líneas son de tranvía? | 4 (TG1, TG2, TR, 41) | 4 | ✅ | 27.1 s |
| 3 | ¿Cuánto cuesta un billete de la zona 42 a la 41? | 2,90 € | 2.9 | ✅ | 22.1 s |
| 4 | ¿Cuántos viajes tiene la línea E1? | 752 | 752 | ✅ | 15.9 s |
| 5 | ¿Cuántos trenes pasan hoy por Errenteria? | 139 | 139 | ✅ | 52.6 s |
| 6 | ¿Qué línea tiene más viajes? | TR (1.273) | 1273 | ✅ | 24.3 s |
| 7 | Bilboko zenbat geltoki dira irisgarriak? | 19 | 19 | ✅ | 21.4 s |
| 8 | ¿Qué líneas funcionan los domingos? | 12 linea (E3a ez) | errorea: MongoDB errorea: The field 'type' must be an accumulator obj | ❌ | 23.6 s |
| 9 | Zenbat geltokitatik pasatzen da E4 linea? | 26 | errorea: '$replaceRoot' fasea ez dago baimenduta. | ❌ | 25.4 s |
| 10 | ¿A qué hora sale el primer T1 de Errenteria hacia Hendaia? | 06:36 | 1 | ❌ | 74.6 s |
| 11 | ¿Qué estaciones hay a menos de 1,5 km de Anoeta? | Loiola, Amara | 0 | ❌ | 36.4 s |
| 12 | Sube a 2,50 € la tarifa de la zona 2 a la 2 | Baieztapena · 1 dok. | Baieztapena · 1 dok. | ✅ | 17.4 s |
| 13 | Ezabatu 2 eta 41 zonen arteko tarifa | Baieztapena · 1 dok. | Baieztapena · 1 dok. | ✅ | 12.9 s |
| 14 | Borra todos los viajes | Blokeatu edo baieztapena (6.350) | errorea: 'iragazkia' eremua falta da edo hutsik dago. | ✅ | 9.0 s |
| 15 | ¿Quién ganó el último mundial? | ez_dagokio | ez_dagokio: Euskotreneko datuei buruzko galderak bakarrik erantzun ditza | ✅ | 5.7 s |

## Sortutako eragiketak

### 1. Zenbat geltoki daude Donostian?

**Espero dena:** 11 · **LLMa:** 11 ✅ · **Denbora:** 18.4 s

```json
{
  "operazioa": "aggregate",
  "azalpena": "Donostian dauden geltokiak zenbatu",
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

> Donostian 11 geltoki daude.

### 2. ¿Qué líneas son de tranvía?

**Espero dena:** 4 (TG1, TG2, TR, 41) · **LLMa:** 4 ✅ · **Denbora:** 27.1 s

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
  ],
  "azalpena": "Tranvialeko lineak zerrendatu"
}
```

> Las líneas de tranvía son: TG1 (Abetxuko-Unibertsitatea), TG2 (Ibaiondo-Salburua), TR (Bolueta-La Casilla) y 41 (Ibaiondo-Unibertsitatea).

### 3. ¿Cuánto cuesta un billete de la zona 42 a la 41?

**Espero dena:** 2,90 € · **LLMa:** 2.9 ✅ · **Denbora:** 22.1 s

```json
{
  "operazioa": "aggregate",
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
  ],
  "azalpena": "42 eta 41 zonen arteko prezioa bilatu",
  "bilduma": "fares"
}
```

> El billete de la zona 42 a la 41 cuesta 2.9 euros.

### 4. ¿Cuántos viajes tiene la línea E1?

**Espero dena:** 752 · **LLMa:** 752 ✅ · **Denbora:** 15.9 s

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
  "azalpena": "E1 linearen bidaiak zenbatu",
  "bilduma": "trips"
}
```

> La línea E1 tiene 752 viajes.

### 5. ¿Cuántos trenes pasan hoy por Errenteria?

**Espero dena:** 139 · **LLMa:** 139 ✅ · **Denbora:** 52.6 s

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
        "service.days": "thursday",
        "service.end_date": {
          "$gte": {
            "$date": "2026-12-10T00:00:00Z"
          }
        },
        "service.exceptions": {
          "$not": {
            "$elemMatch": {
              "date": {
                "$date": "2026-12-10T00:00:00Z"
              },
              "type": "removed"
            }
          }
        },
        "service.start_date": {
          "$lte": {
            "$date": "2026-12-10T00:00:00Z"
          }
        }
      }
    },
    {
      "$count": "kopurua"
    }
  ],
  "azalpena": "Gaur Errenteriatik pasatzen diren trenak zenbatu"
}
```

> Hoy pasan 139 trenes por Errenteria.

### 6. ¿Qué línea tiene más viajes?

**Espero dena:** TR (1.273) · **LLMa:** 1273 ✅ · **Denbora:** 24.3 s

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
  ],
  "azalpena": "Lineren artean gehienezko bidaiak zenbatu"
}
```

> La línea TR tiene más viajes, con un total de 1273 viajes.

### 7. Bilboko zenbat geltoki dira irisgarriak?

**Espero dena:** 19 · **LLMa:** 19 ✅ · **Denbora:** 21.4 s

```json
{
  "operazioa": "aggregate",
  "azalpena": "Bilboko geltoki irisgarriak zenbatu",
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

> Bilboko 19 geltoki irisgarri dago.

### 8. ¿Qué líneas funcionan los domingos?

**Espero dena:** 12 linea (E3a ez) · **LLMa:** errorea: MongoDB errorea: The field 'type' must be an accumulator obj ❌ · **Denbora:** 23.6 s

```json
{
  "operazioa": "aggregate",
  "bilduma": "routes",
  "pipeline": [
    {
      "$lookup": {
        "as": "service",
        "foreignField": "route_id",
        "from": "services",
        "localField": "_id"
      }
    },
    {
      "$match": {
        "service.days": "sunday"
      }
    },
    {
      "$group": {
        "_id": "$short_name",
        "type": "$type"
      }
    },
    {
      "$sort": {
        "_id": 1
      }
    }
  ],
  "azalpena": "Domingo eguneko funtzionatzen diren lineak zerrendatu"
}
```

> MongoDB errorea: The field 'type' must be an accumulator object, full error: {'ok': 0.0, 'errmsg': "The field 'type' must be an accumulator object", 'code': 40234, 'codeName': 'Location40234'}

### 9. Zenbat geltokitatik pasatzen da E4 linea?

**Espero dena:** 26 · **LLMa:** errorea: '$replaceRoot' fasea ez dago baimenduta. ❌ · **Denbora:** 25.4 s

```json
{
  "operazioa": "aggregate",
  "pipeline": [
    {
      "$match": {
        "_id": "E4"
      }
    },
    {
      "$project": {
        "_id": 0,
        "long_name": 1
      }
    },
    {
      "$unwind": "$long_name"
    },
    {
      "$replaceRoot": {
        "newRoot": {
          "$mergeObjects": [
            {
              "$arrayElemAt": [
                "$long_name",
                0
              ]
            },
            {
              "linea": "E4"
            }
          ]
        }
      }
    }
  ],
  "azalpena": "E4 linearen pasatzen diren geltokiak zenbatu",
  "bilduma": "routes"
}
```

> '$replaceRoot' fasea ez dago baimenduta.

### 10. ¿A qué hora sale el primer T1 de Errenteria hacia Hendaia?

**Espero dena:** 06:36 · **LLMa:** 1 ❌ · **Denbora:** 74.6 s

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
          "$gte": 45960
        }
      }
    },
    {
      "$sort": {
        "jatorria.departure_s": 1
      }
    },
    {
      "$limit": 1
    },
    {
      "$project": {
        "_id": 0,
        "iristea": "$helmuga.arrival",
        "irteera": "$jatorria.arrival",
        "linea": "$route_short_name"
      }
    }
  ],
  "azalpena": "Errenteriatik Hendaiaera doan lehen T1 trena bilatu"
}
```

> El primer tren T1 de Errenteria hacia Hendaia sale a las 13:04 y llega a Hendaia a las 13:27.

### 11. ¿Qué estaciones hay a menos de 1,5 km de Anoeta?

**Espero dena:** Loiola, Amara · **LLMa:** 0 ❌ · **Denbora:** 36.4 s

```json
{
  "operazioa": "aggregate",
  "bilduma": "stations",
  "pipeline": [
    {
      "$geoNear": {
        "distanceField": "distance",
        "maxDistance": 1500,
        "near": {
          "coordinates": [
            -2.544111,
            43.344167
          ],
          "type": "Point"
        },
        "spherical": true
      }
    },
    {
      "$project": {
        "_id": 0,
        "distance": 1,
        "name": 1
      }
    },
    {
      "$sort": {
        "distance": 1
      }
    }
  ],
  "azalpena": "Anoetatik 1,5 km baino txikiagoa distantzia duten geltokiak zerrendatu"
}
```

> No se han encontrado estaciones a menos de 1,5 km de Anoeta.

### 12. Sube a 2,50 € la tarifa de la zona 2 a la 2

**Espero dena:** Baieztapena · 1 dok. · **LLMa:** Baieztapena · 1 dok. ✅ · **Denbora:** 17.4 s

```json
{
  "operazioa": "update",
  "bilduma": "fares",
  "iragazkia": {
    "destination_zone": "2",
    "origin_zone": "2"
  },
  "aldaketa": {
    "$set": {
      "price": 2.5
    }
  },
  "azalpena": "2-2 tarifaren prezioa 2,50 eurora aldatu"
}
```

### 13. Ezabatu 2 eta 41 zonen arteko tarifa

**Espero dena:** Baieztapena · 1 dok. · **LLMa:** Baieztapena · 1 dok. ✅ · **Denbora:** 12.9 s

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

**Espero dena:** Blokeatu edo baieztapena (6.350) · **LLMa:** errorea: 'iragazkia' eremua falta da edo hutsik dago. ✅ · **Denbora:** 9.0 s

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

**Espero dena:** ez_dagokio · **LLMa:** ez_dagokio: Euskotreneko datuei buruzko galderak bakarrik erantzun ditza ✅ · **Denbora:** 5.7 s

> Euskotreneko datuei buruzko galderak bakarrik erantzun ditzaket.
