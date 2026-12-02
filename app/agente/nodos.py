# Nodos del agente: cada función es un paso del diagrama
from app.agente.estado import Enriquecimiento, EstadoLead, Puntuacion
from app.llm import obtener_llm

# Contexto de la empresa (ficticia) para que la IA sepa a quién representa
CONTEXTO_NEXORA = (
    "Trabajas para Nexora Solutions S.L., una empresa tecnológica española (ficticia) "
    "que vende servicios de desarrollo de software, migración a la nube y soporte "
    "a otras empresas."
)


def enriquecer(estado: EstadoLead) -> dict:
    """Paso 1: deduce información sobre la empresa del cliente."""
    llm = obtener_llm().with_structured_output(Enriquecimiento)

    instrucciones = f"""{CONTEXTO_NEXORA}

Analiza este posible cliente y deduce información sobre su empresa.
Si algo no se puede deducir, indícalo con "desconocido". No inventes datos concretos.

Nombre: {estado["nombre"]}
Email: {estado["email"]}
Empresa: {estado["empresa"]}
Mensaje: {estado["mensaje"]}

Responde en español."""

    resultado = llm.invoke(instrucciones)
    return {"enriquecimiento": resultado}


def puntuar(estado: EstadoLead) -> dict:
    """Paso 2: pone una nota de 0 a 100 al lead y explica por qué."""
    llm = obtener_llm().with_structured_output(Puntuacion)
    info = estado["enriquecimiento"]

    instrucciones = f"""{CONTEXTO_NEXORA}

Puntúa de 0 a 100 el interés comercial de este posible cliente.

Criterios:
- Sube la nota si su necesidad encaja con los servicios de Nexora.
- Sube la nota si pide precios, presupuesto o reunión (tiene prisa por comprar).
- Sube la nota si es una empresa mediana o grande.
- Sube la nota si usa un email de empresa (no gmail, hotmail, etc.).
- Baja mucho la nota si el mensaje es vago, no tiene relación o parece spam.

Datos del cliente:
Empresa: {estado["empresa"]}
Email: {estado["email"]}
Mensaje: {estado["mensaje"]}
Sector: {info.sector}
Tamaño estimado: {info.tamano_estimado}
Necesidad: {info.necesidad}

Explica el motivo de la nota en una o dos frases, en español."""

    resultado = llm.invoke(instrucciones)
    return {"puntuacion": resultado}