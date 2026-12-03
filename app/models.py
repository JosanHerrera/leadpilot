# Modelos: las tablas de la base de datos, escritas en Python
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Lead(Base):
    """Un posible cliente que ha contactado con Nexora Solutions."""

    __tablename__ = "leads"

    # Datos del formulario
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255))
    empresa: Mapped[str] = mapped_column(String(150))
    mensaje: Mapped[str] = mapped_column(Text)
    origen: Mapped[str] = mapped_column(String(20), default="formulario")
    estado: Mapped[str] = mapped_column(String(20), default="nuevo")
    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Resultados del agente: enrichment
    sector: Mapped[str | None] = mapped_column(String(100))
    tamano_estimado: Mapped[str | None] = mapped_column(String(50))
    necesidad: Mapped[str | None] = mapped_column(Text)
    resumen: Mapped[str | None] = mapped_column(Text)

    # Resultados del agente: scoring
    puntuacion: Mapped[int | None] = mapped_column(Integer)
    motivo_puntuacion: Mapped[str | None] = mapped_column(Text)
    
    # Resultados del agente: email redactado (pendiente de aprobación)
    email_asunto: Mapped[str | None] = mapped_column(String(255))
    email_cuerpo: Mapped[str | None] = mapped_column(Text)

    
    # HubSpot: dónde se ha guardado este lead en el CRM
    hubspot_contacto_id: Mapped[str | None] = mapped_column(String(50))
    hubspot_negocio_id: Mapped[str | None] = mapped_column(String(50))
    comercial_asignado: Mapped[str | None] = mapped_column(String(100))

    
    # Coste y tiempo de la IA para este lead
    tokens_entrada: Mapped[int | None] = mapped_column(Integer)
    tokens_salida: Mapped[int | None] = mapped_column(Integer)
    coste_ia_usd: Mapped[float | None] = mapped_column(Float)
    duracion_ia_seg: Mapped[float | None] = mapped_column(Float)