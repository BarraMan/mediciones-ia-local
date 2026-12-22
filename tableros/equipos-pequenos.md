# Jetson, tableta y VPS

**Resultado:** un Jetson Orin Nano de 8 GB sostiene unos 12.6 tok/s con Gemma 4 E4B. Un VPS de 4 núcleos sin GPU se queda entre 3 y 5 tok/s, incluso con modelos de 1B.

Todos usan llama.cpp con una petición. Los modelos cambian según lo que cabe en cada equipo, así que la gráfica no compara el hardware en igualdad.

![Velocidad por equipo](../graficas/equipos-pequenos.png)

| Equipo | Modelo | Lectura | Generación | Muestra |
|---|---|---|---|---|
| Jetson AGX Xavier 32 GB | Gemma 4 12B Q6 | 34 a 101 tok/s | 6.3 a 6.6 tok/s | 8 turnos |
| Jetson AGX Xavier 32 GB | Gemma 4 12B Q6 | 57 tok/s | 6.44 tok/s | 1174 tokens |
| Jetson AGX Xavier 32 GB | Gemma 4 12B Q6 | – | 6.08 tok/s | 7920 tokens, 21 min 42 s |
| Jetson Orin Nano 8 GB | Gemma 4 E4B QAT Q4 | 126 a 138 tok/s | 12.9 a 13.4 tok/s | 2 pruebas en consola |
| Jetson Orin Nano 8 GB | Gemma 4 E4B QAT Q4 | 120 tok/s | 12.55 tok/s | 1451 tokens |
| Tableta Red Magic Astra | Gemma 4 26B-A4B Q4 | 29 tok/s | 7.55 → 6.48 tok/s | 265 tokens |
| VPS, 4 hilos | Gemma 4 E2B Q8 | – | 4.73 → 3.66 tok/s | 976 tokens |
| VPS, 4 hilos | Gemma 4 E2B Q4 | 16 tok/s | 3.37 tok/s | 249 tokens |
| VPS, 4 hilos | Llama 3.2 1B Q4 | 34 tok/s | 4.95 tok/s | 371 tokens |
| VPS, 4 hilos | Qwen2.5 1.5B Q4 | 26 tok/s | 4.90 tok/s | 243 tokens |
| VPS, 3 hilos | Qwen2.5 1.5B Q4 | 19 tok/s | 3.17 tok/s | 140 tokens |
| VPS, 4 hilos | Qwen2.5 1.5B Q4 | 22 tok/s | 3.56 tok/s | prompt de 2100 tokens |

## Detalles

- **Xavier (2026-07-03):** en carga, GPU al 98 %, 74.5 °C y 23.5 W solo de GPU. Modo de energía MAXN.
- **Orin Nano (2026-07):** leer un ticket en foto tardó 77.8 s, con 971 tokens de salida a 12.78 tok/s.
- **Tableta (2026-07-11):** el modelo casi llenó la RAM. A los 265 tokens se detuvo 117 s y el promedio global cayó a 1.75 tok/s; la tabla usa el tramo anterior.
- **VPS (2026-09):** Xeon E312xx virtual, sin AVX2. Dejar un núcleo libre bajó la velocidad de 4.9 a 3.2 tok/s.

Datos: [equipos-pequenos.csv](../datos/equipos-pequenos.csv).
