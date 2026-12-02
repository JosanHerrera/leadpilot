# Punto de entrada de la API de LeadPilot
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agente.grafo import agente
from app.database import Base, motor, obtener_sesion
from app.hubspot import NOMBRES_COMERCIALES, enviar_a_hubspot
from app.models import Lead
from app.schemas import LeadCrear, LeadRespuesta


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    # Al arrancar la API: crea las tablas que no existan todavía
    Base.metadata.create_all(bind=motor)
    yield


# Creamos la aplicación (el "camarero")
app = FastAPI(
    title="LeadPilot API",
    description="Agente comercial con IA para Nexora Solutions S.L. (empresa ficticia)",
    version="0.4.0",
    lifespan=ciclo_de_vida,
)


# Comprobar que la API está viva (health check)
@app.get("/")
def inicio():
    return {"mensaje": "LeadPilot API funcionando"}


# Guardar un lead nuevo, analizarlo con el agente y enviarlo a HubSpot
@app.post("/leads", response_model=LeadRespuesta, status_code=201)
def crear_lead(datos: LeadCrear, sesion: Session = Depends(obtener_sesion)):
    # 1. Guardamos el lead primero (así nunca se pierde, aunque falle algo)
    lead = Lead(**datos.model_dump())
    sesion.add(lead)
    sesion.commit()

    # 2. El agente lo analiza: enrichment + scoring + RAG + email
    try:
        resultado = agente.invoke(datos.model_dump())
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
        sesion.refresh(lead)
        return lead

    # 3. Lo enviamos a HubSpot y lo asignamos al comercial adecuado
    try:
        envio = enviar_a_hubspot(lead)
        lead.hubspot_contacto_id = envio["contacto_id"]
        lead.hubspot_negocio_id = envio["negocio_id"]
        lead.comercial_asignado = NOMBRES_COMERCIALES[envio["comercial_id"]]
    except Exception as error:
        # Si HubSpot falla, conservamos el análisis de la IA
        print(f"Error de HubSpot con el lead {lead.id}: {error}")
        lead.estado = "error_hubspot"

    # 4. Guardamos los resultados
    sesion.commit()
    sesion.refresh(lead)
    return lead


# Listar todos los leads (los más recientes primero)
@app.get("/leads", response_model=list[LeadRespuesta])
def listar_leads(sesion: Session = Depends(obtener_sesion)):
    consulta = select(Lead).order_by(Lead.fecha_creacion.desc())
    return sesion.scalars(consulta).all()