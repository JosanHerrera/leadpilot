# Punto de entrada de la API de LeadPilot
import hmac
import time
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.callbacks import get_usage_metadata_callback
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agente.grafo import agente
from app.config import config
from app.correo import enviar_email
from app.database import Base, SesionLocal, motor, obtener_sesion
from app.hubspot import FASE_CALIFICACION, FASE_CERRADO_PERDIDO, NOMBRES_COMERCIALES, enviar_a_hubspot, mover_negocio
from app.models import Lead
from app.observabilidad import cerrar_langfuse, config_agente
from app.reintentos import con_reintentos
from app.schemas import EmailEditar, LeadCrear, LeadRespuesta


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    # Al arrancar la API: crea las tablas que no existan todavía
    Base.metadata.create_all(bind=motor)
    yield
    # Al apagar la API: envía a Langfuse lo que quede pendiente
    cerrar_langfuse()


# Creamos la aplicación (el "camarero")
app = FastAPI(
    title="LeadPilot API",
    description="Agente comercial con IA para Nexora Solutions S.L. (empresa ficticia)",
    version="0.7.0",
    lifespan=ciclo_de_vida,
)


# CORS: qué páginas web pueden llamar a la API desde el navegador (el formulario)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origen.strip() for origen in config.cors_origenes.split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)



# ---------- Seguridad ----------

def exigir_clave(x_api_key: str | None = Header(default=None)) -> None:
    """Cerradura: si hay API_KEY configurada, exige la cabecera X-API-Key correcta."""
    if not config.api_key:
        return  # sin clave configurada (en tu PC): no se exige
    if x_api_key is None or not hmac.compare_digest(x_api_key, config.api_key):
        raise HTTPException(status_code=401, detail="Falta la clave de la API o no es correcta")


PRIVADO = [Depends(exigir_clave)]


# ---------- Funciones de ayuda ----------

def buscar_lead(lead_id: int, sesion: Session) -> Lead:
    """Busca un lead por su id. Si no existe, responde 404."""
    lead = sesion.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail=f"No existe el lead {lead_id}")
    return lead


def exigir_pendiente(lead: Lead) -> None:
    """Solo se puede editar, aprobar o descartar un lead pendiente de aprobación."""
    if lead.estado != "pendiente_aprobacion":
        raise HTTPException(
            status_code=409,
            detail=f"El lead {lead.id} está en estado '{lead.estado}' y ya no se puede cambiar",
        )


def registrar_coste(lead: Lead, uso: dict) -> None:
    """Suma los tokens de todas las llamadas a la IA y calcula cuánto costarían."""
    entrada = sum(modelo.get("input_tokens", 0) for modelo in uso.values())
    salida = sum(modelo.get("output_tokens", 0) for modelo in uso.values())
    lead.tokens_entrada = entrada
    lead.tokens_salida = salida
    lead.coste_ia_usd = round(
        entrada * config.precio_entrada_usd_millon / 1_000_000
        + salida * config.precio_salida_usd_millon / 1_000_000,
        6,
    )


def procesar_lead(lead_id: int) -> None:
    """Trabajo en segundo plano: IA + HubSpot. Abre su propia sesión con la base de datos."""
    with SesionLocal() as sesion:
        lead = sesion.get(Lead, lead_id)
        if lead is None:
            return

        datos = {"nombre": lead.nombre, "email": lead.email, "empresa": lead.empresa, "mensaje": lead.mensaje}

        # 1. El agente lo analiza: enrichment + scoring + RAG + email
        def ejecutar_agente():
            """Un intento del agente. Devuelve el resultado y cuánto tardó (sin contar las esperas)."""
            cronometro = time.perf_counter()
            resultado = agente.invoke(datos, config=config_agente(f"lead_{lead.id}", ["produccion"]))
            return resultado, time.perf_counter() - cronometro

        try:
            with get_usage_metadata_callback() as contador:  # cuenta los tokens de todas las llamadas
                # Si Google está saturado, espera 20 s y luego 40 s antes de rendirse
                (resultado, duracion), _ = con_reintentos(ejecutar_agente, espera=20, etiqueta=f"Lead {lead.id}: ")
            lead.duracion_ia_seg = round(duracion, 1)
            registrar_coste(lead, contador.usage_metadata)

            info = resultado["enriquecimiento"]
            nota = resultado["puntuacion"]
            correo = resultado["email_redactado"]

            lead.sector = info.sector
            lead.tamano_estimado = info.tamano_estimado
            lead.necesidad = info.necesidad
            lead.resumen = info.resumen
            lead.puntuacion = nota.puntuacion
            lead.motivo_puntuacion = nota.motivo
            lead.email_asunto = correo.asunto
            lead.email_cuerpo = correo.cuerpo
            lead.estado = "pendiente_aprobacion"
            sesion.commit()
        except Exception as error:
            # Si la IA falla, el lead queda guardado y marcado para revisarlo
            print(f"Error del agente con el lead {lead.id}: {error}")
            lead.estado = "error_ia"
            sesion.commit()
            return

        # 2. Lo enviamos a HubSpot y lo asignamos al comercial adecuado
        try:
            envio = enviar_a_hubspot(lead)
            lead.hubspot_contacto_id = envio["contacto_id"]
            lead.hubspot_negocio_id = envio["negocio_id"]
            lead.comercial_asignado = NOMBRES_COMERCIALES[envio["comercial_id"]]
        except Exception as error:
            # Si HubSpot falla, conservamos el análisis de la IA
            print(f"Error de HubSpot con el lead {lead.id}: {error}")
            lead.estado = "error_hubspot"

        sesion.commit()


