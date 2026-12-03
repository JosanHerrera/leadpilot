# Panel comercial de LeadPilot: el comercial revisa y aprueba los emails de la IA
import os

import httpx
import streamlit as st

# Dirección de nuestra API (se puede cambiar con una variable de entorno, útil para Docker)
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="LeadPilot | Panel comercial", page_icon="📨", layout="wide")


# ---------- Hablar con la API ----------

def pedir_leads() -> list[dict]:
    """Pide a la API la lista de todos los leads."""
    respuesta = httpx.get(f"{API_URL}/leads", timeout=15)
    respuesta.raise_for_status()
    return respuesta.json()


def editar_email(lead_id: int, asunto: str, cuerpo: str) -> None:
    respuesta = httpx.patch(
        f"{API_URL}/leads/{lead_id}/email",
        json={"asunto": asunto, "cuerpo": cuerpo},
        timeout=15,
    )
    respuesta.raise_for_status()


def accion(lead_id: int, que: str) -> None:
    """Llama a /aprobar o /descartar."""
    respuesta = httpx.post(f"{API_URL}/leads/{lead_id}/{que}", timeout=60)
    respuesta.raise_for_status()


def color_nota(nota: int | None) -> str:
    """Un emoji de color según lo 'caliente' que esté el lead."""
    if nota is None:
        return "⚪"
    if nota >= 70:
        return "🟢"
    if nota >= 40:
        return "🟡"
    return "🔴"


# ---------- Cabecera ----------

st.title("📨 LeadPilot · Panel comercial")
st.caption("Nexora Solutions S.L. (empresa ficticia) · Revise los emails que ha preparado la IA antes de enviarlos.")

# Mensaje pendiente de la acción anterior (aprobado, descartado…)
if "aviso" in st.session_state:
    st.success(st.session_state.pop("aviso"))

try:
    leads = pedir_leads()
except httpx.HTTPError:
    st.error(
        "No se puede conectar con la API de LeadPilot. "
        "Compruebe que está encendida con: fastapi dev app/main.py --host 0.0.0.0"
    )
    st.stop()


# ---------- Contadores ----------

pendientes = [l for l in leads if l["estado"] == "pendiente_aprobacion"]
aprobados = [l for l in leads if l["estado"] == "aprobado"]
descartados = [l for l in leads if l["estado"] == "descartado"]
con_nota = [l["puntuacion"] for l in leads if l["puntuacion"] is not None]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Pendientes de revisar", len(pendientes))
c2.metric("Aprobados", len(aprobados))
c3.metric("Descartados", len(descartados))
c4.metric("Nota media", round(sum(con_nota) / len(con_nota)) if con_nota else "—")

st.divider()


# ---------- Filtro por comercial ----------

comerciales = sorted({l["comercial_asignado"] for l in leads if l["comercial_asignado"]})
filtro = st.selectbox("Comercial", ["Todos"] + comerciales)
if filtro != "Todos":
    pendientes = [l for l in pendientes if l["comercial_asignado"] == filtro]

# Los leads más prometedores primero
pendientes.sort(key=lambda l: l["puntuacion"] or 0, reverse=True)

if not pendientes:
    st.info("No hay emails pendientes de revisar. 🎉")
    st.stop()


# ---------- Lista (izquierda) y detalle (derecha) ----------

col_lista, col_detalle = st.columns([1, 2], gap="large")

with col_lista:
    st.subheader("Pendientes")
    elegido = st.radio(
        "Elija un lead",
        pendientes,
        format_func=lambda l: f"{color_nota(l['puntuacion'])} {l['puntuacion']} · {l['nombre']} — {l['empresa']}",
        label_visibility="collapsed",
    )

with col_detalle:
    lead = elegido
    st.subheader(f"{lead['nombre']} · {lead['empresa']}")
    st.write(f"✉️ {lead['email']}  ·  👤 Comercial: **{lead['comercial_asignado'] or 'sin asignar'}**")

    st.markdown("**Mensaje del cliente**")
    st.info(lead["mensaje"])

    # Análisis de la IA
    st.markdown("**Análisis de la IA**")
    a1, a2, a3 = st.columns(3)
    a1.metric("Nota", f"{color_nota(lead['puntuacion'])} {lead['puntuacion']}/100")
    a2.metric("Sector", lead["sector"] or "—")
    a3.metric("Tamaño", lead["tamano_estimado"] or "—")
    st.write(f"**Necesidad:** {lead['necesidad']}")
    st.write(f"**Motivo de la nota:** {lead['motivo_puntuacion']}")

    st.divider()

    # Email propuesto (editable)
    st.markdown("**Email propuesto por la IA** (puede corregirlo antes de aprobarlo)")
    asunto = st.text_input("Asunto", value=lead["email_asunto"] or "", key=f"asunto_{lead['id']}")
    cuerpo = st.text_area("Texto", value=lead["email_cuerpo"] or "", height=320, key=f"cuerpo_{lead['id']}")

    cambiado = asunto != lead["email_asunto"] or cuerpo != lead["email_cuerpo"]

    b1, b2, b3 = st.columns(3)

    if b1.button("💾 Guardar cambios", disabled=not cambiado, use_container_width=True):
        try:
            editar_email(lead["id"], asunto, cuerpo)
            st.session_state["aviso"] = f"Cambios guardados en el email de {lead['nombre']}."
            st.rerun()
        except httpx.HTTPError as error:
            st.error(f"No se pudo guardar: {error}")

    if b2.button("✅ Aprobar y enviar", type="primary", use_container_width=True):
        try:
            if cambiado:  # si había cambios sin guardar, se guardan antes de aprobar
                editar_email(lead["id"], asunto, cuerpo)
            accion(lead["id"], "aprobar")
            st.session_state["aviso"] = f"Email a {lead['nombre']} aprobado."
            st.rerun()
        except httpx.HTTPError as error:
            st.error(f"No se pudo aprobar: {error}")

    if b3.button("🗑️ Descartar", use_container_width=True):
        try:
            accion(lead["id"], "descartar")
            st.session_state["aviso"] = f"Lead de {lead['nombre']} descartado."
            st.rerun()
        except httpx.HTTPError as error:
            st.error(f"No se pudo descartar: {error}")