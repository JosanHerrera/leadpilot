# Envío de emails por SMTP (en pruebas: Mailtrap, que los atrapa y no llegan a nadie)
import smtplib
from email.message import EmailMessage

from app.config import config


def enviar_email(destinatario: str, nombre: str, asunto: str, cuerpo: str) -> None:
    """Envía un email de texto. Si algo falla, lanza un error."""
    mensaje = EmailMessage()
    mensaje["From"] = f"Nexora Solutions <{config.email_remitente}>"
    mensaje["To"] = f"{nombre} <{destinatario}>"
    mensaje["Subject"] = asunto
    mensaje.set_content(cuerpo)

    with smtplib.SMTP(config.smtp_host, config.smtp_puerto, timeout=30) as servidor:
        servidor.starttls()  # cifra la conexión
        servidor.login(config.smtp_usuario, config.smtp_contrasena)
        servidor.send_message(mensaje)