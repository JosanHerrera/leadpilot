# Panel comercial de LeadPilot: el comercial revisa y aprueba los emails de la IA.
# Modo escaparate: cualquiera puede VER; solo el comercial (con contraseña) puede ACTUAR.
import hmac
import os

import httpx
import streamlit as st

# ---------- Configuración (variables de entorno, sin tocar el código) ----------

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
API_KEY = os.getenv("API_KEY", "")                # llave para hablar con la API
PANEL_PASSWORD = os.getenv("PANEL_PASSWORD", "")  # contraseña del comercial
# Interruptor: "true" = cualquiera puede aprobar/descartar (por defecto, solo el comercial)
DEMO_ACCIONES_PUBLICAS = os.getenv("DEMO_ACCIONES_PUBLICAS", "false").lower() in ("1", "true", "si", "sí")

CABECERAS = {"X-API-Key": API_KEY} if API_KEY else {}

st.set_page_config(page_title="LeadPilot | Panel comercial", page_icon="📨", layout="wide")


# ---------- Quién está mirando ----------

def es_comercial() -> bool:
    """Sin contraseña configurada (tu PC) todos son comerciales; si no, solo quien la ha escrito."""
    return not PANEL_PASSWORD or st.session_state.get("autenticado", False)


def ocultar_email(email: str) -> str:
    """laura.martin@logisticasur.es -> la•••••••••@logisticasur.es"""
    usuario, _, dominio = email.partition("@")
    return f"{usuario[:2]}{'•' * max(len(usuario) - 2, 3)}@{dominio}"


def mostrar_email(email: str) -> str:
    return email if es_comercial() else ocultar_email(email)


# ---------- Barra lateral: acceso comercial ----------

with st.sidebar:
    st.markdown("### 🔐 Acceso comercial")
    if not PANEL_PASSWORD:
        st.caption("Sin contraseña configurada (modo local): acceso completo.")
    elif st.session_state.get("autenticado"):
        st.success("Sesión de comercial iniciada.")
        if st.button("Cerrar sesión", use_container_width=True):
            st.session_state["autenticado"] = False
            st.rerun()
    else:
        st.caption("Solo el equipo comercial puede aprobar o descartar emails.")
        clave = st.text_input("Contraseña", type="password")
        if st.button("Entrar", type="primary", use_container_width=True):
            if hmac.compare_digest(clave, PANEL_PASSWORD):
                st.session_state["autenticado"] = True
                st.rerun()
            else:
                st.error("Contraseña incorrecta.")

puede_actuar = es_comercial() or DEMO_ACCIONES_PUBLICAS


# ---------- Hablar con la API ----------

def pedir_leads() -> list[dict]:
    """Pide a la API la lista de todos los leads."""
    respuesta = httpx.get(f"{API_URL}/leads", headers=CABECERAS, timeout=60)
    respuesta.raise_for_status()
    return respuesta.json()


def editar_email(lead_id: int, asunto: str, cuerpo: str) -> None:
    respuesta = httpx.patch(
        f"{API_URL}/leads/{lead_id}/email",
        json={"asunto": asunto, "cuerpo": cuerpo},
        headers=CABECERAS,
        timeout=15,
    )
    respuesta.raise_for_status()


def accion(lead_id: int, que: str) -> None:
    """Llama a /aprobar, /descartar o /reintentar."""
    respuesta = httpx.post(f"{API_URL}/leads/{lead_id}/{que}", headers=CABECERAS, timeout=60)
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

if not puede_actuar:
    st.info(
        "👀 **Modo demo.** Puede ver cómo la IA analiza, puntúa y responde a cada cliente. "
        "Envíe una solicitud desde el formulario de Nexora y aparecerá aquí en unos segundos. "
        "Solo el equipo comercial puede aprobar o descartar los emails."
    )

# Mensaje pendiente de la acción anterior (aprobado, descartado…)
if "aviso" in st.session_state:
    st.success(st.session_state.pop("aviso"))

try:
    leads = pedir_leads()
except httpx.HTTPError:
    st.error("No se puede conectar con la API de LeadPilot. Inténtelo de nuevo en unos segundos.")
    st.stop()


# ---------- Contadores ----------

pendientes = [l for l in leads if l["estado"] == "pendiente_aprobacion"]
aprobados = [l for l in leads if l["estado"] == "aprobado"]
descartados = [l for l in leads if l["estado"] == "descartado"]
con_nota = [l["puntuacion"] for l in leads if l["puntuacion"] is not None]
procesando = [l for l in leads if l["estado"] == "procesando"]
con_error = [l for l in leads if l["estado"] in ("error_ia", "error_hubspot")]

if procesando:
    aviso_col, boton_col = st.columns([4, 1])
    aviso_col.info(f"🔄 La IA está analizando {len(procesando)} lead(s) nuevo(s). Aparecerán en unos segundos.")
    if boton_col.button("Actualizar", use_container_width=True):
        st.rerun()

