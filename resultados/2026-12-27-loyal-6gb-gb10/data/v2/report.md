# Reporte suite de evaluación (v1/v2)

Fecha: 2026-12-27 10:14  ·  endpoint: local OpenAI-compatible endpoint (127.0.0.1)

## Exactitud por categoría (% aciertos)

| Modelo | razonamiento | codigo | instrucciones | extraccion | tools | contexto | TTFT s | tok/s | tok/s conc | errores |
|---|---|---|---|---|---|---|---|---|---|---|
| loyal-6gb | 88 | 50 | 100 | 83 | 100 | 100 | 0.505 | 22.6 | 42.4 | 0 |

## Costo de pensar (mediana por tarea)

| Modelo | razonamiento s / tok | codigo s / tok | instrucciones s / tok | extraccion s / tok | tools s / tok | contexto s / tok |
|---|---|---|---|---|---|---|
| loyal-6gb | 12.1 / 239 | 16.9 / 342 | 7.7 / 129 | 8.3 / 132 | 4.9 / 78 | 96.7 / 136 |

## Recomendación por tipo de tarea (puntaje 0-100)

- **Delegación / código**: loyal-6gb (74)
- **Chat rápido**: loyal-6gb (98)
- **Extracción / datos**: loyal-6gb (92)
- **Documentos largos**: loyal-6gb (98)
- **Alta concurrencia**: loyal-6gb (100)


## Fallos (para revisar a mano)

- loyal-6gb · r07 · 'Cada máquina hace 1 pieza en 5 minutos. Con 100 máquinas, cada minuto producen 100 piezas, así que hacen 100 piezas en 1 minuto.\n\nRESPUESTA: 1 minuto'
- loyal-6gb · r09 · 'RESPUESTA: 12614'
- loyal-6gb · c05 · "```python\ndef es_palindromo(s: str) -> bool:\n    acentos = {\n        'ã': 'a', 'ą': 'a', 'ä': 'a', 'à': 'a', 'å': 'a',\n        'é': 'e', 'ë': 'e', 'ê': 'e',\n   "
- loyal-6gb · c06 · "```python\ndef digito_luhn_valido(num: str) -> bool:\n    digits = ''.join(c for c in num if c.isdigit())\n    if not digits.isdigit() or not (12 <= len(digits) <="
- loyal-6gb · e02 · '["Monterrey", "Mérida", "Guadalara"]'
- loyal-6gb · r09 · 'A = 10000 × (1 + 0.08)^3 = 10000 × 1.26144 = 12614.4 ≈ 12614\n\nRESPUESTA: 12614'
- loyal-6gb · c01 · '```python\ndef rle(s: str) -> str:\n    if not s:\n        return ""\n    result = []\n    count = 1\n    for i in range(1, len(s)):\n        if s[i] != s[i - 1]:\n    '
- loyal-6gb · c04 · '```python\ndef top_k(palabras: list[str], k: int) -> list[str]:\n    if k <= 0:\n        return []\n\n    frecuencias = {}\n    for palabra in palabras:\n        frecu'
- loyal-6gb · c05 · '```python\nimport re\nimport unicod\n\ndef es_palindromo(s: str) -> bool:\n    s = unicod.normalize("NFD", s.lower())\n    s = re.sub(r"[^\\w]", "")\n    return s == s['
- loyal-6gb · c06 · "```python\ndef digito_luhn_valido(num: str) -> bool:\n    digits = [c for c in num if c != ' ']\n    if not digits or len(digits) < 2:\n        return False\n\n    if"