# Datu-eredua — Euskotren (GTFS) MongoDB-n

Iturria: Euskotrenen GTFS ofiziala (trena, Bilboko tranbia, Gasteizko tranbia, Larreinetako funikularra).
Feedaren indarraldia: 2026/12/01 – 2026/12/30.

## Diseinu-erabakiak

| Erabakia                                                                                                               | Arrazoia                                                                               |
| ---------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| **ID garbiak**: `ES:Euskotren:Line:62:` → `62`                                                              | Irakurterrazagoak eta fidagarriagoak LLMak kontsultak sortzen dituenean                |
| Guraso bakarrari dagokiona **habiaratu** (bidaia baten geltokiak, geltoki baten nasak, zerbitzu baten jaiegunak) | Beti batera kontsultatzen da eta zerrenda mugatua da                                   |
| Partekatzen dena **erreferentziatu** (linea, zerbitzua, geltokia) eta `$lookup`-ekin elkartu                   | Linea bera ehunka bidaiatan ez kopiatzeko                                              |
| `trips` barruan `route_short_name` eta `station_name` **desnormalizatu**                                   | Galdera ohikoenak `$lookup` gabe ebazten dira                                        |
| **Orduak bi formatutan**: testua `"25:31:00"` + segundoak `92460`                                            | GTFSk 24:00tik gorako orduak onartzen ditu; segundoekin konparatu eta ordenatu daiteke |
| **Datak** `YYYYMMDD` → `Date`                                                                               | Data-tarteen arabera iragazteko                                                        |
| **Koordenatuak** GeoJSON `[lon, lat]` formatuan                                                                | `2dsphere` indizeetarako eta hurbiltasun-kontsultetarako beharrezkoa                 |

## Erlazioak

![1796209912234](image/datu_eredua/1796209912234.png)

## Bildumak

### 1. `agencies` (4 dok.)

Jatorria: `agency.txt`

```json
{ "_id": "EUS_Tren", "name": "Euskotren Trena", "url": "...", "phone": "+34944333333",
  "email": "...", "fare_url": "..." }
```

### 2. `routes` (13 dok.)

Jatorria: `routes.txt`. `route_type` itzulita: 2 → `tren`, 0 → `tranvia`, 7 → `funicular`.

```json
{ "_id": "62", "short_name": "E1", "long_name": "Matiko (Bilbao)-Pasaia",
  "type": "tren", "color": "#005A8B", "agency_id": "EUS_Tren" }
```

### 3. `stations` (130 dok.)

Jatorria: `stops.txt` (location_type 1 = geltokia, 0 = nasa, 2 = sarbidea), `levels.txt`, `transfers.txt`.
Udalerria `stop_desc`-etik ateratzen da (`/` ondorengo testua).

```json
{ "_id": "2577", "name": "Zazpikaleak/Casco Viejo-Bilbao", "municipality": "Bilbao",
  "address": "Plazuela de San Nicolás", "zone_id": "3", "wheelchair": true,
  "location": { "type": "Point", "coordinates": [-2.922197, 43.259983] },
  "quays":     [ { "stop_id": "2577_Plataforma_Q1", "level": -1 } ],
  "entrances": [ { "stop_id": "2577_Entrada_E1", "name": "Irteera", "location": { "type": "Point", "coordinates": [0, 0] } } ],
  "transfers": [ { "to_station_id": "1480", "min_time_s": 120 } ] }
```

### 4. `trips` (6.350 dok.) — bilduma nagusia

Jatorria: `trips.txt` + `stop_times.txt` (≈16 geltoki bidaiako, gehienez 50).

```json
{ "_id": "15517870", "route_id": "10", "route_short_name": "E4",
  "service_id": "3107", "headsign": "Bermeo", "direction_id": 0, "shape_id": "3183",
  "wheelchair_accessible": true, "bikes_allowed": false,
  "start_time_s": 21600, "end_time_s": 26400, "num_stops": 18,
  "stops": [ { "seq": 1, "station_id": "2597", "station_name": "Matiko-Bilbao",
               "arrival": "06:00:00", "arrival_s": 21600, "departure_s": 21600 } ] }
```

### 5. `services` (23 dok.)

Jatorria: `calendar.txt` + `calendar_dates.txt` (exception_type 1 → `added`, 2 → `removed`).

```json
{ "_id": "2585", "days": ["monday", "tuesday", "wednesday", "thursday", "friday"],
  "start_date": "ISODate(2026-12-01)", "end_date": "ISODate(2027-01-08)",
  "exceptions": [ { "date": "ISODate(2026-12-08)", "type": "removed" } ] }
```

### 6. `fares` (122 dok.)

Jatorria: `fare_attributes.txt` + `fare_rules.txt`.

```json
{ "_id": "131024", "price": 7.20, "currency": "EUR", "agency_id": "EUS_Tren",
  "origin_zone": "2", "destination_zone": "41" }
```

### 7. `shapes` (94 dok., aukerakoa)

Jatorria: `shapes.txt` (puntuak `shape_pt_sequence`-ren arabera ordenatuta).

```json
{ "_id": "3183", "geometry": { "type": "LineString", "coordinates": [[-2.92, 43.26], [-2.91, 43.27]] } }
```

### Bilduma gisa kargatzen ez diren fitxategiak

`levels` (nasaren solairurako erabiltzen da), `pathways`, `translations`, `feed_info`, `attributions`.

## Indizeak

| Bilduma      | Indizea                             | Zertarako                                  |
| ------------ | ----------------------------------- | ------------------------------------------ |
| `trips`    | `route_id`                        | Linea baten bidaiak                        |
| `trips`    | `service_id`                      | Egun batean dabiltzan bidaiak              |
| `trips`    | `stops.station_id` (multikey)     | Zein tren pasatzen dira X-tik?             |
| `stations` | `location` (`2dsphere`)         | Puntu batetik gertu dauden geltokiak       |
| `stations` | `name`                            | Izenaren araberako bilaketa                |
| `fares`    | `{origin_zone, destination_zone}` | Bi zonaren arteko prezioa                  |
| `routes`   | `short_name` (bakarra)            | Linea izenaren arabera bilatzea (E1, T1…) |
