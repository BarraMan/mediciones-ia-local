# Banco de velocidad LLM (corto y largo ~60k, concurrencia 1 y 4) contra un servidor compatible con OpenAI.
# Uso: LLM_URL=http://localhost:8000 MODELO=qwen3.8-27b python3 bench.py <etiqueta>
# Nota: la versión original también medía Whisper y TTS en otra máquina; esa parte se quitó.
import os, json, sys, time, uuid, statistics as st, subprocess, urllib.request, threading
ET = sys.argv[1]; QUE = "llm"
LLM = os.environ.get("LLM_URL", "http://localhost:8000"); MODELO = os.environ.get("MODELO", "qwen3.8-27b"); SALIDA = os.environ.get("SALIDA", ".")
OUT = f"{SALIDA}/{ET}-{time.strftime('%H%M%S')}.json"; R = {"et": ET, "hora": time.strftime("%F %T")}
CORTO = "Escribe un relato de unas 350 palabras sobre un taller mecánico en Guadalajara al amanecer."
def largo():
    p = [f"Registro {i}: el lote {i*7%97} salió del almacén {i%13} con {i*3%50} cajas y llegó a la sucursal {i%29} a las {i%24}:{i*11%60:02d}." for i in range(1, 1500)]
    return "\n".join(p) + "\n\nResume en unas 300 palabras los patrones que veas en estos registros."
LARGO = largo()
def una(prompt, res):
    b = {"model": MODELO, "messages": [{"role": "user", "content": f"[{uuid.uuid4().hex}] " + prompt}],
         "max_tokens": 512, "temperature": 0, "stream": True, "stream_options": {"include_usage": True},
         "chat_template_kwargs": {"enable_thinking": False}}
    t0 = time.time(); t1 = None; u = {}
    rq = urllib.request.Request(LLM + "/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(rq, timeout=900) as x:
        for l in x:
            if not l.startswith(b"data:") or b"[DONE]" in l: continue
            d = json.loads(l[5:])
            if d.get("usage"): u = d["usage"]
            for c in d.get("choices") or []:
                if t1 is None and ((c.get("delta") or {}).get("content") or (c.get("delta") or {}).get("reasoning_content")): t1 = time.time()
    t2 = time.time(); n = u.get("completion_tokens", 0)
    res.append({"ttft": round(t1 - t0, 3), "tok_s": round((n - 1) / (t2 - t1), 1), "sal": n, "ent": u.get("prompt_tokens")})
def tanda(prompt, conc):
    filas = []
    for _ in range(3):
        res = []; hs = [threading.Thread(target=una, args=(prompt, res)) for _ in range(conc)]
        t0 = time.time(); [h.start() for h in hs]; [h.join() for h in hs]
        filas.append({"ttft_med": st.median(r["ttft"] for r in res), "tok_s_por_pet": st.median(r["tok_s"] for r in res),
                      "tok_s_total": round(sum(r["sal"] for r in res) / (time.time() - t0), 1), "ent": res[0]["ent"], "sal_med": st.median(r["sal"] for r in res)})
    return {k: st.median(f[k] for f in filas) for k in filas[0]}
def mem():
    m = subprocess.run("free -m | awk '/^Mem/{print $3}'", shell=True, capture_output=True, text=True).stdout.strip()
    g = subprocess.run("nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip()
    return {"ram_usada_mib": int(m), "gpu_procesos": g.splitlines()}
R["mem_antes"] = mem()
if QUE in ("llm", "todo"):
    una("hola", []); R["llm"] = {}
    for nom, p in (("corto", CORTO), ("largo", LARGO)):
        for c in (1, 4): R["llm"][f"{nom}-c{c}"] = tanda(p, c); print(nom, c, R["llm"][f"{nom}-c{c}"], flush=True)
R["mem_despues"] = mem(); json.dump(R, open(OUT, "w"), ensure_ascii=False, indent=1); print("->", OUT)
