# DGX Spark: velocidad de los modelos de lenguaje

**Resultado:** con una petición, Qwen3.6-35B-A3B genera unos 100 tok/s y Qwen3.8-27B unos 15. Con seis, el total sube a 303 y 71.

**Actualización del 2026-12-23:** con el checkpoint de NVIDIA y DFlash2, Qwen3.8-27B llegó a 46.9 tok/s en razonamiento. Es otro banco, así que no se compara directamente con estas tablas: [resultados](../resultados/2026-12-23-qwen3.8-nvfp4-dflash2.md).

Equipo: un NVIDIA GB10 (DGX Spark, 128 GB) por modelo. Pesos NVFP4, KV en fp8 y MTP=3, salvo donde se indica.

![Velocidad total según la carga](../graficas/dgx-spark-concurrencia.png)

## Medición de referencia (2026-11-07)

vLLM v0.33.0, razonando, con salida de longitud fija y un prompt distinto por usuario.

| Medida | Qwen3.6-35B-A3B | Qwen3.8-27B |
|---|---|---|
| Contexto y peticiones máximas | 262K, 8 | 131K, 6 |
| Una petición, entrada de 512 tokens | 103.4 tok/s | 15.3 tok/s |
| Una petición, 8K | 99.7 tok/s | 13.7 tok/s |
| Una petición, 32K | 96.8 tok/s | 13.7 tok/s |
| 1 / 2 / 4 / 6 usuarios, total | 103.5 / 162.3 / 257.5 / 303.2 | 14.7 / 29.5 / 56.0 / 71.1 |
| Primer token con 48K en frío | 8.92 s | 26.0 s |
| El mismo prompt, segunda vez | 0.26 s | 0.44 s |
| Longitud media por paso con MTP | 3.18 | 2.79 |

## Cambio de vLLM v0.27.1 a v0.33.0

| Medida | Qwen3.8 v0.27.1 | Qwen3.8 v0.33.0 | Qwen3.6 v0.27.1 | Qwen3.6 v0.33.0 |
|---|---|---|---|---|
| Una petición, 512 / 8K / 32K (tok/s) | 13.9 / 14.4 / 13.6 | 14.9 / 14.7 / 14.0 | 92.6 / 94.7 / 96.5 | 103.4 / 99.7 / 96.8 |
| 48K, segunda vez | 1.69 s | 0.49 s | 1.03 s | 0.26 s |

En Qwen3.8 ambas columnas usan la primera versión del banco. En Qwen3.6 la columna de v0.33.0 usa la v2.1, así que parte de la diferencia puede venir del método.

## Sin MTP y primeras lecturas con MTP

Lecturas del registro de vLLM durante uso real, sin prompt ni longitud controlados. Todas son de Qwen3.8-27B.

| Fecha | Condición | 1 petición | 2 peticiones, total |
|---|---|---|---|
| 2026-08 a 2026-10 | sin MTP | ~10 tok/s | ~20 tok/s |
| 2026-11-02 | sin MTP, conversaciones muy largas | 8.2 tok/s | 14.2 tok/s |
| 2026-11-06 | MTP=3 recién activado | 14 a 21 tok/s | 31 a 37 tok/s |

## Qwen4-35B-A3B: siete configuraciones (2026-12-22)

Contexto de 262K. Valores en tok/s; "documento largo" es la generación después de leer un texto extenso.

| Configuración | Prosa | Código | 4 usuarios | 8 usuarios | Documento largo |
|---|---|---|---|---|---|
| Sin MTP | 33 | 33 | 117 | 182 | 33 |
| MTP=2 | 44 | 58 | 132 | 203 | 54 |
| MTP=3 | 39 | 61 | 114 | 182 | 48 |
| MTP=4 | 36 | 62 | 106 | 169 | 51 |
| MTP=2 optimizado | 78 | 94 | 175 | 236 | 85 |
| DFlash2, 3 tokens | 86 | 131 | 188 | 268 | 140 |
| DFlash2, 7 tokens | 65 | 132 | 154 | 224 | 84 |

Una segunda prueba, con otro script, midió:

| Configuración | 1 usuario | 4 usuarios |
|---|---|---|
| MTP=3 | 47.3 | 152.9 |
| MTP=2 | 51.2 | 154.9 |
| MTP=2 optimizado | 81.3 | 211.7 |

## Contexto y memoria reservada para KV

"Sesiones" es cuántas conversaciones de contexto completo caben a la vez, según vLLM al arrancar.

| Fecha | Modelo | Contexto | KV (tokens) | Sesiones |
|---|---|---|---|---|
| 2026-11-06 | Qwen3.8-27B, vLLM v0.27.1 | 131 072 | 859 399 | 6.56 |
| 2026-11-06 | Qwen3.8-27B | 131 072 | 833 617 | 6.36 |
| 2026-11-10 | Qwen3.8-27B | 196 608 | 886 827 | 4.51 |
| 2026-11-15 | Qwen3.8-27B, 63.9 GiB | 262 144 | 1 774 513 | 6.77 |
| 2026-11-07 | Qwen3.6-35B-A3B | 262 144 | 3 709 620 | 14.15 |
| 2026-11-10 | Qwen3.6-35B-A3B | 196 608 | 3 549 766 | 18.06 |
| 2026-11-10 | Qwen3.6-35B-A3B, 22 GiB | 196 608 | 1 737 004 | 8.83 |
| 2026-11-15 | Qwen3.6-35B-A3B, 37 GiB | 262 144 | 3 055 203 | 11.65 |

## Resultados que no usamos

- La primera versión del banco daba a todos los usuarios el mismo inicio de prompt. Su total con varios usuarios sale inflado; en el CSV aparece con `valido=no`.
- Dos corridas de Qwen3.6 se etiquetaron como v0.33.0, pero corrieron en v0.27.1. Aquí llevan la versión correcta y sus tiempos de contexto largo se descartan, porque salieron de la caché.
- No comparamos la velocidad de Qwen4 con la de Qwen3.6: se midieron en fechas distintas y con scripts distintos.

Datos: [velocidad](../datos/dgx-spark-velocidad.csv) y [barrido de Qwen4](../datos/velocidad-qwen4.csv). Script: [`banco_vllm.py`](../scripts/banco_vllm.py).
