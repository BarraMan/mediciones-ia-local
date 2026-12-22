# Mediciones de LLM en DGX Spark

Resultados de modelos de lenguaje abiertos que probamos en NVIDIA GB10 (DGX Spark), con atención al español, las llamadas a herramientas y la velocidad real.

*Benchmarks of open LLMs on NVIDIA GB10 (DGX Spark), focused on Spanish quality and real-world speed. Reports are in Spanish; data files are plain CSV.*

| Fecha | Prueba | Resultado |
|---|---|---|
| 2026-12-22 | [Qwen4-35B-A3B frente a Qwen3.6-35B-A3B en español](resultados/2026-12-22-qwen4-vs-qwen3.6-espanol.md) | Qwen3.6: 37 de 48 textos limpios; Qwen4: 9; Qwen4 corregido: 19 |

## Repetir las pruebas

Solo se necesita Python 3 y servidores compatibles con la API de OpenAI.

```bash
MODELO_URL=http://127.0.0.1:8001 JUEZ_URL=http://127.0.0.1:8000 python3 scripts/idioma.py mi-modelo
MODELO_URL=http://127.0.0.1:8001 python3 scripts/velocidad.py mi-modelo
```

`idioma.py` usa `enable_thinking`, propio de la plantilla de Qwen; otros modelos pueden necesitar un ajuste.

## Criterios

- Cada informe indica equipo, configuración, tamaño de muestra y límites.
- También publicamos los resultados que no salieron como esperábamos.
- No se publican direcciones, llaves ni datos de clientes.

Licencia [MIT](LICENSE).
