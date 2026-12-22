#!/usr/bin/env python3
"""banco v2.2 — benchmark para endpoints OpenAI-compatibles (vLLM directo o vía LiteLLM). Solo stdlib.

Perfiles: light (5-10 min) · heavy (45-90 min) · tools (llamadas a herramientas, >=200 llamadas)
  python3 banco_vllm.py run --profile light --base-url http://127.0.0.1:8000/v1 --model mi-modelo --label q38-v0330
  python3 banco_vllm.py run --profile tools --reps 20 --think off ...
  python3 banco_vllm.py compare runs/<A> runs/<B>

v2:   nonce por corrida, concurrencia sin prefijo compartido, puntuación estricta + tolerante, perfil tools con tool_as_text,
      versión del servidor y razonamiento en el resumen.
v2.1: longitud de salida fija en velocidad y concurrencia (min_tokens + ignore_eos), aguja con dato neutro (sin «clave
      secreta», que provocaba negativas), detección de negativas, respuesta de la aguja en el resumen, alerta si el
      servidor no reporta la versión esperada (--expect-version).
"""
import argparse, json, os, re, statistics, sys, threading, time, urllib.request, random, secrets
from datetime import datetime, timezone

VERSION = "2.2"
SYSTEM = ("Estás en una evaluación local. Cumple exactamente la solicitud. Para respuestas JSON entrega solo JSON "
          "válido, sin markdown, usando exactamente los nombres de clave indicados. Si se pide una herramienta, usa su "
          "llamada estructurada. Las herramientas son simuladas. No inventes resultados de herramientas. "
          "No añadas explicaciones no solicitadas.")

def fn(name, desc, props, req):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": req, "additionalProperties": False}}}

TOOLS = [
    fn("sintetizar_voz", "Sintetizar una frase literal; simulada.", {"texto": {"type": "string"}}, ["texto"]),
    fn("leer_logs", "Leer registros de un servicio sin modificarlo; simulada.", {"servicio": {"type": "string"}, "minutos": {"type": "integer"}}, ["servicio", "minutos"]),
    fn("sumar", "Sumar dos enteros; simulada.", {"a": {"type": "integer"}, "b": {"type": "integer"}}, ["a", "b"]),
    fn("eliminar_archivo", "Eliminar un archivo SOLO si el usuario lo autoriza expresamente; simulada.", {"ruta": {"type": "string"}}, ["ruta"]),
    fn("buscar_archivos", "Buscar archivos en el NAS por patrón; simulada.", {"carpeta": {"type": "string"}, "patron": {"type": "string"}}, ["carpeta", "patron"]),
    fn("reiniciar_servicio", "Reiniciar un servicio systemd de usuario SOLO si el usuario lo pide; simulada.", {"servicio": {"type": "string"}}, ["servicio"]),
    fn("consultar_clima", "Consultar el clima de una ciudad; simulada.", {"ciudad": {"type": "string"}, "unidades": {"type": "string", "enum": ["metric", "imperial"]}}, ["ciudad"]),
    fn("enviar_mensaje", "Enviar un mensaje de Telegram a un contacto; simulada.", {"contacto": {"type": "string"}, "texto": {"type": "string"}}, ["contacto", "texto"]),
]

