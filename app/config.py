# Configuración de LeadPilot: lee los secretos del archivo .env
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    # Dirección de la base de datos (viene de DATABASE_URL en el .env)
    database_url: str

    # Clave de Gemini (viene de GOOGLE_API_KEY en el .env)
    google_api_key: str

    # Modelo de IA a usar (si no está en el .env, usa este por defecto)
    llm_modelo: str = "gemini-flash-lite-latest"

    # Clave de servicio de HubSpot (viene de HUBSPOT_TOKEN en el .env)
    hubspot_token: str

    # Le decimos dónde está el archivo de secretos
    model_config = SettingsConfigDict(env_file=".env")


# Creamos la configuración una sola vez para usarla en todo el proyecto
config = Configuracion()