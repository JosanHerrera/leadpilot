# Modelo de IA de LeadPilot: el único sitio que sabe qué proveedor usamos
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import config


def obtener_llm():
    """Devuelve el modelo de IA configurado en el .env."""
    return ChatGoogleGenerativeAI(
        model=config.llm_modelo,
        google_api_key=config.google_api_key,
        timeout=60,
        max_retries=1,
    )