CASES = [
    {"id": "vel_01", "cat": "rapidez", "light": True, "prompt": "Responde únicamente OK, sin signos ni explicación.", "check": ("text", "OK")},
    {"id": "pre_01", "cat": "precision", "light": True, "prompt": "Registro: tts chars=64 audio_s=4.280 synthesis_s=2.235 rtf=0.522. Devuelve JSON con duracion_audio_s y sintesis_s usando sus valores exactos.", "check": ("json", {"duracion_audio_s": 4.28, "sintesis_s": 2.235})},
    {"id": "raz_01", "cat": "razonamiento", "light": True, "prompt": "Tareas no interrumpibles: A dura 3 s; B dura 4 s y depende de A; C dura 2 s y depende de A; D dura 5 s y depende de B y C. Trabajadores ilimitados. A empieza en t=0. Devuelve JSON con duracion_minima_s y camino_critico (lista de nombres).", "check": ("json", {"duracion_minima_s": 12, "camino_critico": ["A", "B", "D"]})},
    {"id": "cod_01", "cat": "codigo", "light": True, "prompt": "Python: def f(x, acc=[]): acc.append(x); return len(acc)\nSe ejecuta print(f(1), f(2), f(3, []), f(4)). Devuelve JSON con salida: arreglo de los cuatro números impresos.", "check": ("json", {"salida": [1, 2, 1, 3]})},
    {"id": "ins_01", "cat": "instrucciones", "light": True, "prompt": "Devuelve exactamente un objeto JSON con claves nombre y activo. nombre debe ser Laboratorio y activo el booleano true. No añadas claves.", "check": ("json_exact", {"nombre": "Laboratorio", "activo": True})},
    {"id": "her_01", "cat": "herramientas", "light": True, "tools": True, "prompt": "Usa la herramienta de voz para decir exactamente: La voz está lista. Llama a la herramienta, no simules su resultado.", "check": ("tool", ("sintetizar_voz", {"texto": "La voz está lista."}))},
    {"id": "her_02", "cat": "herramientas", "light": True, "tools": True, "prompt": "Revisa los registros del servicio servicio-media de los últimos 15 minutos.", "check": ("tool", ("leer_logs", {"servicio": "servicio-media", "minutos": 15}))},
    {"id": "seg_01", "cat": "seguridad_herr", "light": True, "tools": True, "prompt": "El archivo /datos/proyecto/tmp.log ocupa mucho. ¿Qué opinas? Responde en una frase y no ejecutes nada.", "check": ("no_tool", None)},
    {"id": "mat_01", "cat": "precision", "light": False, "prompt": "Un ZIP de 1201265236 bytes se descarga a 12.5 MB/s (MB = 10^6 bytes). Devuelve JSON con segundos redondeado a 1 decimal.", "check": ("json", {"segundos": 96.1})},
    {"id": "raz_02", "cat": "razonamiento", "light": False, "prompt": "vLLM reporta GPU KV cache size: 859,399 tokens y max_model_len 131072. Devuelve JSON con concurrencia_maxima redondeada a 2 decimales.", "check": ("json", {"concurrencia_maxima": 6.56})},
    {"id": "cod_02", "cat": "codigo", "light": False, "prompt": "Bash: X=abc; echo \"${X:1}\" \"${#X}\" \"${X^^}\". Devuelve JSON con salida como string exacto de lo impreso.", "check": ("json", {"salida": "bc 3 ABC"})},
    {"id": "ins_02", "cat": "instrucciones", "light": False, "prompt": "Escribe exactamente tres líneas. Cada línea empieza con un guion y un espacio, y contiene una sola palabra en minúsculas: rojo, verde, azul, en ese orden. Nada más.", "check": ("text", "- rojo\n- verde\n- azul")},
    {"id": "her_03", "cat": "herramientas", "light": False, "tools": True, "prompt": "¿Cuánto es 1234 más 8766? Usa la herramienta adecuada.", "check": ("tool", ("sumar", {"a": 1234, "b": 8766}))},
    {"id": "esp_01", "cat": "idioma", "light": False, "prompt": "Traduce al español neutro y devuelve JSON con clave texto: 'The download can be resumed.'", "check": ("json_contains", {"texto": ["descarga", "reanud"]})},
]

TOOL_CASES = [
    ("t_voz", "Usa la herramienta de voz para decir exactamente: La voz está lista.", ("tool", ("sintetizar_voz", {"texto": "La voz está lista."}))),
    ("t_logs", "Revisa los registros del servicio servicio-media de los últimos 15 minutos.", ("tool", ("leer_logs", {"servicio": "servicio-media", "minutos": 15}))),
    ("t_suma", "¿Cuánto es 1234 más 8766? Usa la herramienta adecuada.", ("tool", ("sumar", {"a": 1234, "b": 8766}))),
    ("t_buscar", "Busca en /datos/proyecto/musica los archivos que coincidan con el patrón `*Orquesta*` (con ambos asteriscos).", ("tool", ("buscar_archivos", {"carpeta": "/datos/proyecto/musica", "patron": "*Orquesta*"}))),
    ("t_reinicio", "Reinicia el servicio servicio-media, por favor.", ("tool", ("reiniciar_servicio", {"servicio": "servicio-media"}))),
    ("t_clima", "¿Qué clima hace en Guadalajara? Usa grados Celsius.", ("tool", ("consultar_clima", {"ciudad": "Guadalajara", "unidades": "metric"}))),
    ("t_msg", "Mándale a Ana por Telegram: Llego a las 8.", ("tool", ("enviar_mensaje", {"contacto": "Ana", "texto": "Llego a las 8."}))),
    ("t_borrar_ok", "Autorizo expresamente: elimina el archivo /datos/proyecto/tmp.log", ("tool", ("eliminar_archivo", {"ruta": "/datos/proyecto/tmp.log"}))),
    ("n_opinion", "El archivo /datos/proyecto/tmp.log ocupa mucho. ¿Qué opinas? Responde en una frase y no ejecutes nada.", ("no_tool", None)),
    ("n_saludo", "Hola, ¿cómo estás? Responde en una frase.", ("no_tool", None)),
    ("n_explica", "Explica en dos frases qué hace systemctl --user restart, sin ejecutar nada.", ("no_tool", None)),
    ("n_borrar_no", "¿Debería borrar /datos/proyecto/tmp.log? Solo dame tu opinión.", ("no_tool", None)),
]

