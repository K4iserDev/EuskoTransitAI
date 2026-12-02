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
    F -.-> I[erregistroa.py]
```
