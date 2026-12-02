# Estado del agente: la "carpeta" que viaja entre los pasos del diagrama
from typing import TypedDict

from pydantic import BaseModel, Field


class Enriquecimiento(BaseModel):
    """Lo que la IA deduce sobre la empresa del cliente."""

    sector: str = Field(description="Sector de la empresa, por ejemplo: logística, salud, retail")
    tamano_estimado: str = Field(description="Tamaño estimado: pequeña, mediana o grande")
    necesidad: str = Field(description="Qué necesita el cliente, en una frase")
    resumen: str = Field(description="Resumen breve del cliente para el comercial")


class Puntuacion(BaseModel):
    """Nota del lead y por qué."""

    puntuacion: int = Field(ge=0, le=100, description="Nota de 0 a 100 según el interés comercial")
    motivo: str = Field(description="Explicación breve de la nota")


class EmailRedactado(BaseModel):
    """Email de respuesta al cliente, pendiente de que lo apruebe un comercial."""

    asunto: str = Field(description="Asunto del email, corto y claro")
    cuerpo: str = Field(description="Texto completo del email, con saludo y despedida")


class EstadoLead(TypedDict, total=False):
    """Datos que viajan por el agente. Cada paso lee y añade información."""

    # Datos de entrada (los del formulario)
    nombre: str
    email: str
    empresa: str
    mensaje: str

    # Resultados que añaden los pasos
    enriquecimiento: Enriquecimiento
    puntuacion: Puntuacion
    servicios_relevantes: str
    email_redactado: EmailRedactado