# RAG: buscar en el catálogo de Nexora "por significado"
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from app.config import config

RUTA_CATALOGO = Path("data/catalogo.md")
CARPETA_CHROMA = "chroma_db"
COLECCION = "catalogo_nexora"


def obtener_almacen() -> Chroma:
    """Abre la base de datos vectorial (ChromaDB)."""
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001",
        google_api_key=config.google_api_key,
    )
    return Chroma(
        collection_name=COLECCION,
        embedding_function=embeddings,
        persist_directory=CARPETA_CHROMA,
    )


def trocear_catalogo() -> list[Document]:
    """Divide el catálogo en trozos: uno por cada sección '## '."""
    texto = RUTA_CATALOGO.read_text(encoding="utf-8")
    secciones = texto.split("\n## ")[1:]  # el [1:] salta el título del principio

    trozos = []
    for seccion in secciones:
        titulo = seccion.split("\n")[0].strip()
        trozos.append(Document(page_content=f"## {seccion.strip()}", metadata={"servicio": titulo}))
    return trozos


def indexar_catalogo() -> int:
    """Borra lo anterior y guarda el catálogo en ChromaDB. Devuelve cuántos trozos guardó."""
    almacen = obtener_almacen()
    almacen.reset_collection()
    trozos = trocear_catalogo()
    almacen.add_documents(trozos)
    return len(trozos)


def buscar_servicios(consulta: str, cantidad: int = 2) -> list[Document]:
    """Devuelve los trozos del catálogo más parecidos a la consulta."""
    return obtener_almacen().similarity_search(consulta, k=cantidad)