# Calidad del español

**Resultado:** Qwen3.6-35B-A3B entregó 37 de 48 textos limpios; Qwen4-35B-A3B, 9, y 19 con una corrección publicada.

El informe completo está en [Qwen4 frente a Qwen3.6 en español](../resultados/2026-12-22-qwen4-vs-qwen3.6-espanol.md).

## ¿Ayuda bajar la temperatura en Qwen4?

16 textos por fila y una sola revisión, así que los conteos no se comparan con los del informe (2026-12-22).

| Temperatura | Razonando | Errores marcados | Textos limpios |
|---|---|---|---|
| 1.0 | no | 36 | 3/16 |
| 0.6 | no | 22 | 6/16 |
| 0.3 | no | 15 | 6/16 |
| 1.0 | sí | 37 | 2/16 |
| 0.6 | sí | 51 | 2/16 |

Sin razonar reduce los errores, pero no los elimina. Razonando no ayudó.

Datos: [idioma](../datos/idioma.csv) y [temperatura](../datos/temperatura-qwen4.csv). Script: [`idioma.py`](../scripts/idioma.py).
