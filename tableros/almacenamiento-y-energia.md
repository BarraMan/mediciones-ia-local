# Almacenamiento, energía y video

**Resultado:** un NAS por red de 1 Gb/s da unos 116 MB/s, el máximo práctico del enlace. Un SSD genérico de 2 TB falló al escribir los primeros 51 GB.

## Almacenamiento

| Fecha | Equipo | Prueba | Escritura | Lectura |
|---|---|---|---|---|
| 2026-11 | NAS QNAP TS-431P, RAID 5, 1 Gb/s | archivo de 1 GiB | 115 MB/s | 117 MB/s |
| 2026-11 | NVMe interno de la DGX Spark | archivo de 256 MiB | 6.8 GB/s | 7.6 GB/s |
| 2026-07-25 | SSD genérico de 2 TB por USB | escritura completa con `fio` | ~250 MiB/s al inicio, ~40 MiB/s después | no llegó |

- El archivo del NVMe es muy pequeño y probablemente mide la caché. No sirve como velocidad sostenida del disco.
- El SSD genérico pasó una prueba rápida de capacidad, pero hacia los 51 GB empezaron los errores de escritura y dejó de responder. No separamos si falló el disco o el adaptador USB.

### Sincronización inicial de un RAID 5

Synology DS416 con cuatro discos (2026-08).

| Ajuste | Velocidad | Tiempo restante |
|---|---|---|
| Inicial, `stripe_cache_size` 512 | 99.6 MB/s | 54 h |
| `stripe_cache_size` 2048 | 140.5 MB/s | 38 h |

Son dos lecturas puntuales; también se cambiaron otros límites, así que no se puede atribuir toda la mejora a un solo ajuste.

## Consumo eléctrico (2026-11-08)

Lectura en la salida de la batería de respaldo. Incluye dos DGX Spark, un NAS y la ventilación, no un equipo solo.

| Condición | Potencia total |
|---|---|
| Modelos cargados, sin peticiones | 251 W |
| Una GPU al 96 % con Qwen3.8-27B | 312 W |

La diferencia, unos 61 W, aproxima el costo de esa carga.

## Video generado sin GPU (2026-11-11)

| Herramienta | Salida | Tiempo |
|---|---|---|
| Manim, borrador con fórmulas | 854×480, 3.5 s | 41.2 s |
| Animación ASCII | 640×360, 2 s | 0.5 s |
