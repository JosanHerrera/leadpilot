#!/bin/sh
# Arranque del panel en un servidor (Render)
exec streamlit run panel/panel.py --server.address 0.0.0.0 --server.port "${PORT:-8501}"
