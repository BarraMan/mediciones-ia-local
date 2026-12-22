"""Cuenta palabras ajenas o mal escritas en informes en español; otro modelo hace de juez (dos pasadas).
Uso: MODELO_URL=http://127.0.0.1:8001 JUEZ_URL=http://127.0.0.1:8000 python3 idioma.py etiqueta
Servidores compatibles con OpenAI. El juez debe aceptar response_format json_schema."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor as TP
F, E = os.environ.get("MODELO_URL", "http://127.0.0.1:8001"), os.environ.get("JUEZ_URL", "http://127.0.0.1:8000")
def chat(url, b):
    q = urllib.request.Request(url + "/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(q, timeout=900))["choices"][0]["message"].get("content") or ""
def nombre(u): return json.load(urllib.request.urlopen(u + "/v1/models"))["data"][0]["id"]
M, N = nombre(E), nombre(F)
temas = ["el mantenimiento de una bomba centrífuga", "la historia del ferrocarril en México", "la operación de una cocina que solo vende a domicilio", "el respaldo de datos en una empresa pequeña", "la instalación eléctrica de un taller", "el cambio de un sello mecánico", "la seguridad en una planta de gas", "la administración de un almacén"]
L = {"type": "array", "items": {"type": "string"}, "maxItems": 30}
ESQ = {"type": "json_schema", "json_schema": {"name": "errores", "schema": {"type": "object", "properties": {"otro_idioma": L, "mal_escritas": L}, "required": ["otro_idioma", "mal_escritas"]}}}
R = "\nNo cuentes palabras correctas en español, regionalismos, nombres propios, siglas, normas, unidades, código ni anglicismos técnicos de uso común (backup, software, stock, layout)."
def juez(p):
    return json.loads(chat(E, {"model": M, "temperature": 0, "max_tokens": 1200, "response_format": ESQ, "chat_template_kwargs": {"enable_thinking": False}, "messages": [{"role": "user", "content": p}]}))
def revisa(t):
    for _ in (0, 1):
        try:
            a = juez("Lista las palabras de otro idioma metidas por error y las palabras mal escritas o pegadas de este texto en español." + R + "\n\nTEXTO:\n" + t)
            a = {k: sorted({w for w in v if w and w in t}) for k, v in a.items()}
            if not any(a.values()): return a
            b = juez("Verifica estas listas de supuestos errores contra el texto. Devuelve solo las que de verdad son un error." + R + "\n\nLISTAS:\n" + json.dumps(a, ensure_ascii=False) + "\n\nTEXTO:\n" + t)
            return {k: [w for w in a[k] if w in b[k]] for k in a}
        except Exception: pass
for think in (False, True):
    def texto(i): return chat(F, {"model": N, "max_tokens": 6000 if think else 1500, "chat_template_kwargs": {"enable_thinking": think},
        "messages": [{"role": "user", "content": f"Redacta un informe técnico en español, de unas 400 palabras, sobre {temas[i % 8]}. Variante {i // 8}."}]})
    with TP(4) as e: tx = [t for t in e.map(texto, range(24)) if t]
    with TP(4) as e: ok = [r for r in e.map(revisa, tx) if r is not None]
    o = [w for r in ok for w in r["otro_idioma"]]; m = [w for r in ok for w in r["mal_escritas"]]
    print(f"{sys.argv[1]} | {'razonando' if think else 'sin razonar'} | limpios {sum(not any(r.values()) for r in ok)}/{len(ok)} | otro idioma {len(o)} | mal escritas {len(m)} | {sum(len(t.split()) for t in tx)} palabras\n    idioma: {', '.join(o)[:260]}\n    escritura: {', '.join(m)[:260]}", flush=True)
