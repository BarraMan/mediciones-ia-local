# Voz y transcripción

**Resultado:** Chatterbox tarda cerca de medio segundo por segundo de audio si el texto se divide en partes. Qwen3-TTS con varias partes en paralelo bajó a 0.11, y a 0.26 con control de calidad del tono.

RTF es el tiempo de cómputo entre la duración del audio: por debajo de 1 es más rápido que el tiempo real.

![RTF por motor](../graficas/voz.png)

## Generar voz

| Fecha | Motor y equipo | Texto | Audio | Cómputo | RTF |
|---|---|---|---|---|---|
| 2026-10-20 | Chatterbox, DGX Spark | 64 caracteres | 4.72 s | 2.46 s | 0.52 |
| 2026-10 | Chatterbox, DGX Spark | 13 caracteres | 1.08 s | 2.01 s | 1.86 |
| 2026-11-08 | Chatterbox, sin dividir | 508 caracteres | 28.1 s | 29.4 s | 1.04 |
| 2026-11-08 | Chatterbox, 3 partes | 508 caracteres | 33.8 s | 18.4 s | 0.54 |
| 2026-11-08 | Chatterbox, 7 partes | 1528 caracteres | 99.6 s | 53.1 s | 0.53 |
| 2026-11-08 | Chatterbox, uso real | 1496 caracteres | 95.8 s | 66.5 s | 0.69 |
| 2026-11-08 | Qwen3-TTS 1.7B, 2 bloques | 1876 caracteres | 116.3 s | 53.6 s | 0.46 |
| 2026-11-08 | Qwen3-TTS 1.7B, 18 bloques en paralelo | 1876 caracteres | 135.4 s | 14.7 s | 0.11 |
| 2026-11-08 | Qwen3-TTS 1.7B, con control de tono | 1876 caracteres | 127.3 s | 33.4 s | 0.26 |
| 2026-07-09 | Piper, Jetson Orin Nano | 31 caracteres | 1.90 s | 0.22 s | 0.12 |

Las dos corridas de Chatterbox con 508 caracteres se hicieron en nodos distintos del mismo modelo, uno antes y otro después de dividir el texto. Los tiempos de Qwen3-TTS incluyen transcribir cada bloque para comprobarlo.

La versión más rápida de Qwen3-TTS no era la mejor: al oído quedaban defectos de tono. El control de tono los redujo a 2 o 3 leves por cada 2 minutos, a cambio de repetir bloques. En la configuración final el mismo texto tarda entre 25 y 33 s.

Descartamos una corrida de 171.5 s de audio: el texto se partió por verso y provocó 28 repeticiones. En el CSV aparece con `valido=no`.

## Transcribir

| Fecha | Motor y equipo | Audio | Tiempo |
|---|---|---|---|
| 2026-07-09 | whisper.cpp, large-v3-turbo, Jetson Orin Nano | 8.0 s | 2.97 s, incluye 1.25 s de carga del modelo |
| 2026-07-18 | whisper.cpp, Jetson Orin Nano | archivo de 13.2 MB, 10 264 caracteres | 95.1 s |

Datos: [voz.csv](../datos/voz.csv).
