import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

import rag

load_dotenv()
# Tiempo máximo de 90 s por llamada (el valor va en milisegundos)
client = genai.Client(http_options=types.HttpOptions(timeout=90_000))

PROMPT = (
    "Una clínica abre de 9:00 a 20:00 de lunes a viernes. "
    "¿A qué hora abre los viernes? Responde en una frase."
)
EXCLUIR = ("live", "image", "tts", "audio", "embed", "native", "robotics", "computer")


def probar(modelo, etiqueta, config=None):
    t = time.perf_counter()
    try:
        r = client.models.generate_content(model=modelo, contents=PROMPT, config=config)
        seg = time.perf_counter() - t
        pensados = getattr(r.usage_metadata, "thoughts_token_count", None)
        print(f"{etiqueta:<52}{seg:6.1f}s   tokens de pensamiento: {pensados}")
    except Exception as e:
        seg = time.perf_counter() - t
        print(f"{etiqueta:<52}{seg:6.1f}s   ERROR: {str(e)[:110]}")
    time.sleep(3)


actual = rag.MODELO_CHAT
print("Probando (cada llamada tiene un máximo de 90 s)...\n")

probar(actual, f"{actual} (normal)")
probar(
    actual,
    f"{actual} (razonamiento reducido)",
    types.GenerateContentConfig(thinking_config=types.ThinkingConfig(thinking_level="low")),
)

otros = []
for m in client.models.list():
    nombre = m.name
    if "generateContent" not in (m.supported_actions or []):
        continue
    if "flash" not in nombre or nombre == actual or nombre.removeprefix("models/") == actual.removeprefix("models/"):
        continue
    if any(x in nombre for x in EXCLUIR):
        continue
    otros.append(nombre)

for nombre in otros[:4]:
    probar(nombre, nombre)