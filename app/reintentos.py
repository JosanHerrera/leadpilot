# Reintentos: si un servicio externo (Gemini) falla por un problema TEMPORAL,
# esperamos un poco y lo volvemos a intentar (en inglés: "retry con backoff").
import time
from collections.abc import Callable
from typing import TypeVar

Resultado = TypeVar("Resultado")

# Errores que se arreglan solos esperando: Google saturado (503), tarda demasiado (504),
# nos frena por ir muy rápido (429) o se corta la conexión.
ERRORES_TEMPORALES = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "504", "DEADLINE_EXCEEDED", "timed out")


def es_error_temporal(error: Exception) -> bool:
    """¿Merece la pena esperar y reintentar? (una clave incorrecta, por ejemplo, no)."""
    return any(codigo in str(error) for codigo in ERRORES_TEMPORALES)


def con_reintentos(
    funcion: Callable[[], Resultado],
    intentos: int = 3,
    espera: int = 30,
    etiqueta: str = "",
) -> tuple[Resultado, int]:
    """Ejecuta la función; si falla por un error temporal, espera y la repite.

    La espera crece en cada intento: 30 s, 60 s... (así no saturamos más a Google).
    Devuelve (resultado, cuántos reintentos hicieron falta).
    Si el error no es temporal, o se acaban los intentos, lanza el error.
    """
    for intento in range(1, intentos + 1):
        try:
            return funcion(), intento - 1
        except Exception as error:
            if not es_error_temporal(error) or intento == intentos:
                raise
            segundos = espera * intento
            print(f"   ⏳ {etiqueta}Google saturado, espero {segundos} s y lo reintento ({intento}/{intentos - 1})...")
            time.sleep(segundos)
    raise RuntimeError("No debería llegar aquí")  # (el bucle siempre devuelve o lanza)
