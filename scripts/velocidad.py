"""Velocidad, documento largo y aciertos de un servidor compatible con OpenAI.
Uso: MODELO_URL=http://127.0.0.1:8001 python3 velocidad.py etiqueta"""
import json, os, re, statistics as S, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
U = os.environ.get("MODELO_URL", "http://127.0.0.1:8001"); N = json.load(urllib.request.urlopen(U + "/v1/models"))["data"][0]["id"]; CJK = re.compile("[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
def pide(txt, n=600, think=False, **k):
    b = {"model": N, "messages": [{"role": "user", "content": txt}], "max_tokens": n, "stream": True,
         "stream_options": {"include_usage": True}, "chat_template_kwargs": {"enable_thinking": think}, **k}
    t0 = time.time(); t1 = t2 = None; out = ""; args = ""; tok = 0
    r = urllib.request.urlopen(urllib.request.Request(U + "/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=600)
    for l in r:
        if not l.startswith(b"data: {"): continue
        d = json.loads(l[6:])
        if d.get("usage"): tok = d["usage"]["completion_tokens"]
        for c in d.get("choices", []):
            m = c["delta"]; x = m.get("content") or ""; tc = m.get("tool_calls") or []
            if x or tc or m.get("reasoning") or m.get("reasoning_content"): t2 = time.time(); t1 = t1 or t2
            out += x; args += "".join((z.get("function") or {}).get("arguments") or "" for z in tc)
    return {"v": (tok - 1) / (t2 - t1) if t1 and t2 > t1 else 0, "ttft": (t1 or time.time()) - t0, "tok": tok, "txt": out, "args": args}
def met():
    s = urllib.request.urlopen(U + "/metrics").read().decode()
    g = lambda n: sum(float(x.split()[-1]) for x in s.splitlines() if x.startswith("vllm:spec_decode_" + n + "_total"))
    return g("num_accepted_tokens"), g("num_drafts")
prosa = ["Explica a detalle cómo funciona una bomba centrífuga y su mantenimiento.", "Escribe un ensayo sobre la historia del ferrocarril en México.", "Describe a fondo cómo se organiza una cocina que solo vende a domicilio."]
cod = ["Escribe en Python una clase completa de inventario con SQLite, altas, bajas, búsquedas y pruebas unitarias.", "Escribe un script de bash completo que respalde carpetas con rsync, rotación, bitácora y manejo de errores.", "Escribe en PHP un CRUD completo de empleados con PDO, validación y paginación."]
try:
    pide("Calentamiento: describe un motor eléctrico.", 300); pide(cod[0], 300)
    a0 = met(); p = [pide(x) for x in prosa for _ in (0, 1)]; c = [pide(x) for x in cod for _ in (0, 1)]; a1 = met()
    def carga(u):
        t = time.time()
        with ThreadPoolExecutor(u) as e: r = list(e.map(pide, [f"Versión {i}. " + (prosa + cod)[i % 6] for i in range(u)]))
        return sum(x["tok"] for x in r) / (time.time() - t)
    k4 = S.mean(carga(4) for _ in (0, 1)); k8 = carga(8)
    largo = "\n".join(f"Registro {i}: la bomba {i % 97} marcó {40 + i * 7 % 53} °C y {i * 13 % 90 / 10} mm/s en el turno {i % 3 + 1}." for i in range(1300)) + "\nLa clave de la válvula es MEZQUITE-4471.\n"
    largo += "\n".join(f"Nota {i}: el técnico {i % 41} revisó el tablero {i * 3 % 77}." for i in range(1300))
    L = pide(largo + "\n\nPrimero di la clave de la válvula. Después redacta un informe amplio de estos registros.", 500)
    T = [{"type": "function", "function": {"name": "leer_sensor", "description": "Lee un sensor", "parameters": {"type": "object", "properties": {"equipo": {"type": "string"}, "minutos": {"type": "integer"}}, "required": ["equipo", "minutos"]}}}]
    ok = 0
    for i in range(10):
        x, y = 17 + i, 23 + 2 * i
        ok += str(x * y - 45) in pide(f"{x} cajas con {y} tornillos y regalo 45. ¿Cuántos quedan? Solo el número, sin separador de miles.", 4000, True)["txt"]
        try: ok += json.loads(pide(f"Lee la bomba {i} de los últimos {i + 5} minutos con la herramienta.", 3000, True, tools=T)["args"])["minutos"] == i + 5
        except Exception: pass
    asi = sum(bool(CJK.search(r["txt"])) for r in p + c)
    ac = (a1[0] - a0[0]) / (a1[1] - a0[1]) if a1[1] > a0[1] else 0
    print(f"{sys.argv[1]} | prosa {S.median(r['v'] for r in p):.0f} | codigo {S.median(r['v'] for r in c):.0f} | 4 usr {k4:.0f} | 8 usr {k8:.0f} | largo {L['v']:.0f} tok/s, inicio {L['ttft']:.1f} s, clave {'si' if 'MEZQUITE-4471' in L['txt'] else 'NO'} | aceptados {ac:.2f} | aciertos {ok}/20 | con CJK {asi}/12", flush=True)
except Exception as e: print(f"{sys.argv[1]} | FALLO LA MEDICION: {e!r}"[:300], flush=True)
