# Laptop con RTX 4090 de 16 GB

**Resultado:** Strata generó 2.4 veces más rápido que llama.cpp y leyó prompts largos 7 veces más rápido, con el mismo modelo y los mismos 262K de contexto.

Equipo: laptop con RTX 4090 de 16 GB y 64 GB de RAM, Windows 11 con WSL. Modelo Qwen4-35B-A3B en UD-Q4_K_XL, KV a 8 bits y MTP. El modelo no cabe en la GPU: los expertos viven en la RAM. Fechas: 2026-12-19 y 2026-12-20.

![Comparación de motores](../graficas/laptop-motores.png)

| Medida | llama.cpp | Strata |
|---|---|---|
| Generar 1500 tokens | 48.2 a 49.7 tok/s | 115.9 a 152.1 tok/s |
| Dos generaciones a la vez | 27.6 y 27.9 tok/s | ~77 tok/s cada una |
| Leer 43 921 tokens en frío | 559 tok/s (78.5 s) | 3933 tok/s (11.2 s) |
| Tokens de MTP aceptados | 44 a 47 % | 62 a 66 % |
| VRAM | 14 234 MiB (pico) | 14 706 MiB (en reposo) |

El valor de Strata con dos peticiones se calculó con el reloj: 3000 tokens en 19.5 s, con prompts idénticos.

## Cuánto ayuda la caché de expertos en llama.cpp

| Caché en VRAM | Generación | VRAM |
|---|---|---|
| Ninguna | 27.7 tok/s | 9018 MiB |
| 4096 MiB | 41.7 tok/s | 13 188 MiB |
| 5120 MiB | 48.2 tok/s | 14 234 MiB |

Pasar de 64K a 262K de contexto añadió 3428 MiB y no cambió la velocidad (27.3 y 27.7 tok/s). La prueba de 0 MiB generó 400 tokens; las otras dos, 1500.

En llama.cpp, mientras una petición leía 43 921 tokens en frío, la otra bajó a 12.1 tok/s de promedio.

## Uso real con Strata

Con agentes de programación, una respuesta de 3844 tokens salió a 154.3 tok/s. Las respuestas cortas variaron entre 27 y 173 tok/s. La caché de expertos acertó entre 72 y 92 %.

## Límites

- La mayoría de las filas es una sola corrida. Strata varió entre 116 y 152 tok/s con el mismo prompt.
- Una corrida de dos peticiones se descartó porque el comando se lanzó dos veces.

Datos: [laptop-rtx4090.csv](../datos/laptop-rtx4090.csv).
