# Script: muestra los pipelines de negocios de HubSpot y sus fases (con sus códigos internos)
import httpx

from app.config import config

respuesta = httpx.get(
    "https://api.hubapi.com/crm/v3/pipelines/deals",
    headers={"Authorization": f"Bearer {config.hubspot_token}"},
)

print("Código de respuesta:", respuesta.status_code)

if respuesta.status_code == 200:
    for pipeline in respuesta.json()["results"]:
        print(f"\nPIPELINE: {pipeline['label']}  (id: {pipeline['id']})")
        for fase in pipeline["stages"]:
            print(f"   → {fase['label']}  (id: {fase['id']})")
else:
    print("Error:", respuesta.text)