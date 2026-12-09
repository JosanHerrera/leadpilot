# Pruebas del paso RAG del agente (sin llamar a la IA: simulamos la búsqueda)
from types import SimpleNamespace

from langchain_core.documents import Document

import app.agente.nodos as nodos


def trozo(servicio: str) -> Document:
    return Document(page_content=f"## {servicio}", metadata={"servicio": servicio})


def test_condiciones_generales_no_salen_repetidas(monkeypatch):
    # Simulamos que el RAG devuelve las condiciones generales entre los resultados
    resultados = [trozo("Soporte y mantenimiento"), trozo("Condiciones generales"), trozo("Ciberseguridad")]
    monkeypatch.setattr(nodos, "buscar_servicios", lambda consulta, cantidad: resultados[:cantidad])

    estado = {"mensaje": "Queremos mantenimiento", "enriquecimiento": SimpleNamespace(necesidad="Soporte")}
    texto = nodos.buscar_catalogo(estado)["servicios_relevantes"]

    assert texto.count("## Condiciones generales") == 1  # una sola vez
    assert "## Soporte y mantenimiento" in texto and "## Ciberseguridad" in texto  # 2 servicios reales
