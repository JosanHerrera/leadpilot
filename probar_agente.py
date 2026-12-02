# Script de prueba: lanza el agente con un lead de ejemplo
from app.agente.grafo import agente

lead = {
    "nombre": "Laura Martín",
    "email": "laura.martin@logisticasur.es",
    "empresa": "Logística Sur S.L.",
    "mensaje": "Hola, queremos migrar nuestros servidores a la nube. "
               "¿Podéis enviarnos información y precios?",
}

print("Ejecutando el agente... (puede tardar unos segundos)\n")
resultado = agente.invoke(lead)

info = resultado["enriquecimiento"]
nota = resultado["puntuacion"]
correo = resultado["email_redactado"]

print("=== ENRICHMENT ===")
print("Sector:   ", info.sector)
print("Necesidad:", info.necesidad)
print()
print("=== SCORING ===")
print("Nota:  ", nota.puntuacion, "/ 100")
print("Motivo:", nota.motivo)
print()
print("=== EMAIL REDACTADO ===")
print("Asunto:", correo.asunto)
print()
print(correo.cuerpo)