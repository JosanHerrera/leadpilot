# Esquemas: qué datos acepta y devuelve la API
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LeadCrear(BaseModel):
    """Datos que llegan cuando un cliente contacta (desde n8n o /docs)."""

    nombre: str = Field(min_length=2, max_length=100)
    email: EmailStr
    empresa: str = Field(min_length=2, max_length=150)
    mensaje: str = Field(min_length=5)
    origen: Literal["formulario", "email"] = "formulario"


class LeadRespuesta(LeadCrear):
    """Datos que devuelve la API: lo de arriba + lo que añade el sistema."""

    id: int
    estado: str
    fecha_creacion: datetime

    # Resultados del agente (pueden estar vacíos si la IA falló)
    sector: str | None = None
    tamano_estimado: str | None = None
    necesidad: str | None = None
    resumen: str | None = None
    puntuacion: int | None = None
    motivo_puntuacion: str | None = None
    email_asunto: str | None = None
    email_cuerpo: str | None = None
    hubspot_negocio_id: str | None = None
    comercial_asignado: str | None = None
    tokens_entrada: int | None = None
    tokens_salida: int | None = None
    coste_ia_usd: float | None = None
    duracion_ia_seg: float | None = None

    model_config = ConfigDict(from_attributes=True)

    

class EmailEditar(BaseModel):
    """Datos que manda el comercial al corregir el email antes de aprobarlo."""

    asunto: str = Field(min_length=3, max_length=255)
    cuerpo: str = Field(min_length=20)