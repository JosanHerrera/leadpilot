# Nodos del agente: cada función es un paso del diagrama
from app.agente.estado import EmailRedactado, Enriquecimiento, EstadoLead, Puntuacion
from app.llm import obtener_llm
from app.rag import buscar_servicios, trocear_catalogo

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

Primero decide en qué franja está y después elige la nota dentro de esa franja:

- 80-100: necesidad concreta que encaja con Nexora Y señales claras de compra
  (presupuesto, plazo, urgencia o reunión) Y empresa mediana o grande.
- 60-79: necesidad concreta que encaja con Nexora y alguna señal de compra,
  pero falta algo (empresa pequeña, sin plazo o sin presupuesto).
- 40-59: necesidad que encaja con Nexora pero solo pide información,
  sin urgencia ni señales claras de compra.
- 20-39: mensaje vago, sin una necesidad concreta (por ejemplo "queremos saber qué ofrecéis").
- 0-19: no es un cliente real: spam, estudiantes, particulares
  o algo que Nexora no vende.

Reglas importantes:
- El tamaño de la empresa y el email de empresa solo sirven para afinar
  dentro de la franja. Nunca suben un lead a una franja superior.
- Un mensaje vago nunca pasa de 39, aunque la empresa sea grande.
- Preguntar "qué precios o planes tenéis" sin plazo ni urgencia es interés, no intención de compra.

Datos del cliente:
Empresa: {estado["empresa"]}
Email: {estado["email"]}
Mensaje: {estado["mensaje"]}
Sector: {info.sector}
Tamaño estimado: {info.tamano_estimado}
Necesidad: {info.necesidad}

Explica el motivo de la nota en una o dos frases, en español, indicando la franja."""

    resultado = llm.invoke(instrucciones)
    return {"puntuacion": resultado}


def buscar_catalogo(estado: EstadoLead) -> dict:
    """Paso 3 (RAG): busca en el catálogo los servicios que encajan con el cliente."""
    consulta = f"{estado['enriquecimiento'].necesidad}. {estado['mensaje']}"
    # Pedimos 3 trozos y quitamos las condiciones generales: así quedan 2 SERVICIOS de verdad
    # (antes, si el RAG devolvía las condiciones, salían repetidas y solo quedaba 1 servicio)
    trozos = [
        t for t in buscar_servicios(consulta, cantidad=3)
        if t.metadata["servicio"] != "Condiciones generales"
    ][:2]

    # Añadimos siempre las condiciones generales (IVA, consultoría gratis, descuentos), una sola vez
    condiciones = [t for t in trocear_catalogo() if t.metadata["servicio"] == "Condiciones generales"]

    texto = "\n\n".join(t.page_content for t in trozos + condiciones)
    return {"servicios_relevantes": texto}


def redactar_email(estado: EstadoLead) -> dict:
    """Paso 4: redacta un email personalizado usando SOLO datos del catálogo."""
    llm = obtener_llm().with_structured_output(EmailRedactado)
    nota = estado["puntuacion"].puntuacion


    # El tipo de email depende de la nota del lead
    if nota >= 40:
        objetivo = (
            "Responde a su necesidad, recomienda el servicio que mejor encaja con sus precios "
            "del catálogo y propón la consultoría gratuita de 30 minutos."
        )
    else:
        objetivo = (
            "Su mensaje es poco concreto. Escribe un email breve y amable pidiéndole más "
            "detalles sobre su empresa y lo que necesita. No des precios."
        )

    instrucciones = f"""{CONTEXTO_NEXORA}

Redacta un email de respuesta a este posible cliente.

Objetivo: {objetivo}

Normas:
- Usa SOLO la información del catálogo de abajo. No inventes servicios, precios ni plazos.
- Si das precios, indica que son sin IVA.
- Trato de usted, tono cercano y profesional, en español.
- Máximo 180 palabras.
- Firma como: Equipo comercial de Nexora Solutions.
- Separa saludo, párrafos y despedida con una línea en blanco.

Cliente:
Nombre: {estado["nombre"]}
Empresa: {estado["empresa"]}
Mensaje: {estado["mensaje"]}
Necesidad detectada: {estado["enriquecimiento"].necesidad}

Catálogo (información relevante):
{estado["servicios_relevantes"]}"""

    resultado = llm.invoke(instrucciones)
    return {"email_redactado": resultado}