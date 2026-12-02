# Script de prueba: lanza el agente con un lead de ejemplo
from app.agente.grafo import agente

lead = {
    "nombre": "Pepe",
    "email": "pepe1987@gmail.com",
    "empresa": "nada",
    "mensaje": "hola que tal, info",
}

print("Ejecutando el agente... (puede tardar unos segundos)\n")
resultado = agente.invoke(lead)

info = resultado["enriquecimiento"]
nota = resultado["puntuacion"]

print("=== ENRICHMENT ===")
print("Sector:   ", info.sector)
print("Tamaño:   ", info.tamano_estimado)
print("Necesidad:", info.necesidad)
print("Resumen:  ", info.resumen)
print()
print("=== SCORING ===")
print("Nota:  ", nota.puntuacion, "/ 100")
print("Motivo:", nota.motivo)
