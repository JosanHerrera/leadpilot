# Observabilidad con Langfuse: la "caja negra" del agente
#
# Cada vez que el agente procesa un lead, Langfuse guarda cada paso (enriquecer,
# puntuar, buscar catálogo, redactar) con lo que entró, lo que salió, el tiempo y los tokens.
#
# Es OPCIONAL: si no hay claves de Langfuse (por ejemplo, en las pruebas de GitHub Actions),
# el agente funciona igual, simplemente no se registra nada.
import re
from typing import Any

from app.config import config

# Busca emails y se queda con los 2 primeros caracteres: laura.martin@x.es → la•••@x.es
PATRON_EMAIL = re.compile(r"([A-Za-z0-9._%+-]{1,2})[A-Za-z0-9._%+-]*@")

_cliente = None  # el cliente de Langfuse se crea una sola vez (la primera vez que se usa)


def ocultar_emails(*, data: Any, **kwargs) -> Any:
    """RGPD: antes de enviar nada a Langfuse, oculta los emails (también dentro de listas y diccionarios)."""
    if isinstance(data, str):
        return PATRON_EMAIL.sub(r"\1•••@", data)
    if isinstance(data, dict):
        return {clave: ocultar_emails(data=valor) for clave, valor in data.items()}
    if isinstance(data, (list, tuple)):
        return [ocultar_emails(data=valor) for valor in data]
    return data


def langfuse_activo() -> bool:
    return bool(config.langfuse_public_key and config.langfuse_secret_key)


def config_agente(nombre: str, etiquetas: list[str]) -> dict:
    """Configuración para agente.invoke(): añade Langfuse si está activo.

    - nombre: cómo se llamará el rastreo en Langfuse (por ejemplo "lead_25").
    - etiquetas: para filtrar en Langfuse (por ejemplo ["produccion"] o ["evaluacion"]).
    """
    global _cliente
    if not langfuse_activo():
        return {}

    from langfuse import Langfuse
    from langfuse.langchain import CallbackHandler

    if _cliente is None:
        _cliente = Langfuse(
            public_key=config.langfuse_public_key,
            secret_key=config.langfuse_secret_key,
            host=config.langfuse_host,
            mask=ocultar_emails,
        )

    return {
        "callbacks": [CallbackHandler(public_key=config.langfuse_public_key)],
        "run_name": nombre,
        "metadata": {"langfuse_tags": etiquetas},
    }


def cerrar_langfuse() -> None:
    """Envía a Langfuse lo que quede pendiente antes de que el programa termine."""
    if _cliente is not None:
        _cliente.shutdown()
