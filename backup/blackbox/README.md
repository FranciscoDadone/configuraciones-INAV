# Blackbox

Volcados completos del flash de la placa (bajados con `tools/flash_dl.py`). Decodificar con
`blackbox_decode --merge-gps archivo.bbl` (github.com/iNavFlight/blackbox-tools): cada log del archivo sale como `archivo.NN.csv`.

| Archivo | Log | Vuelo | Configuración probada / qué pasó |
|---|---|---|---|
| `2026-11-28_prueba_tierra.bbl` | 1-2 | Prueba en tierra | Llenó el flash a ~500 Hz de log |
| `2026-12-06_vuelos1-8.bbl` | 1 | — | Armado de 4 s |
| | 2 | 1 | Centros de servo viejos: en ANGLE caía de nariz |
| | 3 | 2 | Centros nuevos + autotrim. GPS a 9600 baud: datos ~14 s tarde, WP cae en los giros |
| | 4 | 3 | Placa sobre goma espuma (la inclinó ~8°). GPS todavía a 9600 |
| | 5 | 4 | GPS a 115200 (sin atraso). Órbita de 75 m: no sube |
| | 6 | 5 | Órbita de 150 m, `ahrs_dcm_kp` 4000 |
| | 7 | 6 | Órbita de 200 m. Placa inclinada 8°: baja en las órbitas a la izquierda |
| | 8 | 7 | `align_board_roll` 4,5°, motor a fondo en subidas. Picadas en giros: INAV no compensa el horizonte |
| | 9 | 8 | `ahrs_dcm_kp` 2000 + VELNED: igual sin compensación |
| `2026-12-06_vuelo9_wp_ok.bbl` | 1 | 9 | `ahrs_acc_ignore_rate` 2 / slope 1: **misión WP completa OK** (config en `../inav_9.1.0_diff_all_2026-12-06_wp_ok.txt`) |
| `2026-12-08_vuelos11-13.bbl` | 1 | 11 | Misión WP a ~3000 m (28,7 min). RTH al terminar la misión |
| | 2-3 | — | Armados cortos en tierra |
| | 4 | 12 | Misión WP corta (5 min), RTH a los 3 min |
| | 5 | 13 | Misión WP a ~3000 m (26 min), RTH a 300 m. **No fue al safehome**: se armó a 585 m y `safehome_max_distance` era 400 m (se subió a 650 m) |
