# HubSpot: crear contacto y negocio, y asignarlos al comercial adecuado (lead routing)
import httpx

from app.config import config

URL_API = "https://api.hubapi.com"

# Identificadores de NUESTRO HubSpot (no son secretos, solo códigos internos)
PIPELINE_VENTAS = "default"
FASE_PROSPECCION = "6562412775"
FASE_CALIFICACION = "6562412776"
FASE_CERRADO_PERDIDO = "6562412780"
COMERCIAL_SENIOR = "41843170"      # Marta Gómez
COMERCIAL_GENERAL = "105970003"    # Jose Antonio Herrera Soto
NOTA_LEAD_CALIENTE = 70

# Para mostrar el nombre del comercial en vez de su id
NOMBRES_COMERCIALES = {
    COMERCIAL_SENIOR: "Marta Gómez",
    COMERCIAL_GENERAL: "Jose Antonio Herrera Soto",
}


def _cabeceras() -> dict:
    """La 'tarjeta de acceso' que enseñamos a HubSpot en cada llamada."""
    return {"Authorization": f"Bearer {config.hubspot_token}"}


def _comprobar(respuesta: httpx.Response) -> dict:
    """Si HubSpot devuelve un error, lo lanza con su explicación."""
    if respuesta.status_code >= 400:
        raise RuntimeError(f"HubSpot respondió {respuesta.status_code}: {respuesta.text}")
    return respuesta.json()


def elegir_comercial(puntuacion: int | None) -> str:
    """Lead routing: los leads calientes van al comercial sénior."""
    if puntuacion is not None and puntuacion >= NOTA_LEAD_CALIENTE:
        return COMERCIAL_SENIOR
    return COMERCIAL_GENERAL


def crear_o_actualizar_contacto(lead, comercial_id: str) -> str:
    """Crea el contacto en HubSpot, o lo actualiza si ese email ya existía."""
    partes = lead.nombre.split(" ", 1)
    nombre = partes[0]
    apellidos = partes[1] if len(partes) > 1 else ""

    cuerpo = {
        "inputs": [
            {
                "idProperty": "email",
                "id": lead.email,
                "properties": {
                    "email": lead.email,
                    "firstname": nombre,
                    "lastname": apellidos,
                    "company": lead.empresa,
                    "hubspot_owner_id": comercial_id,
                },
            }
        ]
    }
    respuesta = httpx.post(
        f"{URL_API}/crm/v3/objects/contacts/batch/upsert",
        headers=_cabeceras(), json=cuerpo, timeout=30,
    )
    return _comprobar(respuesta)["results"][0]["id"]


def crear_negocio(lead, contacto_id: str, comercial_id: str) -> str:
    """Crea el negocio en 'Prospección', unido al contacto y con el análisis de la IA."""
    descripcion = (
        f"Nota de la IA: {lead.puntuacion}/100\n"
        f"Motivo: {lead.motivo_puntuacion}\n\n"
        f"Sector: {lead.sector} | Tamaño: {lead.tamano_estimado}\n"
        f"Necesidad: {lead.necesidad}\n\n"
        f"--- Email propuesto (pendiente de aprobación) ---\n"
        f"Asunto: {lead.email_asunto}\n\n"
        f"{lead.email_cuerpo}"
    )

    cuerpo = {
        "properties": {
            "dealname": f"{lead.empresa} - {lead.necesidad or 'Nuevo lead'}"[:200],
            "pipeline": PIPELINE_VENTAS,
            "dealstage": FASE_PROSPECCION,
            "hubspot_owner_id": comercial_id,
            "description": descripcion,
        },
        "associations": [
            {
                "to": {"id": contacto_id},
                "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 3}],
            }
        ],
    }
    respuesta = httpx.post(
        f"{URL_API}/crm/v3/objects/deals",
        headers=_cabeceras(), json=cuerpo, timeout=30,
    )
    return _comprobar(respuesta)["id"]


def enviar_a_hubspot(lead) -> dict:
    """Todo el proceso: elegir comercial, crear contacto y crear negocio."""
    comercial_id = elegir_comercial(lead.puntuacion)
    contacto_id = crear_o_actualizar_contacto(lead, comercial_id)
    negocio_id = crear_negocio(lead, contacto_id, comercial_id)
    return {"contacto_id": contacto_id, "negocio_id": negocio_id, "comercial_id": comercial_id}


def mover_negocio(negocio_id: str, fase: str) -> None:
    """Cambia la fase (columna) de un negocio en HubSpot."""
    respuesta = httpx.patch(
        f"{URL_API}/crm/v3/objects/deals/{negocio_id}",
        headers=_cabeceras(),
        json={"properties": {"dealstage": fase}},
        timeout=30,
    )
    _comprobar(respuesta)