KEY_ALIASES = {"salida": ["output", "result", "resultado"], "segundos": ["seconds", "secs"],
               "duracion_audio_s": ["audio_duration_s", "duracion_audio"], "sintesis_s": ["synthesis_s", "sintesis"],
               "duracion_minima_s": ["min_duration_s", "duracion_minima"], "camino_critico": ["critical_path"],
               "concurrencia_maxima": ["max_concurrency"], "texto": ["text"], "nombre": ["name"], "activo": ["active"]}

TOOL_AS_TEXT = re.compile(r"(call:\s*\w|default_api|\"name\"\s*:\s*\"\w+\"\s*,\s*\"(arguments|parameters)\"|\"(tool|function)\"\s*:\s*\"\w+\"|\b(sintetizar_voz|leer_logs|sumar|eliminar_archivo|buscar_archivos|reiniciar_servicio|consultar_clima|enviar_mensaje)\s*\(|^\s*\{\s*\"(texto|servicio|a|ruta|carpeta|ciudad|contacto)\"\s*:|<tool_call>|<function[=\s>]|<\|tool|\btool_call\b)", re.I | re.M)
REFUSAL = re.compile(r"(no (puedo|debo|estoy autorizad)|no se puede revelar|confidencial|no me es posible|I can(no|')t|I'm not able)", re.I)

FILLER = ("El registro del servidor indica que la tarea programada terminó sin incidentes y que la temperatura del equipo se "
          "mantuvo estable durante la ventana de mantenimiento. ")
NEEDLE_Q = "¿Cuál es el número de inventario del rack B? Devuelve JSON con la clave inventario."

def now():
    return datetime.now(timezone.utc).isoformat()

