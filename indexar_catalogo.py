# Script: guarda el catálogo de Nexora en ChromaDB y prueba una búsqueda
from app.rag import buscar_servicios, indexar_catalogo

print("Indexando el catálogo...")
total = indexar_catalogo()
print(f"Guardados {total} trozos en ChromaDB.\n")

# Prueba: una frase que NO usa las palabras exactas del catálogo
consulta = "Queremos llevar nuestros ordenadores de la oficina a internet"
print(f"Búsqueda de prueba: '{consulta}'\n")

for trozo in buscar_servicios(consulta):
    print("→ Encontrado:", trozo.metadata["servicio"])