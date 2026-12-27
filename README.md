# Mediciones de IA local

Resultados de modelos y equipos que probamos nosotros: DGX Spark, una laptop con RTX 4090, Jetson, una tableta y un VPS. Nos interesan el español, las llamadas a herramientas y la velocidad en uso real.

*Our own local-AI benchmarks: LLM speed, tool calling, Spanish quality and voice on DGX Spark (GB10), RTX 4090 laptop, Jetson and CPU-only hosts. Reports are in Spanish; data files are plain CSV.*

![DGX Spark: velocidad total según la carga](graficas/dgx-spark-concurrencia.png)
![DGX Spark: Loyal 6GB frente a Qwen3.8 y Qwen3.6](graficas/dgx-spark-velocidad-comparada.png)

## Tableros

| Tablero | Lo más importante |
|---|---|
| [DGX Spark: velocidad](tableros/dgx-spark-velocidad.md) | Qwen3.6-35B-A3B: 103 tok/s con una petición y 303 con seis. Qwen3.8-27B: 15 y 71 |
| [Qwen3.8-27B: checkpoint de NVIDIA y DFlash2](resultados/2026-12-23-qwen3.8-nvfp4-dflash2.md) | Razonamiento: de 20.4 a 46.9 tok/s con una petición. Código: de 22.3 a 50.0 |
| [DGX Spark: calidad y herramientas](tableros/dgx-spark-calidad.md) | Qwen3.8-27B acertó 240 de 240 llamadas a herramientas |
| [Loyal 6GB en DGX Spark](tableros/loyal-6gb-gb10.md) | 27B ternario en 5.73 GiB: 22.6 tok/s con una petición; 100 % en herramientas, instrucciones y contexto largo · [gráf](graficas/dgx-spark-velocidad-comparada.png) |
| [Español](tableros/espanol.md) | Textos limpios de 48: Qwen3.6, 37; Qwen4, 9 |
| [Laptop RTX 4090](tableros/laptop-rtx4090.md) | Qwen4-35B-A3B con 262K en 16 GB: 116 tok/s con Strata, 48 con llama.cpp |
| [Jetson, tableta y VPS](tableros/equipos-pequenos.md) | Orin Nano de 8 GB: 12.6 tok/s con Gemma 4 E4B |
| [Voz](tableros/voz.md) | Qwen3-TTS: 135 s de audio en 14.7 s |
| [Almacenamiento, energía y video](tableros/almacenamiento-y-energia.md) | 312 W con una GPU al 96 %, contando dos DGX Spark, NAS y ventilación |

## Cómo leer los resultados

- Las mediciones van de julio a diciembre de 2026 y no todas usan el mismo método. Compara solo dentro de una misma tabla y lee sus notas.
- Muchas filas son una sola corrida; varias vienen del uso diario y no de una prueba controlada.
- Los errores de medición se explican y, en los CSV que tienen esa columna, llevan `valido=no`.
- No incluimos cifras de otras fuentes ni estimaciones.
- No se publican direcciones, llaves ni datos de clientes.

## Repetir las pruebas

Solo se necesita Python 3 y un servidor compatible con la API de OpenAI.

```bash
python3 scripts/banco_vllm.py run --profile light --base-url http://127.0.0.1:8000/v1 --model mi-modelo --label prueba
MODELO_URL=http://127.0.0.1:8001 JUEZ_URL=http://127.0.0.1:8000 python3 scripts/idioma.py mi-modelo
MODELO_URL=http://127.0.0.1:8001 python3 scripts/velocidad.py mi-modelo
```

`banco_vllm.py` es la versión 2.2 con nombres y rutas de ejemplo cambiados. `idioma.py` usa `enable_thinking`, propio de la plantilla de Qwen. `graficas.py` rehace las gráficas desde los CSV y necesita matplotlib.

Licencia [MIT](LICENSE).
