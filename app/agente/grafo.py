# Grafo del agente: une los pasos en un diagrama
from langgraph.graph import END, START, StateGraph

from app.agente.estado import EstadoLead
from app.agente.nodos import enriquecer, puntuar


def crear_agente():
    """Construye el agente de LeadPilot."""
    grafo = StateGraph(EstadoLead)

    # Las cajas del diagrama
    grafo.add_node("enriquecer", enriquecer)
    grafo.add_node("puntuar", puntuar)

    # Las flechas: el orden de los pasos
    grafo.add_edge(START, "enriquecer")
    grafo.add_edge("enriquecer", "puntuar")
    grafo.add_edge("puntuar", END)

    # "Compilar" = dejar el diagrama listo para usarse
    return grafo.compile()


# Creamos el agente una sola vez para usarlo en todo el proyecto
agente = crear_agente()