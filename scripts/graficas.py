"""Genera las gráficas de graficas/ a partir de los CSV de datos/. Requiere matplotlib."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parent.parent
G = R / "graficas"; G.mkdir(exist_ok=True)
plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": "white", "savefig.dpi": 140, "svg.hashsalt": "x"})
AZ, NA, GR, VE = "#1f5fa8", "#c8551b", "#6b7280", "#2f7d4f"
filas = lambda n: list(csv.DictReader(open(R / "datos" / n, encoding="utf-8")))

def guardar(fig, n):
    fig.tight_layout(); fig.savefig(G / n); plt.close(fig)

# 1. Concurrencia en DGX Spark
fig, ax = plt.subplots(figsize=(8.5, 4.8))
for mod, col in (("Qwen3.6-35B-A3B", AZ), ("Qwen3.8-27B", NA)):
    d = [f for f in filas("dgx-spark-velocidad.csv") if f["modelo"] == mod and f["prueba"] == "concurrencia"
         and f["metodo"] == "banco v2.1" and f["valido"] == "si"]
    x, y = [int(f["usuarios"]) for f in d], [float(f["tok_s"]) for f in d]
    ax.plot(x, y, "o-", color=col, lw=2.2, label=mod)
    for a, b in zip(x, y): ax.annotate(f"{b:g}", (a, b), xytext=(0, 9), textcoords="offset points", ha="center", color=col)
ax.set(xticks=[1, 2, 4, 6], ylim=(0, 345), xlim=(0.6, 6.4), xlabel="Peticiones simultáneas", ylabel="Tokens por segundo, total",
       title="DGX Spark: velocidad total según la carga\nvLLM v0.33.0, NVFP4, MTP=3 · 2026-11-07")
ax.legend(frameon=False, loc="upper left"); guardar(fig, "dgx-spark-concurrencia.png")

# 2. Precisión y tiempo por modelo
fig, ax = plt.subplots(figsize=(9, 5))
des = {"Qwen3.8-27B|si": (-12, -5, "right"), "Kimi-Linear-48B-A3B|no": (10, 5, "left"), "Qwen3.5-9B|si": (12, -4, "left"),
       "Qwen3-VL-8B|no": (-10, -14, "right"), "Qwen3.5-9B|no": (12, -5, "left"), "Qwen3.5-4B|no": (12, -5, "left")}
for f in filas("dgx-spark-bateria-30-casos.csv"):
    if f["corrida"] == "2": continue
    x, y = float(f["mediana_s"]), 100 * int(f["aciertos"]) / int(f["total"])
    ax.scatter(x, y, s=80, color=NA if f["razonando"] == "si" else AZ, zorder=3)
    dx, dy, ha = des[f["modelo"] + "|" + f["razonando"]]
    ax.annotate(f["modelo"], (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha)
ax.scatter([], [], color=NA, label="razonando"); ax.scatter([], [], color=AZ, label="sin razonar")
ax.set(xscale="log", xlim=(0.15, 40), ylim=(45, 105), xlabel="Mediana por respuesta (s, escala logarítmica)", ylabel="Aciertos estrictos (%)",
       title="Batería de 30 casos × 3 en DGX Spark\noctubre de 2026")
ax.set_xticks([0.3, 1, 3, 10, 30], ["0.3", "1", "3", "10", "30"]); ax.minorticks_off(); ax.grid(alpha=.25)
ax.legend(frameon=False, loc="lower right"); guardar(fig, "dgx-spark-bateria.png")

# 3. Laptop: motores
fig, ejes = plt.subplots(1, 2, figsize=(10, 4.6))
d = filas("laptop-rtx4090.csv")
val = lambda motor, prueba, cache, col: next(float(f[col]) for f in d if f["motor"] == motor and f["prueba"] == prueba
                                             and f["cache_expertos_mib"] == cache and f["contexto"] == "262144")
nom = ["llama.cpp\nsin caché", "llama.cpp\n4 GiB", "llama.cpp\n5 GiB", "Strata"]
gen = [val(m, "una generacion", c, "generacion_tok_s") for m, c in (("llama.cpp", "0"), ("llama.cpp", "4096"), ("llama.cpp", "5120"), ("Strata", ""))]
lec = [val(m, "prompt largo en frio", c, "lectura_tok_s") for m, c in (("llama.cpp", "5120"), ("Strata", ""))]
b = ejes[0].bar(nom, gen, color=[GR, GR, GR, VE]); ejes[0].bar_label(b, fmt="%.1f", padding=3)
ejes[0].set(title="Generación (tok/s)", ylim=(0, 135)); ejes[0].tick_params(axis="x", labelsize=10)
b = ejes[1].bar(["llama.cpp\n5 GiB", "Strata"], lec, color=[GR, VE], width=.55); ejes[1].bar_label(b, fmt="%.0f", padding=3)
ejes[1].set(title="Lectura de 43 921 tokens (tok/s)", ylim=(0, 4500))
fig.suptitle("Laptop RTX 4090 de 16 GB: Qwen4-35B-A3B Q4 con 262K · 2026-12-19", fontsize=13); guardar(fig, "laptop-motores.png")

# 4. Equipos pequeños
d = [f for f in filas("equipos-pequenos.csv") if f["grafica"] == "si"]
d.sort(key=lambda f: float(f["generacion_tok_s"]))
fig, ax = plt.subplots(figsize=(10, 4.8))
b = ax.barh([f"{f['equipo']}\n{f['modelo']} {f['cuant']}" for f in d], [float(f["generacion_tok_s"]) for f in d], color=AZ, height=.62)
ax.bar_label(b, fmt="%.1f", padding=4); ax.tick_params(axis="y", labelsize=10)
ax.set(xlabel="Tokens por segundo, una petición", xlim=(0, 15), title="Equipos pequeños con llama.cpp\nModelos distintos: no es una comparación directa")
guardar(fig, "equipos-pequenos.png")

# 5. Voz
d = [f for f in filas("voz.csv") if f["grafica"] == "si"]
fig, ax = plt.subplots(figsize=(10, 4.4)); d.sort(key=lambda f: float(f["rtf"]), reverse=True)
b = ax.barh([f["etiqueta"] for f in d], [float(f["rtf"]) for f in d], color=[GR if f["valido"] == "no" else VE for f in d], height=.6)
ax.bar_label(b, fmt="%.2f", padding=4); ax.axvline(1, color=NA, ls="--", lw=1.2); ax.text(1.015, 5.6, "tiempo real", color=NA, fontsize=10)
ax.set(xlim=(0, 1.25), xlabel="Segundos de cómputo por segundo de audio (menos es mejor)", title="Voz local"); ax.tick_params(axis="y", labelsize=10)
guardar(fig, "voz.png")

# 6. Qwen3.8-27B: checkpoint y decodificación especulativa
d = [f for f in filas("qwen3.8-especulativa.csv") if f["valido"] == "si" and f["controlador"] == "580.196.07" and f["usuarios"] == "1"]
pr = [("corto", "Prosa\ncorta"), ("espanol", "Español"), ("codigo", "Código"), ("razonamiento", "Razonamiento"), ("largo60k", "Resumen\n60k"), ("agente60k", "Agente\n60k")]
et = [("Inferact", "MTP=3", GR), ("NVIDIA", "MTP=3", AZ), ("NVIDIA", "DFlash2, 7 tokens", VE)]
fig, ax = plt.subplots(figsize=(10.5, 5.2))
for i, (ck, es, col) in enumerate(et):
    y = [next(float(f["tok_s_peticion"]) for f in d if (f["checkpoint"], f["especulativa"], f["prueba"]) == (ck, es, p)) for p, _ in pr]
    b = ax.bar([k + (i - 1) * .27 for k in range(len(pr))], y, width=.25, color=col, label=f"{ck}, {es}")
    ax.bar_label(b, fmt="%.1f", padding=2, fontsize=10)
ax.set_xticks(range(len(pr)), [n for _, n in pr]); ax.set(ylim=(0, 62), ylabel="Tokens por segundo, una petición",
       title="Qwen3.8-27B NVFP4 en un DGX Spark: checkpoint y decodificación especulativa\nvLLM v0.35.0 · 2026-12-23")
ax.legend(frameon=False, loc="upper left"); guardar(fig, "qwen3.8-especulativa.png")