# ---------- Endpoints PÚBLICOS ----------

# Comprobar que la API está viva (health check)
@app.get("/")
def inicio():
    return {"mensaje": "LeadPilot API funcionando"}


# Recibir un lead (formulario de contacto): se guarda y se responde AL INSTANTE
@app.post("/leads", response_model=LeadRespuesta, status_code=202)
def crear_lead(datos: LeadCrear, tareas: BackgroundTasks, sesion: Session = Depends(obtener_sesion)):
    lead = Lead(**datos.model_dump(), estado="procesando")
    sesion.add(lead)
    sesion.commit()
    sesion.refresh(lead)

    # "Cuando hayas respondido, procesa este lead"
    tareas.add_task(procesar_lead, lead.id)
    return lead


# ---------- Endpoints PRIVADOS (exigen la clave) ----------

# Listar todos los leads (los más recientes primero)
@app.get("/leads", response_model=list[LeadRespuesta], dependencies=PRIVADO)
def listar_leads(sesion: Session = Depends(obtener_sesion)):
    consulta = select(Lead).order_by(Lead.fecha_creacion.desc())
    return sesion.scalars(consulta).all()


# Ver un lead concreto
@app.get("/leads/{lead_id}", response_model=LeadRespuesta, dependencies=PRIVADO)
def ver_lead(lead_id: int, sesion: Session = Depends(obtener_sesion)):
    return buscar_lead(lead_id, sesion)


# El comercial corrige el email antes de aprobarlo
@app.patch("/leads/{lead_id}/email", response_model=LeadRespuesta, dependencies=PRIVADO)
def editar_email(lead_id: int, datos: EmailEditar, sesion: Session = Depends(obtener_sesion)):
    lead = buscar_lead(lead_id, sesion)
    exigir_pendiente(lead)
    lead.email_asunto = datos.asunto
    lead.email_cuerpo = datos.cuerpo
    sesion.commit()
    sesion.refresh(lead)
    return lead


# El comercial aprueba el email (Human In The Loop): se envía y se avisa a HubSpot
@app.post("/leads/{lead_id}/aprobar", response_model=LeadRespuesta, dependencies=PRIVADO)
def aprobar_lead(lead_id: int, sesion: Session = Depends(obtener_sesion)):
    lead = buscar_lead(lead_id, sesion)
    exigir_pendiente(lead)

    # 1. Enviamos el email. Si falla, el lead sigue pendiente para reintentarlo.
    try:
        enviar_email(lead.email, lead.nombre, lead.email_asunto, lead.email_cuerpo)
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"No se pudo enviar el email: {error}")

    lead.estado = "aprobado"
    sesion.commit()

    # 2. Movemos el negocio a "Calificación" en HubSpot (si falla, el email ya salió: solo avisamos)
    if lead.hubspot_negocio_id:
        try:
            mover_negocio(lead.hubspot_negocio_id, FASE_CALIFICACION)
        except Exception as error:
            print(f"No se pudo mover el negocio en HubSpot del lead {lead.id}: {error}")

    sesion.refresh(lead)
    return lead


# El comercial descarta el lead: no se envía nada y el negocio pasa a "Cerrado perdido"
@app.post("/leads/{lead_id}/descartar", response_model=LeadRespuesta, dependencies=PRIVADO)
def descartar_lead(lead_id: int, sesion: Session = Depends(obtener_sesion)):
    lead = buscar_lead(lead_id, sesion)
    exigir_pendiente(lead)
    lead.estado = "descartado"
    sesion.commit()

    if lead.hubspot_negocio_id:
        try:
            mover_negocio(lead.hubspot_negocio_id, FASE_CERRADO_PERDIDO)
        except Exception as error:
            print(f"No se pudo mover el negocio en HubSpot del lead {lead.id}: {error}")

    sesion.refresh(lead)
    return lead


# Reintentar un lead que falló (la IA saturada, HubSpot caído…): se vuelve a procesar en segundo plano
@app.post("/leads/{lead_id}/reintentar", response_model=LeadRespuesta, status_code=202, dependencies=PRIVADO)
def reintentar_lead(lead_id: int, tareas: BackgroundTasks, sesion: Session = Depends(obtener_sesion)):
    lead = buscar_lead(lead_id, sesion)
    if lead.estado not in ("error_ia", "error_hubspot"):
        raise HTTPException(
            status_code=409,
            detail=f"El lead {lead.id} está en estado '{lead.estado}': solo se reintentan leads con error",
        )
    lead.estado = "procesando"
    sesion.commit()
    sesion.refresh(lead)
    tareas.add_task(procesar_lead, lead.id)
    return lead