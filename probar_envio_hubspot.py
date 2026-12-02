# Script de prueba: envía a HubSpot el último lead guardado en la base de datos
from sqlalchemy import select

from app.database import SesionLocal
from app.hubspot import enviar_a_hubspot
from app.models import Lead

with SesionLocal() as sesion:
    lead = sesion.scalars(select(Lead).order_by(Lead.id.desc())).first()
    print(f"Enviando a HubSpot: {lead.nombre} ({lead.empresa}) — nota {lead.puntuacion}/100")

    resultado = enviar_a_hubspot(lead)

    nombres = {"41843170": "Marta Gómez", "105970003": "Jose Antonio"}
    print("✅ Contacto creado, id:", resultado["contacto_id"])
    print("✅ Negocio creado, id:", resultado["negocio_id"])
    print("👤 Asignado a:", nombres[resultado["comercial_id"]])