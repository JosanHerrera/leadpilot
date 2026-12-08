#!/bin/sh
# Arranque de la API en Render (y en cualquier servidor).

# 1) Indexamos el catálogo EN SEGUNDO PLANO (el "&" del final),
#    con un límite de 3 minutos ("timeout 180").
#    Así la API se enciende al momento aunque Gemini o el servidor vayan lentos.
timeout 180 python indexar_catalogo.py &

# 2) Encendemos la API en el puerto que nos da Render.
exec fastapi run app/main.py --host 0.0.0.0 --port "${PORT:-8000}"