#!/bin/sh
# Arranque de la API en un servidor (Render): prepara el catálogo y enciende la API
python indexar_catalogo.py
exec fastapi run app/main.py --host 0.0.0.0 --port "${PORT:-8000}"