# DGX Spark: calidad, herramientas y contexto largo

**Resultado:** Qwen3.8-27B razonando fue el más preciso: 90 de 90 en la batería de octubre y 240 de 240 en herramientas. A cambio, su respuesta mediana tardó 15 s.

## Batería de 30 casos × 3 (octubre de 2026)

Temperatura 0 y tope de 1024 tokens. "Acierto estricto" exige contenido y formato exactos.

![Precisión y tiempo por modelo](../graficas/dgx-spark-bateria.png)

| Modelo | Razonando | Aciertos | Mediana | Código | Razonamiento | Herramientas |
|---|---|---|---|---|---|---|
| Qwen3.8-27B NVFP4 | sí | **90/90** | 15.17 s | 15/15 | 15/15 | 15/15 |
| Qwen3.5-9B NVFP4 | sí | 72/90 | 11.32 s | 12/15 | 15/15 | 15/15 |
| Kimi-Linear-48B-A3B AWQ | no | 63/90 | 0.43 s | 12/15 | 9/15 | 9/15 |
| Qwen3-VL-8B NVFP4 | no | 63/90 | 0.42 s | 9/15 | 6/15 | 12/15 |
| Qwen3.5-9B NVFP4 | no | 57/90 | 0.86 s | 3/15 | 6/15 | 15/15 |
| Qwen3.5-4B NVFP4 | no | 48/90 | 0.59 s | 3/15 | 6/15 | 12/15 |

- Kimi repitió 63/90 en una segunda corrida, con 8/15 en herramientas. Varias veces escribió la llamada como texto.
- Las tres faltas de Qwen3-VL-8B y de Qwen3.5-4B en herramientas fueron de formato, no de llamada.
- Qwen3.5-9B razonando agotó los 1024 tokens en 3 de 90 respuestas. Tardó unos 22.8 s en contestar "OK".
- Unos modelos se midieron a través de un proxy y otros directamente; la diferencia de latencia incluye esa ruta.

## Banco de 42 pruebas (noviembre de 2026)

"Tolerante" acepta respuestas correctas con la clave JSON traducida o formato menor.

| Modelo | vLLM | Razonando | Estricto | Tolerante | Bucles |
|---|---|---|---|---|---|
| Qwen3.8-27B, banco v1 | v0.27.1 | sí | 38/42 | – | 0 |
| Qwen3.8-27B, banco v1 | v0.33.0 | sí | 37/42 | – | 0 |
| Qwen3.8-27B, banco v1 | v0.33.0 | no | 34/42 | – | 2 de 2 |
| **Qwen3.8-27B, banco v2.1** | v0.33.0 | sí | **40/42** | **42/42** | 0 |
| Qwen3.6-35B-A3B, banco v1 | v0.27.1 | sí | 31/42 y 34/42 | – | 0 |
| Qwen3.6-35B-A3B, banco v1 | v0.27.1 | no | 33/42 | – | 0 |
| **Qwen3.6-35B-A3B, banco v2.1** | v0.33.0 | sí | **33/42** | **39/42** | 0 |

## Llamadas a herramientas: 240 por fila

12 casos repetidos 20 veces. Para pasar hacen falta cero llamadas escritas como texto y al menos 98 % de aciertos tolerantes. La tabla muestra los aciertos estrictos; por eso 235/240 puede pasar o no.

| Fecha | Modelo | Razonando | Correctas | Como texto | ¿Pasa? |
|---|---|---|---|---|---|
| 2026-11-07 | Qwen3.8-27B, banco v2.2 | sí | **240/240** | 0 | sí |
| 2026-11-07 | Qwen3.8-27B, banco v2.1 | sí | 238/240 | 0 | sí |
| 2026-11-07 | Qwen3.8-27B, banco v2.1 | no | 225/240 | 0 | no |
| 2026-11-07 | Qwen3.6-35B-A3B, banco v2.2 | no | **239/240** | 0 | sí |
| 2026-11-07 | Qwen3.6-35B-A3B, banco v2.1 | no | 225/240 | 0 | no |
| 2026-11-07 | Qwen3.6-35B-A3B, banco v2.1 | sí | 216/240 | 9 | no |
| 2026-11-17 | Qwen3.6-35B-A3B, con filtro de llamadas | sí | 235/240 | 0 | no |
| 2026-12-22 | Qwen4-35B-A3B, MTP=3 | – | 237/240 | 0 | sí |
| 2026-12-22 | Qwen4-35B-A3B, MTP=2 | – | 236/240 | 1 | no |
| 2026-12-22 | Qwen4-35B-A3B, MTP=2 optimizado | – | 235/240 | 0 | sí |

El banco v2.1 tenía un caso ambiguo: los asteriscos de un patrón de búsqueda se leían como cursiva. Causó los 15 fallos de Qwen3.6 sin razonar y se corrigió en la v2.2. En la fila de 216/240, otras 4 llamadas también salieron como texto en formatos que el detector no reconocía.

## Contexto largo

Se esconde un dato en un texto y se pide recuperarlo.

| Fecha | Modelo | Tamaño | Encontrados | Bucles |
|---|---|---|---|---|
| 2026-11-07 | Qwen3.8-27B | hasta 75K tokens | 9/9 | 0 |
| 2026-11-07 | Qwen3.6-35B-A3B | hasta 83K tokens | 9/9 | 0 |
| 2026-12-22 | Qwen4-35B-A3B, MTP=2 optimizado | 63K | 3/3 | 0 |
| 2026-12-22 | Qwen4-35B-A3B, MTP=2 optimizado | 159K | 1/3 | 2 |
| 2026-12-22 | Qwen4-35B-A3B, MTP=2 | 95K a 164K | 20/24 | 1 |
| 2026-12-22 | Qwen4-35B-A3B, MTP=2 optimizado | 95K a 164K | 21/24 | 0 |

No medimos Qwen3.8 ni Qwen3.6 por encima de esos tamaños. Una prueba previa de Qwen3.8 sin razonar dio 8/9 porque el modelo se negó a revelar una "clave secreta"; desde entonces el dato escondido es neutro.

## Compresión de conversaciones

Qwen4-35B-A3B completó 6 de 6 resúmenes en las tres configuraciones de la tabla de herramientas (2026-12-22).

Datos: [batería](../datos/dgx-spark-bateria-30-casos.csv) y [herramientas](../datos/dgx-spark-herramientas.csv). Script del banco: [`banco_vllm.py`](../scripts/banco_vllm.py).