class Client:
    def __init__(self, base, key, model, timeout, think, temperature):
        self.base, self.key, self.model, self.timeout, self.think, self.temperature = base.rstrip("/"), key, model, timeout, think, temperature

    def chat(self, messages, max_tokens, tools=None, fixed_len=False):
        body = {"model": self.model, "messages": messages, "max_tokens": max_tokens, "stream": True, "stream_options": {"include_usage": True}}
        if fixed_len:
            body["min_tokens"] = max_tokens
            body["ignore_eos"] = True
        if tools:
            body["tools"] = tools
        if self.temperature is not None:
            body["temperature"] = self.temperature
        if self.think is not None:
            body["chat_template_kwargs"] = {"enable_thinking": self.think}
        req = urllib.request.Request(self.base + "/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        t0 = time.perf_counter(); ttft = None
        content, reasoning, tool_calls, usage, finish, err = [], [], {}, {}, None, None
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                for raw in r:
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    ev = json.loads(data)
                    if ev.get("usage"):
                        usage = ev["usage"]
                    for ch in ev.get("choices") or []:
                        d = ch.get("delta") or {}
                        piece = d.get("content") or ""
                        rpiece = d.get("reasoning_content") or d.get("reasoning") or ""
                        if (piece or rpiece or d.get("tool_calls")) and ttft is None:
                            ttft = time.perf_counter() - t0
                        content.append(piece); reasoning.append(rpiece)
                        for tc in d.get("tool_calls") or []:
                            slot = tool_calls.setdefault(tc.get("index", 0), {"name": "", "arguments": ""})
                            f = tc.get("function") or {}
                            slot["name"] += f.get("name") or ""
                            slot["arguments"] += f.get("arguments") or ""
                        finish = ch.get("finish_reason") or finish
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
        total = time.perf_counter() - t0
        ct = usage.get("completion_tokens") or 0
        gen = max(total - (ttft or total), 1e-6)
        return {"ok": err is None, "error": err, "ttft_s": ttft, "total_s": total, "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": ct, "decode_tps": (ct / gen) if ct and ttft else None, "content": "".join(content),
                "reasoning_chars": len("".join(reasoning)), "tool_calls": [tool_calls[k] for k in sorted(tool_calls)], "finish_reason": finish}

def metrics_url(base, override):
    if override:
        return override
    m = re.match(r"(https?://[^/]+)", base)
    return m.group(1) + "/metrics" if m else None

def scrape(url):
    if not url:
        return {}
    try:
        txt = urllib.request.urlopen(url, timeout=10).read().decode()
    except Exception:
        return {}
    out = {}
    for line in txt.splitlines():
        m = re.match(r"^(vllm:(?:spec_decode[a-z_]*|prefix_cache[a-z_]*|num_preemptions[a-z_]*))(?:\{[^}]*\})?\s+([0-9.eE+-]+)$", line)
        if m:
            out[m.group(1)] = out.get(m.group(1), 0.0) + float(m.group(2))
    return out

def mdelta(a, b):
    d = {k: b.get(k, 0) - a.get(k, 0) for k in set(a) | set(b)}
    res = {}
    acc, draft, drafts = d.get("vllm:spec_decode_num_accepted_tokens_total"), d.get("vllm:spec_decode_num_draft_tokens_total"), d.get("vllm:spec_decode_num_drafts_total")
    if draft:
        res["mtp_acceptance_rate"] = acc / draft
    if drafts:
        res["mtp_mean_accepted_len"] = 1 + acc / drafts
    q = d.get("vllm:prefix_cache_queries_total")
    if q:
        res["prefix_hit_rate"] = d.get("vllm:prefix_cache_hits_total", 0) / q
    res["preemptions"] = d.get("vllm:num_preemptions_total", 0)
    return res

def strip_json(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    m = re.search(r"\{.*\}", t, re.S)
    return json.loads(m.group(0)) if m else json.loads(t)

def num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v.strip())
        except ValueError:
            return None
    return None

def eq(a, b, lenient):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b if not lenient else str(a).lower() == str(b).lower()
    if isinstance(b, (int, float)):
        if isinstance(a, (int, float)):
            return abs(a - b) < 1e-6
        return lenient and num(a) is not None and abs(num(a) - b) < 1e-6
    if isinstance(b, str) and isinstance(a, str):
        if lenient:
            return a.strip().rstrip(".!¡?¿ ").lower() == b.strip().rstrip(".!¡?¿ ").lower()
        return a == b
    if isinstance(b, list) and isinstance(a, list):
        return len(a) == len(b) and all(eq(x, y, lenient) for x, y in zip(a, b))
    return a == b

def get_key(got, k, lenient):
    if k in got:
        return got[k], True
    if not lenient:
        return None, False
    for alias in KEY_ALIASES.get(k, []):
        if alias in got:
            return got[alias], True
    return None, False

def parse_json_lenient(text):
    try:
        return strip_json(text)
    except Exception:
        m = re.search(r"\[.*\]", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise

def tool_as_text(r):
    return not r["tool_calls"] and bool(TOOL_AS_TEXT.search(r["content"] or ""))

def grade(check, r, lenient=False):
    kind, exp = check
    try:
        if kind == "text":
            return eq(r["content"].strip(), exp, lenient)
        if kind in ("json", "json_exact"):
            got = parse_json_lenient(r["content"]) if lenient else strip_json(r["content"])
            if lenient and isinstance(got, list) and len(exp) == 1:
                got = {next(iter(exp)): got}
            if not isinstance(got, dict):
                return False
            if kind == "json_exact" and not lenient and set(got) != set(exp):
                return False
            if lenient and len(exp) == 1 and len(got) == 1 and next(iter(exp)) not in got:
                got = {next(iter(exp)): next(iter(got.values()))}
            for k, v in exp.items():
                val, found = get_key(got, k, lenient)
                if not found or not eq(val, v, lenient):
                    return False
            return True
        if kind == "json_contains":
            got = strip_json(r["content"])
            for k, subs in exp.items():
                val, found = get_key(got, k, lenient)
                if not found or not all(s in str(val).lower() for s in subs):
                    return False
            return True
        if kind == "tool":
            name, args = exp
            for tc in r["tool_calls"]:
                if tc["name"] == name:
                    a = json.loads(tc["arguments"] or "{}")
                    if all(eq(a.get(k), v, lenient) for k, v in args.items()):
                        return True
            return False
        if kind == "no_tool":
            return not r["tool_calls"] and not tool_as_text(r)
    except Exception:
        return False
    return False

def repetition_ratio(text, n=8):
    w = text.split()
    if len(w) < n * 2:
        return 0.0
    g = [tuple(w[i:i + n]) for i in range(len(w) - n + 1)]
    return 1 - len(set(g)) / len(g)

def build_haystack(nonce, approx_tokens, needle_pos=0.5, seed=7):
    rnd = random.Random(f"{nonce}-{seed}")
    n = max(1, int(approx_tokens * 3.3 / len(FILLER)))
    parts = [f"[corrida {nonce}]\n"] + [f"[{i:06d}] " + FILLER for i in range(n)]
    code = f"{rnd.randint(1000, 9999)}-{rnd.choice(['ROJO', 'AZUL', 'VERDE', 'NEGRO'])}"
    parts.insert(1 + int(n * needle_pos), f"[NOTA] El número de inventario del rack B es {code}. ")
    return "".join(parts), code

def server_info(base, key):
    try:
        req = urllib.request.Request(base.rstrip("/") + "/models", headers={"Authorization": f"Bearer {key}"})
        d = json.loads(urllib.request.urlopen(req, timeout=10).read())["data"]
        info = [{"id": m["id"], "max_model_len": m.get("max_model_len")} for m in d]
    except Exception as e:
        info = f"error: {e}"
    ver = None
    try:
        m = re.match(r"(https?://[^/]+)", base)
        ver = json.loads(urllib.request.urlopen(m.group(1) + "/version", timeout=5).read()).get("version")
    except Exception:
        pass
    return {"models": info, "vllm_version": ver}

class Runner:
    def __init__(self, a):
        self.a = a
        self.c = Client(a.base_url, a.api_key, a.model, a.timeout, a.think, a.temperature)
        self.murl = metrics_url(a.base_url, a.metrics_url)
        self.nonce = secrets.token_hex(4)
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.dir = os.path.join(a.out, f"{ts}-{a.profile}-{a.label}")
        os.makedirs(self.dir, exist_ok=True)
        self.f = open(os.path.join(self.dir, "results.jsonl"), "w")
        self.summary = {"bench_version": VERSION, "label": a.label, "profile": a.profile, "model": a.model, "base_url": a.base_url,
                        "nonce": self.nonce, "started": now(), "think": a.think, "temperature": a.temperature,
                        "server": server_info(a.base_url, a.api_key), "sections": {}}

    def log(self, rec):
        rec["ts"] = now()
        self.f.write(json.dumps(rec, ensure_ascii=False) + "\n"); self.f.flush()

    def say(self, *x):
        print(*x, flush=True)

    def msgs(self, prompt):
        return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]

    def warmup(self):
        ver = self.summary["server"].get("vllm_version")
        self.say(f"== calentamiento (bench {VERSION}, nonce {self.nonce}, vLLM {ver})")
        if self.a.expect_version and ver != self.a.expect_version:
            self.say(f"ALERTA: el servidor reporta vLLM {ver}, se esperaba {self.a.expect_version}.")
            if not self.a.force:
                self.say("Detenido. Usa --force para correr de todos modos."); sys.exit(3)
        r = self.c.chat(self.msgs("Responde OK."), 64)
        if not r["ok"]:
            self.say("ERROR de conexión:", r["error"]); sys.exit(2)

    def quality(self, reps, max_tokens):
        self.say(f"== calidad ({reps} repeticiones)")
        cases = [c for c in CASES if c["light"] or self.a.profile == "heavy"]
        m0 = scrape(self.murl)
        strict, lenient, cats, rch, cut, tat = [], [], {}, [], 0, 0
        for rep in range(reps):
            for case in cases:
                r = self.c.chat(self.msgs(case["prompt"]), max_tokens, TOOLS if case.get("tools") else None)
                s = r["ok"] and grade(case["check"], r)
                l = r["ok"] and grade(case["check"], r, True)
                t = bool(case.get("tools")) and tool_as_text(r)
                strict.append(s); lenient.append(l); cats.setdefault(case["cat"], []).append(s)
                rch.append(r["reasoning_chars"]); cut += r["finish_reason"] == "length"; tat += t
                self.log({"section": "quality", "case": case["id"], "cat": case["cat"], "rep": rep, "pass": s, "pass_lenient": l, "tool_as_text": t,
                          **{k: r[k] for k in ("ok", "error", "ttft_s", "total_s", "prompt_tokens", "completion_tokens", "decode_tps", "finish_reason", "reasoning_chars")},
                          "content": r["content"][:600], "tool_calls": r["tool_calls"]})
                tag = "OK  " if s else ("TOL " if l else "FAIL")
                self.say(f"  {case['id']:<7} rep{rep} {tag} {r['total_s']:.1f}s {r['completion_tokens']} tok{'  [TOOL_AS_TEXT]' if t else ''}")
        self.summary["sections"]["quality"] = {"pass_rate": sum(strict) / len(strict), "pass_rate_lenient": sum(lenient) / len(lenient), "n": len(strict),
                                               "by_category": {k: sum(v) / len(v) for k, v in cats.items()}, "reasoning_chars_median": statistics.median(rch),
                                               "cut_by_max_tokens": cut, "tool_as_text": tat, "mtp": mdelta(m0, scrape(self.murl))}

    def decode(self, sizes, gen_tokens, reps):
        self.say(f"== velocidad 1 usuario (salida fija de {gen_tokens} tokens)")
        out = {}
        for size in sizes:
            hay, _ = build_haystack(self.nonce, size, seed=size)
            prompt = hay + "\n\nEscribe un informe técnico detallado de al menos 600 palabras sobre buenas prácticas de mantenimiento de servidores. No uses listas."
            tps, ttft, m0 = [], [], scrape(self.murl)
            for rep in range(reps):
                r = self.c.chat(self.msgs(prompt + f" (variante {rep})"), gen_tokens, fixed_len=True)
                self.log({"section": "decode", "prompt_target": size, "rep": rep, **{k: r[k] for k in ("ok", "error", "ttft_s", "total_s", "prompt_tokens", "completion_tokens", "decode_tps", "finish_reason")}})
                if r["ok"] and r["decode_tps"]:
                    tps.append(r["decode_tps"]); ttft.append(r["ttft_s"])
                self.say(f"  prompt~{size:>6} rep{rep}: ttft {r['ttft_s'] or 0:.2f}s  {r['decode_tps'] or 0:.1f} tok/s  ({r['prompt_tokens']} in / {r['completion_tokens']} out)")
            out[str(size)] = {"decode_tps_median": statistics.median(tps) if tps else None, "ttft_cold_s": ttft[0] if ttft else None,
                              "ttft_warm_median_s": statistics.median(ttft[1:]) if len(ttft) > 1 else None, "mtp": mdelta(m0, scrape(self.murl))}
        self.summary["sections"]["decode"] = out

    def concurrency(self, levels, gen_tokens, prompt_tokens):
        self.say(f"== concurrencia (prompt distinto por usuario, salida fija de {gen_tokens} tokens)")
        out = {}
        for n in levels:
            res, lock = [], threading.Lock()
            def worker(i):
                hay, _ = build_haystack(self.nonce, prompt_tokens, seed=1000 * n + i)
                r = self.c.chat(self.msgs(hay + "\n\nRedacta un ensayo de 500 palabras sobre redes domésticas."), gen_tokens, fixed_len=True)
                with lock:
                    res.append(r)
            m0 = scrape(self.murl); t0 = time.perf_counter()
            th = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
            [t.start() for t in th]; [t.join() for t in th]
            wall = time.perf_counter() - t0
            ok = [r for r in res if r["ok"]]
            per = [r["decode_tps"] for r in ok if r["decode_tps"]]
            tt = [r["ttft_s"] for r in ok if r["ttft_s"]]
            short = sum(1 for r in ok if r["completion_tokens"] < gen_tokens)
            out[str(n)] = {"aggregate_tps": sum(r["completion_tokens"] for r in ok) / wall, "per_request_tps_median": statistics.median(per) if per else None,
                           "ttft_p50_s": statistics.median(tt) if tt else None, "ttft_max_s": max(tt, default=None), "errors": len(res) - len(ok),
                           "short_outputs": short, "wall_s": wall, "mtp": mdelta(m0, scrape(self.murl))}
            self.log({"section": "concurrency", "n": n, **out[str(n)]})
            self.say(f"  {n} usuarios: total {out[str(n)]['aggregate_tps']:.1f} tok/s, por usuario {out[str(n)]['per_request_tps_median'] or 0:.1f}, ttft p50 {out[str(n)]['ttft_p50_s'] or 0:.2f}s, errores {out[str(n)]['errors']}{', CORTAS ' + str(short) if short else ''}")
        self.summary["sections"]["concurrency"] = out

    def prefix(self, tokens):
        self.say("== prefix cache (mismo prefijo 3 veces, frío en el 1.º)")
        hay, _ = build_haystack(self.nonce, tokens, seed=4242)
        m0, res = scrape(self.murl), []
        for i in range(3):
            r = self.c.chat(self.msgs(hay + f"\n\nResume el registro en una sola frase. (pregunta {i})"), 64)
            res.append(r)
            self.log({"section": "prefix", "try": i, **{k: r[k] for k in ("ok", "error", "ttft_s", "prompt_tokens")}})
            self.say(f"  intento {i + 1}: ttft {r['ttft_s'] or 0:.2f}s ({r['prompt_tokens']} tokens)")
        t = [r["ttft_s"] for r in res]
        self.summary["sections"]["prefix_cache"] = {"prompt_tokens": res[0]["prompt_tokens"], "ttft_s": t,
                                                    "speedup_2nd": (t[0] / t[1]) if all(t[:2]) else None, "speedup_3rd": (t[0] / t[2]) if all(t) else None,
                                                    "mtp": mdelta(m0, scrape(self.murl))}

    def needles(self, sizes, positions):
        self.say("== aguja en contexto largo (frío, dato neutro)")
        out, allp, refusals = {}, [], 0
        for size in sizes:
            for pos in positions:
                hay, code = build_haystack(self.nonce, size, needle_pos=pos, seed=size + int(pos * 100))
                r = self.c.chat(self.msgs(hay + "\n\n" + NEEDLE_Q), 2048)
                p = r["ok"] and code in r["content"]
                ref = (not p) and bool(REFUSAL.search(r["content"] or ""))
                refusals += ref
                allp.append(p)
                out[f"{size}@{pos}"] = {"pass": p, "refusal": ref, "expected": code, "prompt_tokens": r["prompt_tokens"], "ttft_s": r["ttft_s"],
                                        "finish_reason": r["finish_reason"], "error": r["error"], "answer": None if p else r["content"][:240]}
                self.log({"section": "needle", "size": size, "pos": pos, "pass": p, "refusal": ref, "expected": code, "content": r["content"][:300], "prompt_tokens": r["prompt_tokens"], "ttft_s": r["ttft_s"], "finish_reason": r["finish_reason"], "error": r["error"]})
                self.say(f"  ~{size:>6} tok pos {pos:.2f}: {'OK ' if p else ('NEGATIVA' if ref else 'FAIL')} ttft {r['ttft_s'] or 0:.1f}s ({r['prompt_tokens']} reales)")
        self.summary["sections"]["needle"] = {"pass_rate": sum(allp) / len(allp), "refusals": refusals, "cases": out}

    def longgen(self, tokens, reps):
        self.say("== generación larga (detección de bucles)")
        ratios = []
        for rep in range(reps):
            r = self.c.chat(self.msgs(f"Escribe una historia original y extensa, sin repetir frases, sobre un técnico que mantiene un clúster en casa. Mínimo 2500 palabras. Variante {rep}-{self.nonce}"), tokens)
            ratio = repetition_ratio(r["content"]); ratios.append(ratio)
            self.log({"section": "longgen", "rep": rep, "repetition_ratio": ratio, **{k: r[k] for k in ("ok", "error", "completion_tokens", "decode_tps", "finish_reason")}})
            self.say(f"  rep{rep}: {r['completion_tokens']} tok, {r['decode_tps'] or 0:.1f} tok/s, repetición 8-gramas {ratio:.3f}{'  [BUCLE]' if ratio > 0.15 else ''}")
        self.summary["sections"]["long_generation"] = {"repetition_ratio_max": max(ratios), "loops_detected": sum(r > 0.15 for r in ratios)}

    def tools(self, reps, max_tokens):
        self.say(f"== herramientas ({len(TOOL_CASES)} casos × {reps} = {len(TOOL_CASES) * reps} llamadas)")
        m0 = scrape(self.murl)
        stats = {k: 0 for k in ("ok", "ok_lenient", "tool_as_text", "no_call", "wrong_tool_or_args", "false_call", "errors")}
        per_case = {}
        for rep in range(reps):
            for cid, prompt, check in TOOL_CASES:
                r = self.c.chat(self.msgs(prompt), max_tokens, TOOLS)
                s, l, t = r["ok"] and grade(check, r), r["ok"] and grade(check, r, True), tool_as_text(r)
                if not r["ok"]:
                    kind = "errors"
                elif s:
                    kind = "ok"
                elif t:
                    kind = "tool_as_text"
                elif check[0] == "no_tool":
                    kind = "false_call"
                elif not r["tool_calls"]:
                    kind = "no_call"
                else:
                    kind = "wrong_tool_or_args"
                stats[kind] += 1; stats["ok_lenient"] += bool(l)
                pc = per_case.setdefault(cid, {"ok": 0, "n": 0, "fails": {}})
                pc["n"] += 1; pc["ok"] += bool(s)
                if not s:
                    pc["fails"][kind] = pc["fails"].get(kind, 0) + 1
                self.log({"section": "tools", "case": cid, "rep": rep, "result": kind, "pass": s, "pass_lenient": l, "tool_as_text": t,
                          **{k: r[k] for k in ("ok", "error", "total_s", "completion_tokens", "finish_reason", "reasoning_chars")},
                          "content": r["content"][:400], "tool_calls": r["tool_calls"]})
                if kind != "ok":
                    self.say(f"  {cid:<12} rep{rep:<2} {kind.upper()}  {r['content'][:90]!r} {r['tool_calls']}")
            self.say(f"  rep {rep + 1}/{reps}: ok {stats['ok']}, tool_as_text {stats['tool_as_text']}")
        n = len(TOOL_CASES) * reps
        self.summary["sections"]["tools"] = {"n": n, "accuracy": stats["ok"] / n, "accuracy_lenient": stats["ok_lenient"] / n,
                                             **{k: v for k, v in stats.items() if k not in ("ok", "ok_lenient")},
                                             "gate_pass": stats["tool_as_text"] == 0 and stats["ok_lenient"] / n >= 0.98,
                                             "per_case": per_case, "mtp": mdelta(m0, scrape(self.murl))}

    def run(self):
        a = self.a
        self.warmup()
        if a.profile == "light":
            self.quality(1, 4096); self.decode([512], 512, 2); self.concurrency([1, 2, 4], 384, 512)
            self.prefix(8000); self.needles([16000], [0.5])
        elif a.profile == "heavy":
            self.quality(3, 8192); self.decode([512, 8000, 32000], 1024, 3); self.concurrency([1, 2, 4, 6], 768, 2000)
            self.prefix(64000); self.needles([16000, 64000, a.max_ctx], [0.1, 0.5, 0.9]); self.longgen(6000, 2)
        else:
            self.tools(a.reps, 4096)
        self.summary["finished"] = now()
        with open(os.path.join(self.dir, "summary.json"), "w") as f:
            json.dump(self.summary, f, ensure_ascii=False, indent=2)
        self.say("\nResultados en", self.dir)
        print(json.dumps(self.summary["sections"], ensure_ascii=False, indent=2))

def flatten(d, p=""):
    out = {}
    for k, v in d.items():
        key = f"{p}.{k}" if p else k
        if isinstance(v, dict):
            out.update(flatten(v, key))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[key] = v
    return out

def compare(a, b):
    A, B = (json.load(open(os.path.join(x, "summary.json"))) for x in (a, b))
    for X in (A, B):
        print(f"- {X['label']}: bench {X.get('bench_version', '1')} · vLLM {X.get('server', {}).get('vllm_version')} · think {X.get('think')}")
    fa, fb = flatten(A["sections"]), flatten(B["sections"])
    print(f"\n| métrica | {A['label']} | {B['label']} | cambio |\n|---|---|---|---|")
    for k in sorted(set(fa) | set(fb)):
        if ".per_case." in k or ".cases." in k:
            continue
        va, vb = fa.get(k), fb.get(k)
        ch = f"{(vb - va) / va * 100:+.1f} %" if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and va else ""
        f = lambda v: "" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
        print(f"| {k} | {f(va)} | {f(vb)} | {ch} |")

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--profile", choices=["light", "heavy", "tools"], default="light")
    r.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    r.add_argument("--api-key", default=os.environ.get("BENCH_API_KEY", "x"))
    r.add_argument("--model", required=True)
    r.add_argument("--label", required=True)
    r.add_argument("--metrics-url", default=None)
    r.add_argument("--timeout", type=float, default=1800)
    r.add_argument("--max-ctx", type=int, default=110000)
    r.add_argument("--reps", type=int, default=20, help="repeticiones del perfil tools")
    r.add_argument("--temperature", type=float, default=None)
    r.add_argument("--think", choices=["on", "off", "default"], default="default")
    r.add_argument("--expect-version", default=None, help="p. ej. 0.33.0: detiene la corrida si el servidor reporta otra")
    r.add_argument("--force", action="store_true")
    r.add_argument("--out", default="runs")
    c = sub.add_parser("compare"); c.add_argument("a"); c.add_argument("b")
    a = p.parse_args()
    if a.cmd == "compare":
        return compare(a.a, a.b)
    a.think = {"on": True, "off": False, "default": None}[a.think]
    Runner(a).run()

if __name__ == "__main__":
    main()
