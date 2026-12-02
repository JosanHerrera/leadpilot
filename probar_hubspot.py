# Script de prueba: comprueba que la clave de HubSpot funciona
import httpx

from app.config import config

respuesta = httpx.get(
    "https://api.hubapi.com/crm/v3/owners",
    headers={"Authorization": f"Bearer {config.hubspot_token}"},
)

print("Código de respuesta:", respuesta.status_code)

if respuesta.status_code == 200:
    for propietario in respuesta.json()["results"]:
        print(f"→ {propietario['firstName']} {propietario['lastName']} (id: {propietario['id']})")
else:
    print("Error:", respuesta.text)