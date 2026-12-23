# Criba rápida A/B de Expert: 1/2/4 peticiones en español, código, razonamiento y agente con 60k de contexto.
# Valida el CONTENIDO de cada respuesta y lee la aceptación especulativa de /metrics. Uso: python3 -u criba.py <etiqueta> [conc...]
import os, json, sys, time, uuid, re, threading, statistics as st, urllib.request
ET = sys.argv[1]; CONCS = [int(x) for x in sys.argv[2:]] or [1, 2, 4]
U = os.environ.get("LLM_URL", "http://localhost:8000"); MODELO = os.environ.get("MODELO", "qwen3.8-27b"); SALIDA = os.environ.get("SALIDA", "."); OUT = f"{SALIDA}/criba-{ET}-{time.strftime('%H%M%S')}.json"

def contexto():
    p = [f"Registro {i}: el lote {i*7%97} salió del almacén {i%13} con {i*3%50} cajas y llegó a la sucursal {i%29} a las {i%24}:{i*11%60:02d}." for i in range(1, 1500)]
    p.insert(911, "Nota de operaciones: la clave de despliegue del servidor Tlaquepaque es AZUL-7342 y sólo la conoce el turno nocturno.")
    return "\n".join(p)
CTX = contexto()

def v_es(c, r): return bool(re.search(r"[áéíóúñ¿]", c)) and len(re.findall(r"\b(the|and|is|of)\b", c, re.I)) < 3 and len(c) > 400
def v_cod(c, r):
    m = re.search(r"```(?:python)?\n(.*?)```", c, re.S)
    if not m: return False
    try: compile(m.group(1), "x", "exec"); return "def " in m.group(1)
    except SyntaxError: return False
def v_raz(c, r): return "136" in c and len(r) > 50
def v_age(c, r): return "AZUL-7342" in c and re.search(r"\b16\b", c) is not None

ESC = {
 "espanol": (False, 600, "Explica en unas 350 palabras, para un técnico de soporte en México, cómo funciona un respaldo incremental y cuándo conviene uno diferencial.", v_es),
 "codigo": (False, 700, "Escribe en Python una función `fusiona_intervalos(lista)` que fusione intervalos traslapados, con docstring en español y tres pruebas con assert. Responde con un solo bloque ```python.", v_cod),
 "razonamiento": (True, 4000, "¿Cuántos días hay del 3 de marzo de 2026 al 17 de julio de 2026 (sin contar el 3 de marzo y contando el 17 de julio)? Da el número final.", v_raz),
 "agente60k": (True, 3000, CTX + "\n\nEres un agente de operaciones. Busca en los registros anteriores la clave de despliegue del servidor Tlaquepaque, cópiala exacta y di cuánto suman sus cuatro dígitos.", v_age),
}

def metricas():
    t = urllib.request.urlopen(U + "/metrics", timeout=10).read().decode(); d = {}
    for k in ("spec_decode_num_drafts_total", "spec_decode_num_accepted_tokens_total", "spec_decode_num_draft_tokens_total"):
        m = re.search(r"^vllm:" + k + r"\{[^}]*\} ([0-9.e+]+)", t, re.M); d[k] = float(m.group(1)) if m else 0.0
    return d

def una(pensar, maxt, prompt, val, res):
    b = {"model": MODELO, "messages": [{"role": "user", "content": f"[{uuid.uuid4().hex}] " + prompt}], "max_tokens": maxt,
         "stream": True, "stream_options": {"include_usage": True}, "chat_template_kwargs": {"enable_thinking": pensar}}
    if pensar: b.update(temperature=0.6, top_p=0.95, top_k=20)
    else: b.update(temperature=0.7, top_p=0.8, top_k=20)
    t0 = time.time(); t1 = None; u = {}; c = r = ""
    try:
        rq = urllib.request.Request(U + "/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(rq, timeout=1800) as x:
            for l in x:
                if not l.startswith(b"data:") or b"[DONE]" in l: continue
                d = json.loads(l[5:])
                if d.get("usage"): u = d["usage"]
                for ch in d.get("choices") or []:
                    dl = ch.get("delta") or {}; c += dl.get("content") or ""; r += dl.get("reasoning_content") or dl.get("reasoning") or ""
                    if t1 is None and (dl.get("content") or dl.get("reasoning_content") or dl.get("reasoning")): t1 = time.time()
    except Exception as e:
        res.append({"error": str(e)[:200]}); return
    t2 = time.time(); n = u.get("completion_tokens", 0)
    res.append({"ttft": round(t1 - t0, 2), "tok_s": round((n - 1) / max(t2 - t1, 1e-6), 1), "sal": n, "ok": bool(val(c, r)), "muestra": c[-160:].replace("\n", " ")})

R = {"et": ET, "hora": time.strftime("%F %T"), "res": {}}
una(False, 8, "hola", lambda c, r: True, [])
for nom, (pensar, maxt, prompt, val) in ESC.items():
    for conc in CONCS:
        m0 = metricas(); res = []; hs = [threading.Thread(target=una, args=(pensar, maxt, prompt, val, res)) for _ in range(conc)]
        t0 = time.time(); [h.start() for h in hs]; [h.join() for h in hs]; dt = time.time() - t0; m1 = metricas()
        bien = [x for x in res if "error" not in x]
        dr = m1["spec_decode_num_drafts_total"] - m0["spec_decode_num_drafts_total"]; ac = m1["spec_decode_num_accepted_tokens_total"] - m0["spec_decode_num_accepted_tokens_total"]
        dt_ = m1["spec_decode_num_draft_tokens_total"] - m0["spec_decode_num_draft_tokens_total"]
        f = {"tok_s_por_pet": st.median(x["tok_s"] for x in bien) if bien else 0, "tok_s_total": round(sum(x["sal"] for x in bien) / dt, 1),
             "ttft_med": st.median(x["ttft"] for x in bien) if bien else None, "sal_med": st.median(x["sal"] for x in bien) if bien else 0,
             "contenido_ok": f"{sum(x['ok'] for x in bien)}/{conc}", "errores": [x["error"] for x in res if "error" in x],
             "long_acept": round(1 + ac / dr, 2) if dr else None, "tasa_acept": round(ac / dt_, 3) if dt_ else None,
             "muestra": bien[0]["muestra"] if bien else ""}
        R["res"][f"{nom}-c{conc}"] = f
        print(nom, conc, {k: v for k, v in f.items() if k != "muestra"}, flush=True)
        if not all(x.get("ok") for x in bien): print("   muestra:", f["muestra"], flush=True)
json.dump(R, open(OUT, "w"), ensure_ascii=False, indent=1); print("->", OUT)
