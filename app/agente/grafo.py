# Grafo del agente: une los pasos en un diagrama
from langgraph.graph import END, START, StateGraph

from app.agente.estado import EstadoLead
from app.agente.nodos import buscar_catalogo, enriquecer, puntuar, redactar_email


def crear_agente():
    """Construye el agente de LeadPilot."""
    grafo = StateGraph(EstadoLead)

    # Las cajas del diagrama
    grafo.add_node("enriquecer", enriquecer)
    grafo.add_node("puntuar", puntuar)
    grafo.add_node("buscar_catalogo", buscar_catalogo)
    grafo.add_node("redactar_email", redactar_email)

    # Las flechas: el orden de los pasos
    grafo.add_edge(START, "enriquecer")
    grafo.add_edge("enriquecer", "puntuar")
    grafo.add_edge("puntuar", "buscar_catalogo")
    grafo.add_edge("buscar_catalogo", "redactar_email")
    grafo.add_edge("redactar_email", END)

    # "Compilar" = dejar el diagrama listo para usarse
    return grafo.compile()


# Creamos el agente una sola vez para usarlo en todo el proyecto
agente = crear_agente()