if con_error:
    st.warning(f"⚠️ {len(con_error)} lead(s) no se pudieron procesar (la IA o HubSpot no respondieron).")
    for lead_error in con_error:
        e1, e2 = st.columns([4, 1])
        e1.write(f"**{lead_error['nombre']}** · {lead_error['empresa']} — estado `{lead_error['estado']}`")
        if e2.button("🔁 Reintentar", key=f"reintentar_{lead_error['id']}",
                     use_container_width=True, disabled=not puede_actuar):
            try:
                accion(lead_error["id"], "reintentar")
                st.session_state["aviso"] = f"Reintentando el lead de {lead_error['nombre']}. Aparecerá en unos segundos."
                st.rerun()
            except httpx.HTTPError as error:
                st.error(f"No se pudo reintentar: {error}")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Pendientes de revisar", len(pendientes))
c2.metric("Aprobados", len(aprobados))
c3.metric("Descartados", len(descartados))
c4.metric("Nota media", round(sum(con_nota) / len(con_nota)) if con_nota else "—")

st.divider()


# ---------- Métricas: conversión y coste de la IA ----------

with st.expander("📊 Métricas: conversión y coste de la IA"):
    decididos = len(aprobados) + len(descartados)
    tasa_respuesta = round(100 * len(aprobados) / decididos) if decididos else 0
    calientes = [l for l in leads if (l["puntuacion"] or 0) >= 70]

    con_coste = [l for l in leads if l.get("coste_ia_usd") is not None]
    coste_medio = sum(l["coste_ia_usd"] for l in con_coste) / len(con_coste) if con_coste else 0
    tiempos = [l["duracion_ia_seg"] for l in leads if l.get("duracion_ia_seg")]
    tiempo_medio = sum(tiempos) / len(tiempos) if tiempos else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Leads recibidos", len(leads))
    m2.metric("Leads calientes (≥ 70)", len(calientes))
    m3.metric("Tasa de respuesta", f"{tasa_respuesta} %", help="Aprobados sobre el total de leads ya revisados")
    m4.metric("Tiempo medio de la IA", f"{tiempo_medio:.1f} s")

    k1, k2 = st.columns(2)
    k1.metric("Coste de IA por lead", f"{coste_medio:.5f} $")
    k2.metric("Coste estimado por cada 1.000 leads", f"{coste_medio * 1000:.2f} $")
    st.caption(
        "Coste estimado con los precios del plan de pago de Gemini Flash-Lite. "
        "El proyecto usa el nivel gratuito, así que el coste real es 0 €."
    )

    por_comercial = {}
    for l in leads:
        nombre = l["comercial_asignado"] or "Sin asignar"
        por_comercial[nombre] = por_comercial.get(nombre, 0) + 1
    st.markdown("**Leads por comercial**")
    if por_comercial:
        st.bar_chart(por_comercial, color="#1FA89A")
    else:
        st.caption("Todavía no hay leads asignados.")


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
    st.write(f"✉️ {mostrar_email(lead['email'])}  ·  👤 Comercial: **{lead['comercial_asignado'] or 'sin asignar'}**")

    st.markdown("**Mensaje del cliente**")
    st.info(lead["mensaje"])

    st.markdown("**Análisis de la IA**")
    a1, a2, a3 = st.columns(3)
    a1.metric("Nota", f"{color_nota(lead['puntuacion'])} {lead['puntuacion']}/100")
    a2.metric("Sector", lead["sector"] or "—")
    a3.metric("Tamaño", lead["tamano_estimado"] or "—")
    st.write(f"**Necesidad:** {lead['necesidad']}")
    st.write(f"**Motivo de la nota:** {lead['motivo_puntuacion']}")

    st.divider()

    st.markdown("**Email propuesto por la IA**" + (" (puede corregirlo antes de aprobarlo)" if puede_actuar else ""))
    asunto = st.text_input("Asunto", value=lead["email_asunto"] or "",
                           key=f"asunto_{lead['id']}", disabled=not puede_actuar)
    cuerpo = st.text_area("Texto", value=lead["email_cuerpo"] or "", height=320,
                          key=f"cuerpo_{lead['id']}", disabled=not puede_actuar)

    cambiado = asunto != lead["email_asunto"] or cuerpo != lead["email_cuerpo"]

    if not puede_actuar:
        st.caption("🔒 Los botones solo están disponibles para el equipo comercial.")

    b1, b2, b3 = st.columns(3)

    if b1.button("💾 Guardar cambios", disabled=not (puede_actuar and cambiado), use_container_width=True):
        try:
            editar_email(lead["id"], asunto, cuerpo)
            st.session_state["aviso"] = f"Cambios guardados en el email de {lead['nombre']}."
            st.rerun()
        except httpx.HTTPError as error:
            st.error(f"No se pudo guardar: {error}")

    if b2.button("✅ Aprobar y enviar", type="primary", disabled=not puede_actuar, use_container_width=True):
        try:
            if cambiado:  # si había cambios sin guardar, se guardan antes de aprobar
                editar_email(lead["id"], asunto, cuerpo)
            accion(lead["id"], "aprobar")
            st.session_state["aviso"] = f"Email a {lead['nombre']} aprobado."
            st.rerun()
        except httpx.HTTPError as error:
            st.error(f"No se pudo aprobar: {error}")

    if b3.button("🗑️ Descartar", disabled=not puede_actuar, use_container_width=True):
        try:
            accion(lead["id"], "descartar")
            st.session_state["aviso"] = f"Lead de {lead['nombre']} descartado."
            st.rerun()
        except httpx.HTTPError as error:
            st.error(f"No se pudo descartar: {error}")