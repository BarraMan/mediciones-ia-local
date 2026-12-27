# Loyal 6GB en DGX Spark

**Resultado:** con una petición, Loyal 6GB (27B ternario, 5.73 GiB) genera 22.6 tok/s; con cuatro, el total es de 42 a 44. Lee un prompt a 492 tok/s. En la batería propia: 100 % en instrucciones, llamadas a herramientas y contexto largo; 88–96 % razonamiento; 50–58 % de código ejecutado, lo más débil. Cero errores de infraestructura en 140 tareas.

Equipo: un NVIDIA GB10 (DGX Spark, 128 GB unificados, ~273 GB/s), pesos 100 % en GPU. El motor es llama.cpp `1f1e6cb26` con el parche oficial que añade el kernel CUDA de TQ1_0; sin ese parche la cuantización no se decodifica. Servidor con `-ngl 99`, contexto de 196608, flash attention activado y modo de razonamiento activado, que es el valor por defecto del modelo y que la compilación no permite apagar.

![DGX Spark: Loyal 6GB frente a Qwen3.8 y Qwen3.6](../graficas/dgx-spark-velocidad-comparada.png)

## Calidad (batería v1 y v2, dos repeticiones por tarea)

| Categoría | v1 (68 tareas) | v2 (72 tareas) |
|---|---|---|
| Razonamiento (matemáticas y lógica) | 23/24 (96 %) | 21/24 (88 %) |
| Código (generado y **ejecutado** contra casos ocultos) | 7/12 (58 %) | 6/12 (50 %) |
| Instrucciones (formatos, restricciones, JSON exacto) | 12/12 (100 %) | 12/12 (100 %) |
| Extracción (JSON desde texto) | 5/6 (83 %) | 5/6 (83 %) |
| Llamadas a herramientas (simple y multi-turno) | 10/10 (100 %) | 14/14 (100 %) |
| Aguja en pajarra 8K / 32K / 100K | 3/3 (100 %) | 3/3 (100 %) |
| Errores de infraestructura | 0 | 0 |

La v2 es un superconjunto de la v1: añade dos tareas de herramientas multi-turno (actuar sobre el resultado de una herramienta y reportar su fallo). Las diferencias de razonamiento y código entre corridas son varianza de muestreo con razonamiento activado, no regresión: mismo binario y mismo servidor.

## Velocidad

| Medida | Valor |
|---|---|
| Lectura de prompt (llama-bench, 512 tokens) | 491.97 ± 10.18 tok/s |
| Generación (llama-bench, 512 tokens) | 20.23 ± 0.39 tok/s |
| Primer token (batería) | 0.505 a 2.048 s |
| Generación, una petición (batería) | 22.6 tok/s |
| Cuatro peticiones en paralelo, total (batería) | 42.4 a 43.7 tok/s |

El ancho de banda del GB10 (~273 GB/s, compartido CPU y GPU) pone el techo teórico de generación en unos 48 tok/s (273 / 5.73). La medida queda en ~45 % del techo, habitual para un kernel ternario joven con el 24 % de las capas en atención lineal. El mismo modelo mide 39 a 50 tok/s en una RTX 5070.

## Notas

- La prueba de aguja de 100K genera unos 140K tokens en total, así que el servidor necesita 192K de contexto, no 128K: la primera corrida falló con un error de configuración del servidor (HTTP 400), no del modelo, y se repitió con 192K sin problema (364.5 s de punta a punta).
- El caché KV es de 16 bits: 192K ≈ 12 GiB; 262K (contexto completo del modelo) ≈ 16 GiB, más los 5.73 GiB de pesos, unos 22 GiB en total. El contexto completo cabe en la plataforma.
- El código ejecutado es el punto débil: la batería ejecuta el código generado y un modelo puede escribir algo plausible que no pasa las pruebas.
- El SHA-256 del archivo descargado coincide con el publicado por el editor. llama.cpp reporta la arquitectura como `qwen35 27B`; la ficha del modelo dice «Qwen3.8-27B». Diferencia de nombre anotada, no resuelta.
- Medida en un solo nodo; sin prueba de estrés de varias peticiones más allá de la de cuatro en paralelo.

Informe completo, metodología y datos por tarea: [resultados/2026-12-27-loyal-6gb-gb10](../resultados/2026-12-27-loyal-6gb-gb10/README.md). Datos: [velocidad](../datos/loyal-6gb-gb10-velocidad.csv).
