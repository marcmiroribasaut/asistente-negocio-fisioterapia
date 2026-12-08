import csv
import re
from datetime import datetime
from pathlib import Path

import streamlit as st

import rag

LIMITE_PREGUNTAS = 8  # por sesión; el plan gratuito da muy pocas llamadas al día
ARCHIVO_DERIVACIONES = Path("datos/derivaciones.csv")
MENSAJE_FALLO = (
    "Ahora mismo no puedo responder a tu consulta. "
    "Si quieres, el equipo te atiende personalmente. [DERIVAR]"
)

st.set_page_config(page_title=f"{rag.NEGOCIO} - Asistente", page_icon="💬")
st.title(f"💬 Asistente de {rag.NEGOCIO}")
st.caption(
    "Resuelvo dudas sobre horarios, precios y servicios. "
    "No sustituyo a un profesional sanitario."
)
if rag.MODO_DEMO:
    st.warning("Modo demo: respuestas simuladas, sin llamar a la IA.")

for clave, valor in (("mensajes", []), ("preguntas", 0), ("pedir_datos", False),
                     ("ofrecer", False), ("enviado", False), ("motivo", "")):
    st.session_state.setdefault(clave, valor)

with st.sidebar:
    if st.button("Nueva conversación"):
        for clave in ("mensajes", "pedir_datos", "ofrecer", "enviado", "motivo"):
            st.session_state.pop(clave, None)
        st.rerun()
    if not st.session_state["enviado"] and st.button("Hablar con una persona"):
        del_cliente = [m["texto"] for m in st.session_state["mensajes"] if m["role"] == "user"]
        st.session_state["motivo"] = del_cliente[-1] if del_cliente else "(sin mensaje previo)"
        st.session_state["pedir_datos"] = True
        st.session_state["ofrecer"] = False


@st.cache_resource(show_spinner="Cargando información del negocio...")
def cargar_indice():
    return rag.cargar_o_crear_indice()


def limpiar(texto):
    """Una línea, longitud acotada y protegida contra fórmulas de Excel."""
    texto = " ".join(str(texto).split())[:300]
    return "'" + texto if texto[:1] in ("=", "+", "-", "@") else texto


def guardar_derivacion(nombre, telefono, motivo):
    ARCHIVO_DERIVACIONES.parent.mkdir(exist_ok=True)
    nuevo = not ARCHIVO_DERIVACIONES.exists()
    with ARCHIVO_DERIVACIONES.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha", "nombre", "telefono", "motivo"])
        w.writerow([
            datetime.now().isoformat(timespec="seconds"),
            limpiar(nombre),
            telefono.strip(),
            limpiar(motivo),
        ])


try:
    indice = cargar_indice()
except Exception as e:
    st.error(f"No se pudo cargar la información del negocio: {e}")
    st.stop()

# Historial
if not st.session_state["mensajes"]:
    with st.chat_message("assistant"):
        st.markdown(f"Hola, soy el asistente de {rag.NEGOCIO}. ¿En qué puedo ayudarte?")
for m in st.session_state["mensajes"]:
    with st.chat_message(m["role"]):
        st.markdown(m["texto"])

# Mensaje nuevo
pregunta = st.chat_input("Escribe tu mensaje")
if pregunta:
    if not rag.MODO_DEMO and st.session_state["preguntas"] >= LIMITE_PREGUNTAS:
        st.warning("Has llegado al límite de mensajes de esta demo.")
        st.stop()

    st.session_state["ofrecer"] = False
    historial = list(st.session_state["mensajes"])
    st.session_state["mensajes"].append({"role": "user", "texto": pregunta})
    with st.chat_message("user"):
        st.markdown(pregunta)

    with st.chat_message("assistant"):
        with st.spinner("Escribiendo..."):
            try:
                respuesta, _ = rag.responder(pregunta, indice, historial)
                if not respuesta:
                    respuesta = MENSAJE_FALLO
            except Exception as e:
                print(f"[Error de la IA] {e}")  # el detalle técnico solo va a la consola
                respuesta = MENSAJE_FALLO
        st.session_state["preguntas"] += 1
        derivar = "[DERIVAR]" in respuesta
        limpio = respuesta.replace("[DERIVAR]", "").strip()
        st.markdown(limpio)

    st.session_state["mensajes"].append({"role": "assistant", "texto": limpio})
    if derivar and not st.session_state["enviado"] and not st.session_state["pedir_datos"]:
        st.session_state["ofrecer"] = True
        st.session_state["motivo"] = pregunta

# Contacto con el equipo
if st.session_state["enviado"]:
    st.success("¡Gracias! El equipo te contactará lo antes posible.")
elif st.session_state["pedir_datos"]:
    st.info("Déjanos tus datos y una persona del equipo te contactará.")
    with st.form("contacto"):
        nombre = st.text_input("Nombre")
        telefono = st.text_input("Teléfono")
        acepto = st.checkbox(
            f"Acepto que {rag.NEGOCIO} use estos datos solo para contactarme sobre esta consulta."
        )
        enviar = st.form_submit_button("Enviar")
    if enviar:
        if not nombre.strip():
            st.error("Indica tu nombre.")
        elif not re.fullmatch(r"\+?[\d\s]{9,15}", telefono.strip()):
            st.error("Revisa el teléfono: solo números, de 9 a 15 dígitos.")
        elif not acepto:
            st.error("Necesitamos que aceptes el uso de tus datos para contactarte.")
        else:
            guardar_derivacion(nombre, telefono, st.session_state["motivo"])
            st.session_state["enviado"] = True
            st.session_state["pedir_datos"] = False
            st.success("¡Gracias! El equipo te contactará lo antes posible.")
elif st.session_state["ofrecer"]:
    if st.button("📞 Sí, que me contacte el equipo"):
        st.session_state["pedir_datos"] = True
        st.session_state["ofrecer"] = False
        st.rerun()