# Reporte suite de evaluación (v1/v2)

Fecha: 2026-12-27 09:44  ·  endpoint: local OpenAI-compatible endpoint (127.0.0.1)

## Exactitud por categoría (% aciertos)

| Modelo | razonamiento | codigo | instrucciones | extraccion | tools | contexto | TTFT s | tok/s | tok/s conc | errores |
|---|---|---|---|---|---|---|---|---|---|---|
| loyal-6gb | 96 | 58 | 100 | 83 | 100 | 100 | 2.048 | 22.6 | 43.7 | 0 |

## Costo de pensar (mediana por tarea)

| Modelo | razonamiento s / tok | codigo s / tok | instrucciones s / tok | extraccion s / tok | tools s / tok | contexto s / tok |
|---|---|---|---|---|---|---|
| loyal-6gb | 10.4 / 215 | 20.8 / 458 | 8.3 / 142 | 6.9 / 126 | 5.0 / 87 | 94.8 / 114 |

## Recomendación por tipo de tarea (puntaje 0-100)

- **Delegación / código**: loyal-6gb (80)
- **Chat rápido**: loyal-6gb (99)
- **Extracción / datos**: loyal-6gb (92)
- **Documentos largos**: loyal-6gb (99)
- **Alta concurrencia**: loyal-6gb (100)


## Fallos (para revisar a mano)

- loyal-6gb · r09 · '12614.4, redondeado a entero es 12614 pesos.\n\nRESPUESTA: 12614'
- loyal-6gb · c04 · '```python\ndef top_k(palabras: list[str], k: int) -> list[str]:\n    if k <= 0:\n        return []\n\n    from collections import Counter\n\n    frecuencias = Counter('
- loyal-6gb · c05 · '```python\nimport unicodedata\n\ndef es_palindromo(s: str) -> bool:\n    normalizada = []\n\n    for char in s.lower():\n        partes = unicodedata.decompose(char)\n\n'
- loyal-6gb · c06 · '[]'
- loyal-6gb · c05 · '[]'
- loyal-6gb · c06 · "```python\ndef digito_luhn_valido(num: str) -> bool:\n    digitos = ''.join(c for c in num if c.isdigit())\n\n    if len(digitos) != 16:\n        return False\n\n    t"
- loyal-6gb · e02 · '["Monterrey", "Mérida", "Guadalara"]'