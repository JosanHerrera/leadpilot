# Imagen de LeadPilot: la usan la API y el panel (cambia solo el comando de arranque)

# 1. Partimos de un Linux pequeño que ya trae Python 3.13
FROM python:3.13-slim

# 2. Ajustes de Python: no crear archivos temporales y mostrar los mensajes al momento
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. Carpeta de trabajo dentro de la caja
WORKDIR /codigo

# 4. Primero solo la lista de librerías, y las instalamos
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Después, el resto del código
COPY . .

# 6. Puerto por el que escucha la API
EXPOSE 8000

# 7. Comando por defecto: arrancar la API en modo producción
CMD ["fastapi", "run", "app/main.py", "--host", "0.0.0.0", "--port", "8000"]