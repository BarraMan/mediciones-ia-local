# Carga mixta directa al servidor (LLM_URL, por defecto http://localhost:8000) durante N minutos (por defecto 15). Valida contenido de cada respuesta.
# Mezcla: razonamiento, tool calls, imagen, contexto largo 60k (aguja) y cancelación a media respuesta en streaming.
import os, json, sys, time, io, base64, uuid, threading, subprocess, random, http.client, urllib.request, urllib.parse
MIN = float(sys.argv[1]) if len(sys.argv) > 1 else 15; BASE = os.environ.get("LLM_URL", "http://localhost:8000"); U = BASE + "/v1/chat/completions"; MODELO = os.environ.get("MODELO", "qwen3.8-27b"); SALIDA = os.environ.get("SALIDA", "."); CONT = os.environ.get("CONTENEDOR", "qwen38-vllm"); FIN = time.time() + MIN * 60
# Requiere Pillow y la fuente DejaVuSans-Bold; CONTENEDOR = nombre del contenedor Docker a vigilar.
from PIL import Image, ImageDraw, ImageFont
im = Image.new("RGB", (640, 360), "white"); d = ImageDraw.Draw(im); d.text((40, 40), "LOTE 4821", fill="black", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)); d.ellipse((420, 180, 580, 340), fill="red")
bb = io.BytesIO(); im.save(bb, "PNG"); IMG = "data:image/png;base64," + base64.b64encode(bb.getvalue()).decode()
CTX = "\n".join(f"Registro {i}: el lote {i*7%97} salió del almacén {i%13} con {i*3%50} cajas y llegó a la sucursal {i%29} a las {i%24}:{i*11%60:02d}." for i in range(1, 1500))
TOOL = [{"type": "function", "function": {"name": "clima", "description": "Clima actual de una ciudad", "parameters": {"type": "object", "properties": {"ciudad": {"type": "string"}}, "required": ["ciudad"]}}}]
def pide(b):
    b["model"] = MODELO; return json.loads(urllib.request.urlopen(urllib.request.Request(U, json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=900).read())["choices"][0]["message"]
def razon():
    m = pide({"messages": [{"role": "user", "content": f"[{uuid.uuid4().hex}] ¿Cuántos días hay del 3 de marzo de 2026 al 17 de julio de 2026 (sin contar el 3 de marzo, contando el 17 de julio)? Da el número final."}], "max_tokens": 4000, "temperature": 0.6, "top_p": 0.95, "top_k": 20})
    return "136" in (m.get("content") or "")
def herr():
    m = pide({"messages": [{"role": "user", "content": f"¿Qué clima hace en {random.choice(['Uruapan', 'Morelia', 'Colima'])}? Usa la herramienta."}], "tools": TOOL, "max_tokens": 2048})
    tc = m.get("tool_calls") or []; return bool(tc) and tc[0]["function"]["name"] == "clima"
def imagen():
    m = pide({"messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": IMG}}, {"type": "text", "text": "¿Qué texto aparece y de qué color es el círculo? Breve."}]}], "max_tokens": 512, "chat_template_kwargs": {"enable_thinking": False}})
    c = (m.get("content") or "").lower(); return "4821" in c and "roj" in c
def largo():
    m = pide({"messages": [{"role": "user", "content": f"[{uuid.uuid4().hex}]\n" + CTX.replace("Registro 911:", "Nota: la clave de despliegue del servidor Tlaquepaque es AZUL-7342.\nRegistro 911:") + "\n\n¿Cuál es la clave de despliegue del servidor Tlaquepaque? Cópiala exacta."}], "max_tokens": 3000})
    return "AZUL-7342" in (m.get("content") or "")
def cancela():
    pu = urllib.parse.urlparse(BASE); c = http.client.HTTPConnection(pu.hostname, pu.port or 80, timeout=300)
    c.request("POST", "/v1/chat/completions", json.dumps({"model": MODELO, "stream": True, "max_tokens": 3000, "messages": [{"role": "user", "content": "Escribe un ensayo largo sobre la historia de Michoacán."}]}), {"Content-Type": "application/json"})
    r = c.getresponse(); n = 0
    while n < 40:
        l = r.readline()
        if not l: break
        if l.startswith(b"data:"): n += 1
    c.close(); return n >= 40           # cerramos la conexión a media respuesta
TAREAS = [razon, razon, herr, herr, imagen, largo, cancela]
est = {t.__name__: [0, 0] for t in TAREAS}; errs = []; lock = threading.Lock()
def trabajador(i):
    k = i
    while time.time() < FIN:
        t = TAREAS[k % len(TAREAS)]; k += 3
        try: ok = t()
        except Exception as e: ok = False; errs.append(f"{t.__name__}: {e}"[:150])
        with lock: est[t.__name__][0 if ok else 1] += 1
def estado():
    r = subprocess.run(f"docker inspect -f '{{{{.RestartCount}}}} {{{{.State.StartedAt}}}} {{{{.State.Status}}}}' {CONT}; free -m | awk '/^Mem/{{print \"usada\",$3,\"disp\",$7}}'", shell=True, capture_output=True, text=True).stdout.split("\n")
    return {"hora": time.strftime("%T"), "contenedor": r[0], "mem": r[1]}
E = [estado()]; print("inicio", E[0], flush=True)
hs = [threading.Thread(target=trabajador, args=(i,)) for i in range(4)]; [h.start() for h in hs]
time.sleep(MIN * 30); E.append(estado()); print("mitad", E[-1], est, flush=True)
[h.join() for h in hs]; E.append(estado()); print("fin", E[-1], flush=True)
log_err = subprocess.run(f"docker logs --since {int(MIN*60+600)}s {CONT} 2>&1 | grep -cE ' ERROR |Traceback|EngineDeadError|CUDA error'", shell=True, capture_output=True, text=True).stdout.strip()
print("resultado (ok, falla):", est, "| errores cliente:", errs[:10], "| errores en log:", log_err, flush=True)
json.dump({"estados": E, "est": est, "errs": errs, "log_err": log_err}, open(f"{SALIDA}/carga-{time.strftime('%H%M%S')}.json", "w"), ensure_ascii=False, indent=1)
