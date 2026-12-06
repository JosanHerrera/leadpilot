# Configuración de LeadPilot: lee los secretos del archivo .env
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    # Base de datos
    database_url: str

    # IA (Gemini)
    google_api_key: str
    llm_modelo: str = "gemini-flash-lite-latest"
    
        # Precio de la IA en el plan de pago (dólares por cada millón de tokens).
    # Usamos el nivel gratuito, pero así calculamos cuánto costaría.
    precio_entrada_usd_millon: float = 0.25
    precio_salida_usd_millon: float = 1.50

    # CRM (HubSpot)
    hubspot_token: str

    # Envío de emails (Mailtrap en pruebas; en una empresa real, su servidor de correo)
    smtp_host: str
    smtp_puerto: int = 2525
    smtp_usuario: str
    smtp_contrasena: str
    email_remitente: str = "comercial@nexorasolutions.es"

    # Le decimos dónde está el archivo de secretos
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


# Creamos la configuración una sola vez para usarla en todo el proyecto
config = Configuracion()