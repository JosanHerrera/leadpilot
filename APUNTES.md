# Apuntes de LeadPilot

Conceptos y herramientas aprendidos durante el proyecto.

## Fase 1 — Entorno, base de datos y API

### Git y GitHub
- **Git**: guarda el historial de cambios del proyecto.
- **Commit**: una "foto" del proyecto en un momento dado. Permite volver atrás.
- **Rama `main`**: la línea principal del proyecto (nombre por defecto en GitHub).
- **.gitignore**: lista de archivos que Git nunca debe subir (`.venv`, `.env`, temporales).

### Entorno virtual (.venv)
- "Caja" con las librerías de este proyecto, separadas de las de otros proyectos.
- Se activa con `.\.venv\Scripts\Activate.ps1` (se ve `(.venv)` en la terminal).

### PostgreSQL
- Base de datos que guarda información en **tablas** (como un Excel muy potente).
- Diferencia con ChromaDB: ChromaDB busca textos "por significado" (RAG); PostgreSQL guarda datos estructurados.
- Estructura: **servidor** (edificio) → **bases de datos** (pisos) → **esquemas** (carpetas, por defecto `public`) → **tablas**.
- **Puerto**: la "puerta" por la que se conecta un programa. Usamos el **5433**.
- **UTF8**: codificación que admite ñ, tildes y emojis.
- **SQL**: el idioma de las bases de datos. Ej.: `CREATE DATABASE leadpilot;`
- **psql**: programa para hablar con PostgreSQL desde la terminal.
  - `\l` lista las bases de datos · `\q` sale · `q` sale de una lista larga.
- **pgAdmin 4**: programa visual para ver la base de datos.
- **Usuario `postgres`**: administrador (prompt `=#`). Solo para tareas de administración.
- **Usuario `leadpilot_app`**: usuario propio de la API (prompt `=>`), dueño de la base `leadpilot`.
- **Principio de mínimo privilegio**: cada programa solo con los permisos que necesita. Si roban la contraseña de la API, solo afecta a `leadpilot`.

### FastAPI
- Herramienta de Python para crear **APIs**.
- **API**: el "camarero" que recibe pedidos de otros programas (n8n, el panel) y devuelve respuestas.
- **Endpoint**: cada "plato de la carta". Ej.: `POST /leads` (guardar un lead), `GET /leads` (listarlos).
- Ventajas: documentación automática para probar la API, comprueba los datos que recibe, rápida y con soporte de streaming.
- **Uvicorn**: el programa que pone la API en marcha ("abre el restaurante").

### Cómo funciona una API (pantalla /docs)
- **/docs**: página automática para probar la API sin n8n. También sirve para enseñarla o pasarla a otros desarrolladores.
- **Health check** (`GET /`): "timbre" para comprobar que la API está viva. Azure lo usará para reiniciarla si falla.
- **Métodos HTTP**: `GET` = dame datos (leer) · `POST` = toma datos (crear).
- **Códigos de respuesta**: `200` bien · `201` creado · `404` no existe · `422` datos no válidos · `500` error en nuestro código.
- **JSON**: formato estándar para intercambiar datos entre programas. Parejas `"clave": "valor"` entre `{ }`. Una lista va entre `[ ]`.
- **Response body**: los datos devueltos · **Headers**: información técnica · **Curl**: el mismo pedido como comando de terminal.

### Secretos (.env)
- **.env**: guarda contraseñas y claves. NUNCA se sube a GitHub (está en `.gitignore`).
- **.env.example**: plantilla sin secretos que sí se sube, para saber qué variables hacen falta.
- **DATABASE_URL**: `postgresql+psycopg://usuario:contraseña@servidor:puerto/base_de_datos`
- Si una contraseña se ve (captura, chat...), se cambia. En psql: `\password usuario` (no se muestra al escribir).
- Nunca hacer capturas con el `.env` abierto.

### Conexión Python ↔ PostgreSQL
- **psycopg**: el "cable" entre Python y PostgreSQL.
- **SQLAlchemy (ORM)**: trabajar con la base de datos usando Python en vez de SQL. Crea las tablas a partir de clases.
- **Motor**: la "línea de teléfono" con la base de datos (se crea una vez).
- **Sesión**: una "llamada" por esa línea para cada pedido. Siempre se cierra al terminar.
- **Base**: el "molde" del que heredan todas las tablas.
- `add` prepara · `commit` guarda de verdad · `refresh` recupera lo que puso PostgreSQL (id, fecha).
- **Clave primaria (`id`)**: número único de cada fila.
- **pydantic-settings**: lee el `.env` y avisa si falta alguna variable.

### Models vs Schemas (pregunta de entrevista)
- **models.py**: cómo se GUARDA un lead en la base de datos.
- **schemas.py** (Pydantic): qué datos ACEPTA y DEVUELVE la API.
- Se separan para que el cliente no pueda decidir campos del sistema (id, estado, fecha).
- **Pydantic** valida solo: formato de email, longitudes, valores permitidos. Si falla → `422` y no se guarda nada.

### Estructura del proyecto
- `app/__init__.py`: marca la carpeta `app` como **paquete** de Python (permite `from app.config import ...`).
- `app/config.py` (secretos) · `database.py` (conexión) · `models.py` (tablas) · `schemas.py` (validación) · `main.py` (endpoints).
- **requirements.txt**: lista de librerías con versiones. Se crea con `pip freeze > requirements.txt` y se instala con `pip install -r requirements.txt`.
- ⚠️ En PowerShell, `>` guarda en UTF-16: cambiarlo a **UTF-8** (abajo a la derecha en VS Code).

## Fase 2 — Agente con IA

### Modelo de IA (LLM)
- Usamos **Gemini Flash-Lite** (Google), nivel gratuito, sin tarjeta.
- Azure OpenAI descartado: el crédito gratuito dura 30 días y para usar la IA hay que pasar a pago por uso.
- **langchain-google-genai**: el "enchufe" de LangChain para Gemini.
- `app/llm.py` es el único archivo que sabe qué proveedor usamos → cambiar de IA sin tocar el resto (no depender de un proveedor).
- El modelo se elige en el `.env` (`LLM_MODELO`).
- `timeout` y `max_retries`: para que la IA dé un error claro en vez de quedarse colgada.
- `.invoke()` envía el mensaje · `.text` devuelve solo el texto de la respuesta.

### Errores aprendidos
- Leer siempre la **última línea** de un error.
- `401` = clave no válida · `503` = el servidor del proveedor está saturado (no es culpa nuestra).
- Si cambias el `.env`, **cierra las terminales y abre una nueva** (VS Code guarda los valores antiguos y tienen prioridad).
- Si un secreto aparece en una captura → cambiarlo (borrar clave y crear otra).

### LangGraph (el agente)
- **Agente**: la IA hace varias tareas en orden, pasándose información.
- **LangGraph**: monta el agente como un diagrama de pasos.
- **Nodo**: cada paso (una función). Nuestros nodos: `enriquecer` y `puntuar`.
- **Arista (edge)**: cada flecha, el orden de los pasos. `START` → enriquecer → puntuar → `END`.
- **Estado**: la "carpeta" que viaja por el diagrama. Cada nodo lee y devuelve solo lo que añade.
- **Salida estructurada** (`with_structured_output`): obliga a la IA a rellenar una ficha (Pydantic) en vez de texto libre. Así la nota es un número que se puede guardar.
- **Prompt con criterios claros** → la nota es **explicable**.
- Probar con leads buenos y malos: Laura 85-90, Pepe (gmail, vago) 10.
- La IA no responde siempre igual → hace falta un **set de evaluación**.
- Archivos: `app/agente/estado.py`, `nodos.py`, `grafo.py`.

### Integración con la API
- `POST /leads`: guarda el lead → llama al agente → guarda los resultados.
- `try/except`: si la IA falla, el lead NO se pierde (estado `error_ia`).
- `create_all` solo crea tablas nuevas, no modifica las existentes. Para cambiar una tabla con datos reales → **migraciones (Alembic)**. Nosotros borramos la de prueba (`DROP TABLE leads;`).
- requirements: usar siempre `pip freeze | Out-File -Encoding ascii requirements.txt`

## Fase 3 — RAG del catálogo + email

### RAG con ChromaDB
- **RAG**: buscar información en nuestros documentos y dársela a la IA para que no invente.
- **ChromaDB**: base de datos vectorial. Guarda textos como **embeddings** (números) para buscar **por significado**.
- No tiene programa visual tipo pgAdmin: se comprueba **haciendo búsquedas de prueba**.
- **Embeddings de Gemini** (`gemini-embedding-001`): gratis con la misma clave.
- **Chunks**: el catálogo se trocea por cada sección `##` (6 trozos). Cada trozo lleva un **metadato** (nombre del servicio).
- La carpeta `chroma_db/` NO se sube a GitHub: se regenera con `python indexar_catalogo.py`.
- `app/rag.py`: único archivo que sabe del RAG (se podría cambiar a pgvector sin tocar el resto).
- Ejemplo: "llevar ordenadores a internet" → encuentra "Migración a la nube".

### Nodos nuevos
- `buscar_catalogo`: busca en ChromaDB (**un nodo no tiene por qué usar IA**). Añade siempre "Condiciones generales".
- `redactar_email`: el tipo de email **depende de la nota** (≥ 40 recomienda servicio y precios; < 40 pide más detalles).
- Norma "usa SOLO el catálogo" → evita **alucinaciones** (inventar precios).
- Diagrama: enriquecer → puntuar → buscar_catalogo → redactar_email.

### Human In The Loop (preparado)
- El email se guarda con estado `pendiente_aprobacion`: la IA NUNCA escribe a un cliente sin que lo apruebe un comercial.
- `\n` = salto de línea dentro de un texto JSON.

### Mejoras detectadas (para la evaluación)
- Si no sabe el tamaño de la empresa, solo da la tarifa de pequeña empresa.
- La nota de un mismo lead varía (Carlos: 85 y 75).

## Fase 4A — HubSpot (CRM)

- **CRM**: la "agenda de ventas" de los comerciales. **Contacto** = la persona · **Negocio (deal)** = la posible venta.
- **Pipeline**: el tablero con las fases de la venta (Prospección → Calificación → Propuesta → Negociación → Cerrado).
- Cuenta **gratuita**; licencias GTM (comerciales) limitadas → solo 2 comerciales: Marta Gómez (sénior) y yo.
- **Clave de servicio (Service Key)**: clave de API de HubSpot (las "apps privadas" ya no se pueden crear en cuentas nuevas). Va en el `.env` (`HUBSPOT_TOKEN`).
- **Scopes**: permisos de la clave. Solo los necesarios: contactos, negocios (leer/escribir) y owners (leer).
- **httpx**: librería para llamar a APIs de otros desde Python. Cabecera `Authorization: Bearer <clave>`.
- **Lead routing**: nota ≥ 70 → Marta (sénior); resto → yo.
- **Upsert**: crea el contacto o lo actualiza si el email ya existe (evita duplicados).
- **Asociación**: une el negocio con su contacto (`associationTypeId: 3`).
- Los ids de fases, pipeline y comerciales no son secretos, son códigos internos (`ver_pipeline.py`, `probar_hubspot.py`).
- `POST /leads` → IA → HubSpot. Dos `try/except`: `error_ia` o `error_hubspot` (si falla HubSpot se conserva el análisis de la IA).
- Guardamos `hubspot_negocio_id` para poder actualizar el negocio al aprobar el email (Fase 5).
- Truco de Gmail: `tuemail+algo@gmail.com` llega a tu bandeja pero cuenta como otro email.
- Invitaciones de usuarios: abrirlas en **ventana de incógnito** para no mezclar sesiones.

## Fase 4B — n8n + formulario web

### Docker y redes
- n8n vive dentro de un **contenedor** Docker: para él, `localhost` es su propio contenedor.
- Para llegar a la API de mi PC: `http://host.docker.internal:8000`.
- La API se arranca con `--host 0.0.0.0` para que Docker pueda llamarla. Firewall: permitir solo **redes privadas**.

### Workflow de n8n
- Webhook (POST, ruta `nuevo-lead`) → HTTP Request (POST /leads) → Responder al webhook.
- **Webhook**: dirección que "despierta" el flujo cuando llegan datos (buzón con timbre).
- **CORS `*`**: permite que el formulario web envíe datos a n8n (en producción, solo la web de la empresa).
- **Expresiones** `{{ $json.body.nombre }}`: datos que cambian en cada ejecución.
- Cuerpo con "campos de abajo" en vez de JSON a mano → no se rompe con comillas o saltos de línea.
- La respuesta al formulario solo devuelve `ok` y el nombre (nunca la nota ni datos internos).
- **URL de prueba** (`/webhook-test/`) vs **producción** (`/webhook/`): la de producción funciona siempre con el workflow **publicado**.
- "Escuchar evento" dentro del nodo solo prueba ESE nodo; para todo el flujo: **Probar flujo de trabajo**.
- Workflow exportado en `n8n/` → en GitHub (no tiene claves: están en el `.env` de la API).

### Formulario web (`web/index.html`)
- Página propia de Nexora: HTML + CSS + JavaScript (`fetch` envía los datos al webhook).
- Valida los campos antes de enviar, muestra "Enviando…" y luego "Gracias, nombre".
- Aviso de empresa ficticia al pie.

### Errores aprendidos
- El **traductor del navegador** cambia nombres de datos en pantalla (`email` → "correo electrónico"). Desactivarlo en localhost.
- Si n8n devuelve datos de otro lead → revisar el **método** (GET lista, POST crea).

## Fase 5 — Panel + aprobación humana

### Human In The Loop
- "Una persona en el circuito": la IA prepara, la persona decide antes de que algo llegue al cliente.
- Estados: `pendiente_aprobacion` → `aprobado` o `descartado`.

### Endpoints nuevos (5A)
- `GET /leads/{id}` ver uno · `PATCH /leads/{id}/email` corregir · `POST /leads/{id}/aprobar` · `POST /leads/{id}/descartar`.
- **Parámetro de ruta** `{id}`: parte de la dirección que cambia (`/leads/3`).
- **PATCH**: modificar una parte de algo que ya existe.
- **HTTPException**: responder con un error a propósito.
  - `404` el lead no existe.
  - `409` conflicto: solo se puede tocar un lead pendiente → evita aprobar dos veces (doble clic) o editar un email ya aprobado.
- `EmailEditar`: el comercial solo puede cambiar asunto y cuerpo, nunca nota, estado ni comercial.
- El panel hablará con la API (no con la base de datos): la lógica vive en un solo sitio.

### Panel comercial (5B) — Streamlit
- `panel/panel.py`: el comercial ve contadores, la lista de pendientes ordenada por nota y el email editable.
- El panel NO toca la base de datos: llama a la API con `httpx`.
- `API_URL` con `os.getenv`: la dirección de la API se cambia sin tocar código (útil en Docker).
- "Aprobar" guarda antes los cambios sin guardar → no se pierde la corrección del comercial.
- `st.session_state`: memoria de Streamlit entre recargas (para mostrar el aviso tras pulsar un botón).
- `.streamlit/config.toml`: colores de la marca Nexora.
- Se arranca con `streamlit run panel/panel.py` → http://localhost:8501
- Terminales a la vez: API + panel + una libre para comandos.

### Envío de emails + HubSpot (5C)
- **SMTP**: el "idioma" estándar para enviar emails. Python lo trae de serie (`smtplib` + `email`).
- **Mailtrap (Sandbox)**: buzón de pruebas gratuito (50 emails/mes, sin tarjeta). Atrapa los emails: nunca llegan a nadie.
  - Host `sandbox.smtp.mailtrap.io`, puerto 2525. Credenciales en el `.env`.
- `app/correo.py`: EmailMessage (sobre y carta) → SMTP (oficina) → `starttls` (cifrado) → `login` → `send_message`.
- `config.py` es estricto: si el `.env` tiene variables que no conoce, da error → hay que declararlas.
- **Aprobar**: 1) envía el email; si falla → `502` y el lead sigue pendiente. 2) marca "aprobado". 3) mueve el negocio a **Calificación** en HubSpot.
- **Descartar**: no envía nada y mueve el negocio a **Cerrado perdido**.
- Orden importante: primero enviar, luego marcar como aprobado. Si falla HubSpot después, no se deshace (el email ya salió).
- `502`: falló un servicio externo.
- `mover_negocio`: PATCH a HubSpot para cambiar la fase (`dealstage`).

### Métricas (5D)
- **Tokens**: trocitos de texto (~¾ de palabra). La IA cobra por millón de tokens de entrada y de salida (la salida es más cara).
- `get_usage_metadata_callback()` (LangChain): "contador" que suma los tokens de todas las llamadas del agente sin tocar los nodos.
- `time.perf_counter()`: cronómetro para medir lo que tarda la IA.
- Precios en `config.py` → se cambian sin tocar código.
- Resultado real: ~1.330 tokens por lead → **0,00077 $ por lead (0,77 $ por 1.000 leads)**, ~18 s. Coste real: 0 € (nivel gratuito).
- `ALTER TABLE ... ADD COLUMN`: añadir columnas SIN borrar los datos (lo que automatiza Alembic).
- Panel: `st.expander` (bloque plegable), `st.metric`, `st.bar_chart`.
- Tasa de respuesta = aprobados / (aprobados + descartados).

### Procesamiento en segundo plano + reintentos
- Antes: el formulario esperaba ~18 s a la IA. Ahora responde al instante.
- **BackgroundTasks** (FastAPI): "después de responder, haz esto". Como el camarero que toma nota y se va mientras cocina trabaja.
- `POST /leads` → guarda con estado `procesando` y responde **202 Accepted** ("recibido, lo estoy procesando").
- `procesar_lead`: IA + HubSpot en segundo plano, con su **propia sesión** de base de datos (la de la petición se cierra al responder).
- Estados: procesando → pendiente_aprobacion → aprobado / descartado · o error_ia / error_hubspot.
- `POST /leads/{id}/reintentar`: solo para leads con error (si no, 409). Reutiliza `procesar_lead`.
- Panel: aviso 🔄 de leads en proceso con botón Actualizar (`st.rerun()`), y aviso ⚠️ de errores con botón 🔁 Reintentar (`key` única por botón).
- Probado con un 503 real de Google: el lead no se perdió y se recuperó con Reintentar.

## Fase 6 — Docker + GitHub Actions + despliegue

### Docker (contenedores)
- **Contenedor**: "caja" con el programa y todo lo que necesita. Funciona igual en cualquier sitio (como el contenedor de barco).
- **Dockerfile**: la hoja de carga (instrucciones para preparar la caja). Una sola imagen para la API y el panel.
- **Imagen**: la caja preparada · **Contenedor**: la imagen encendida.
- `.dockerignore`: lo que NO entra en la caja (sobre todo el `.env`: las claves se pasan desde fuera).
- Copiar `requirements.txt` antes que el código → **caché**: reconstruir tarda segundos.
- `fastapi run` = modo producción (`fastapi dev` = desarrollo).
- **Docker Compose** (`docker-compose.yml`): arranca varias cajas juntas y las conecta. `docker compose up --build` / `docker compose down`.
  - `db` (imagen oficial postgres:17, sin puerta a la calle), `api` (puerto 8000), `panel` (puerto 8501).
  - Dentro de Docker las cajas se llaman por su nombre (`db`, `api`).
  - **Volumen**: disco para que los datos no se borren al apagar.
  - **healthcheck** + `depends_on`: orden de arranque (BD lista → API → panel).
- Si cambias el código, hay que reconstruir (`--build`): el código va dentro de la caja.

### Errores aprendidos
- `pip freeze` apunta ~200 librerías con versiones de Windows → en Linux falló (`ResolutionImpossible` con opentelemetry).
  - Buena práctica: `requirements.txt` solo con las librerías que usamos directamente (8). Las nuevas se añaden a mano.
- **Caso límite** (*edge case*): con la base de datos vacía, el gráfico del panel fallaba. Probar siempre "¿y si no hay datos?".
- `extra="ignore"` en `config.py`: permite variables en el `.env` que la API no usa (como `POSTGRES_PASSWORD`).

### Pruebas automáticas (pytest)
- **Prueba (test)**: pequeño programa que comprueba que el código hace lo que debe (la lista de comprobación del camión).
- `pytest -v` las ejecuta. Archivos `tests/test_*.py`, funciones `test_*`, `assert` = "asegúrate de que esto es verdad".
- `TestClient`: hace peticiones a la API sin encenderla.
- Probamos solo nuestro código (salud, validaciones 422, lead routing, coste de la IA). La IA y HubSpot no: no hay claves en GitHub y gastaría llamadas.
- Probar los **bordes** (nota 70 exacta).
- `requirements-dev.txt`: librerías solo de desarrollo (pytest), con `-r requirements.txt` para incluir el resto.
- `pytest.ini`: dónde están las pruebas y cómo encontrar `app/`.

### GitHub Actions (CI)
- **CI** (Integración Continua): GitHub revisa el código solo en cada `git push`. **CD**: además lo despliega.
- Workflow en `.github/workflows/ci.yml`: trabajo `pruebas` (Python + librerías + pytest) y trabajo `docker` (construir la imagen), que solo arranca si las pruebas pasan (`needs`).
- GitHub presta un Linux limpio gratis (repositorios públicos).
- Variables de entorno FALSAS en el workflow: nunca claves reales.
- Resultado en la pestaña **Actions**: ✅ verde / ❌ rojo.

### Seguridad para internet
- **Público**: `GET /` (health check) y `POST /leads` (formulario de contacto). **Privado**: ver, editar, aprobar, descartar y reintentar.
- **API key**: cabecera `X-API-Key`. Sin ella o incorrecta → `401`. `dependencies=PRIVADO` en cada endpoint privado.
- `hmac.compare_digest`: comparar contraseñas de forma segura.
- Sin `API_KEY` configurada (en mi PC) no se exige → desarrollo y pruebas igual que antes.
- Panel: contraseña (`PANEL_PASSWORD`, campo `type="password"`, `st.session_state`, `st.stop()`) y envía la llave en cada petición.
- Claves largas con `python -c "import secrets; print(secrets.token_urlsafe(32))"`.
- Probar con variables solo en esa terminal: `$env:API_KEY="prueba123"; fastapi dev app/main.py`
- `monkeypatch` (pytest): cambiar algo solo durante una prueba. 11 pruebas.

### CORS
- El navegador solo deja que una web llame a otra dirección si esta la tiene en su "lista de invitados".
- `CORSMiddleware` con `allow_origins` desde la configuración (`CORS_ORIGENES`): `*` en local, solo la web del formulario en Render.
- Solo POST/GET y solo la cabecera `Content-Type`: ninguna web puede usar la llave desde el navegador.
- **Middleware**: filtro por el que pasan todas las peticiones.

### Neon (base de datos en la nube)
- PostgreSQL gestionado, gratis permanente, sin tarjeta. Región Frankfurt (igual que Render).
- Conexión **directa** (no la *pooled*), con `postgresql+psycopg://` y `sslmode=require` (conexión cifrada).
- La dirección va SOLO en Render, no en mi `.env`. Las tablas las crea la API al arrancar.

### Modo escaparate y formulario online
- Panel: cualquiera VE (leads, notas, emails, métricas); solo el comercial ACTÚA (contraseña en la barra lateral).
- Emails ocultos para visitantes: `la•••••@empresa.es` (protección de datos). El nombre se muestra completo.
- Botones con `disabled=not puede_actuar`. Interruptor `DEMO_ACCIONES_PUBLICAS` (apagado).
- Formulario: en local envía a n8n; en internet, directo a la API (opción A). Aviso "despertando el servidor" y botón "Ver mi solicitud en el panel".

## Fase 6 (parte 2): despliegue en internet

### Render (dónde vive la aplicación)
- **Qué es:** una plataforma que coge el código de GitHub, lo construye con Docker y lo publica en internet.
- **Por qué Render y no Azure:** el proyecto tiene que ser 100 % gratis y sin tarjeta. Render tiene un plan gratuito real.
- **3 servicios:**
  - **API** (Web Service con Docker).
  - **Panel** (Web Service con Docker).
  - **Formulario** (Static Site: solo HTML, sin servidor).
- **Despliegue automático:** cada `git push` a `main` vuelve a desplegar los servicios.
- **Limitaciones del plan gratis:**
  - Se duerme a los 15 minutos sin uso y tarda unos 50 segundos en despertar.
  - 512 MB de memoria.
  - El disco se borra en cada reinicio (por eso el catálogo se indexa al arrancar).
- **Variables de entorno:** las claves se ponen en Render → Environment. Nunca van en el código ni en GitHub.
- **$PORT:** Render elige el puerto (10000) y nos lo pasa en la variable `PORT`. Por eso arrancamos con `--port "${PORT:-8000}"`, que significa "usa PORT y, si no existe, usa 8000".

### Neon (la base de datos en la nube)
- **Qué es:** PostgreSQL en la nube, gratis para siempre.
- Se usa la URL **directa** (no la *pooled*) con `sslmode=require`, que obliga a que la conexión vaya cifrada.

### Health check (comprobación de salud)
- Render llama a una ruta (`/` en la API, `/_stcore/health` en el panel) para saber si el servicio está vivo.
- **Despliegue sin caída (*zero-downtime*):** la versión antigua sigue funcionando hasta que la nueva responde bien. Si la nueva falla, no se rompe nada.

### Problema real que resolvimos: la API no arrancaba
- **Síntoma:** el despliegue se quedaba esperando sin ningún mensaje después de `Deploying...`.
- **Causa:** al arrancar, primero se indexaba el catálogo (cargar ChromaDB y llamar a Gemini). En la máquina gratuita, lenta, tardaba tanto que la API no se encendía y Render pensaba que estaba caída.
- **Diagnóstico:** probé `python indexar_catalogo.py` en mi PC → funcionaba, así que el problema era de Render, no de Gemini.
- **Solución** en `iniciar_api.sh`:
  - `timeout 180 python indexar_catalogo.py &`
    - `&` → lo ejecuta en segundo plano, sin esperar.
    - `timeout 180` → lo corta a los 3 minutos si se cuelga.
  - `exec fastapi run ...` → la API se enciende al momento.
- **Caso límite:** si llega un lead antes de que termine la indexación, ese lead queda en `error_ia`. No se pierde: se arregla con 🔁 Reintentar.

### Scripts de arranque (.sh) y saltos de línea
- La orden de arranque de Docker en Render daba error 127 por las comillas → la pasamos a scripts: `sh iniciar_api.sh` y `sh iniciar_panel.sh`.
- **LF vs CRLF:** Windows termina las líneas con CRLF y Linux con LF. Un `.sh` con CRLF falla en Linux. `.gitattributes` con `*.sh text eol=lf` lo evita.

### Seguridad
- **Clave de la API (`X-API-Key`):** las rutas privadas (ver, editar, aprobar, descartar y reintentar leads) exigen una clave. La ruta pública es enviar un lead.
  - Se compara con `hmac.compare_digest`, que tarda lo mismo acierte o falle, para que no se pueda adivinar la clave midiendo tiempos.
  - En local la clave está vacía, así que no hay cerradura.
- **CORS:** el navegador solo deja llamar a la API desde las webs que la API autoriza. En Render: `CORS_ORIGENES=https://nexora-formulario.onrender.com` (sin `/` al final).
- **Panel en modo escaparate:**
  - Los visitantes ven los leads, con el email parcialmente oculto (`la•••••@dominio.com`).
  - Solo yo puedo aprobar o descartar, con la contraseña `PANEL_PASSWORD`.
  - `DEMO_ACCIONES_PUBLICAS=false` por defecto.
- **RGPD:** ocultar datos personales en el panel público y pedir en el formulario que se usen datos inventados.

### Email desde Render
- Render gratis bloquea el envío de correo por los puertos 25, 465 y 587, pero el **2525** (el que usa Mailtrap) funciona.

### n8n en internet
- n8n se queda **solo en local**. Alojarlo en internet costaría dinero o sería poco fiable.
- En internet, el formulario llama directamente a la API (`POST /leads`).
- Para la entrevista: "en local uso n8n como capa de automatización; en la demo pública, el formulario llama directo a la API para que sea gratis".

### Para explicar en una entrevista
> "Desplegué LeadPilot con Docker en Render y PostgreSQL en Neon, gratis. Cada push a GitHub ejecuta las pruebas con GitHub Actions y Render despliega automáticamente. Protegí la API con clave y CORS, y el panel público oculta los datos personales. Tuve un problema de arranque en la máquina gratuita y lo resolví indexando el catálogo en segundo plano para que la API pasara la comprobación de salud."

## Fase 7 — Evaluación, observabilidad y README

### Set de evaluación (el "examen" del agente)
- **Qué es:** una lista de leads inventados (`evaluacion/casos.json`) donde YO decido de antemano qué nota deberían sacar (un rango, por ejemplo 70-100) y qué servicio debería encontrar el RAG.
- **Por qué rangos y no una nota exacta:** ni un comercial humano pondría siempre la misma cifra.
- **10 casos:** 3 calientes, 3 medios y 4 fríos, con casos trampa: spam, estudiante, particular, algo que Nexora no vende y un mensaje vago.
- `evaluar.py` pasa cada caso **3 veces** por el agente (directamente, sin base de datos, HubSpot ni emails) y mide:
  - **Nota en rango:** % de notas dentro del rango esperado.
  - **Caliente / no caliente:** si acierta el lead routing (≥ 70 → Marta). Es la más importante para el negocio.
  - **RAG:** si encuentra el servicio correcto.
  - **Variación:** cuánto cambia la nota del mismo lead entre ejecuciones (estabilidad).
  - **Coste y tiempo medio** por lead.
- Guarda un informe en Markdown (`evaluacion/informe.md`) y los datos en JSON.

### Lo que descubrió el examen
- **Antes:** 76 % en rango y 84 % en routing. El agente era **estable pero sesgado**: inflaba los leads medios (gestoría 75-85, mensaje vago 65-75).
- **Causa:** el prompt de `puntuar` solo decía "sube la nota si…" y el modelo sumaba puntos por cada cosa buena.
- **Solución: rúbrica de franjas.** Cada franja tiene significado de negocio:
  - 80-100: necesidad concreta + señales claras de compra + empresa mediana o grande.
  - 60-79: necesidad concreta + alguna señal de compra.
  - 40-59: necesidad que encaja, pero solo pide información.
  - 20-39: mensaje vago.
  - 0-19: no es un cliente real (spam, estudiante, particular, algo que no vendemos).
  - **Regla clave:** el tamaño de la empresa y el email solo afinan dentro de la franja; nunca suben de franja.
- **Después:** 100 % en rango, 100 % en routing y 100 % en RAG. El coste sube un 8 % (prompt más largo): ~0,0008 $ por lead.
- **Sobreajuste:** ajusté el prompt viendo los mismos 10 casos, como estudiar con el examen delante. Lo correcto sería añadir casos nuevos. Decirlo demuestra criterio.
- **Temperatura:** la variación fue baja (media 1,5-2,5 puntos), así que no hizo falta bajarla. Decidido con datos.

### Reintentos con espera creciente (retry con backoff)
- Gemini gratuito devuelve a menudo **503** (saturado), **504** (tarda demasiado) o **429** (vas muy rápido). Son **errores temporales**: se arreglan esperando.
- `app/reintentos.py`: si el error es temporal, espera y repite, cada vez esperando más (API: 20 s → 40 s; examen: 30 s → 60 s). Si es **permanente** (por ejemplo, una clave incorrecta), falla al momento, porque esperar no lo arreglaría.
- **Un solo módulo** compartido por la API y el examen, sin código duplicado.
- El tiempo guardado del lead **no cuenta las esperas**, para no falsear la métrica.

### Langfuse (observabilidad)
- **Qué es:** la "caja negra" del agente. Guarda cada paso (enriquecer → puntuar → buscar_catalogo → redactar_email) con entrada, salida, tiempo y tokens.
- **Quién lo ve:** solo yo (cuenta privada). No aparece en el panel. El panel es para el comercial y Langfuse para el desarrollador.
- **Plan Hobby:** gratis, sin tarjeta, 50.000 unidades al mes. Región **EU** (`cloud.langfuse.com`).
- **Claves:** `LANGFUSE_PUBLIC_KEY` (identifica el proyecto), `LANGFUSE_SECRET_KEY` (la contraseña) y `LANGFUSE_HOST`. En `.env` y en Render, nunca en GitHub.
- **Cómo se conecta:** un *CallbackHandler* que se pasa al agente: `agente.invoke(datos, config=config_agente("lead_3", ["produccion"]))`.
- **Etiquetas:** `produccion` (leads reales) y `evaluacion` (examen), para no mezclarlos.
- **Opcional:** sin claves (por ejemplo, en GitHub Actions) el agente funciona igual. La observabilidad nunca debe tumbar el sistema.
- **RGPD:** la función `ocultar_emails` tapa los emails antes de enviarlos (`la•••@empresa.es`).
- **Filtro útil:** "Es la observación de raíz" = Cierto → una fila por lead.

### Fallos que encontré gracias a la observabilidad
- **Condiciones generales duplicadas:** el RAG a veces devolvía "Condiciones generales" como uno de los 2 trozos, y luego el código las añadía otra vez. La IA recibía 1 servicio en vez de 2. **Arreglo:** pedir 3 trozos, quitar las condiciones, quedarse con 2 servicios y añadir las condiciones una sola vez. Con una prueba para que no vuelva a pasar.
- **No sacar conclusiones de un solo dato:** en un lead, redactar el email tardó el 72 % del tiempo; en otro, puntuar tardó 22 s. La lentitud dependía de la saturación de Google, no del código. Para conclusiones hacen falta medias (Paneles de Langfuse).

### Caso límite: la ñ en el email
- `nuñez@gmail.com` no es válido: el formato clásico de email no admite ñ ni tildes antes de la @ (Gmail tampoco las permite). La validación del formulario lo detecta antes de llegar a la API.

### README
- La portada del repositorio: lo que lee un reclutador.
- Contiene: aviso de empresa ficticia, demo, diagrama **Mermaid** (GitHub lo dibuja solo), tecnologías y por qué, evaluación antes/después, observabilidad, seguridad, cómo ejecutarlo, decisiones y limitaciones, y autor.
- **Contar las limitaciones** (plan gratuito, sobreajuste, n8n solo en local, sin Alembic) demuestra criterio.

### Pruebas
- 19 pruebas en total: API (11), observabilidad (3), reintentos (4) y RAG sin duplicados (1).

### Para explicar en una entrevista
> "Creé un set de evaluación con 10 casos y métricas de negocio. Detectó que el scoring inflaba los leads ambiguos (84 % de acierto en el reparto); lo corregí con una rúbrica de franjas y llegué al 100 %, siendo consciente del riesgo de sobreajuste. Añadí observabilidad con Langfuse, ocultando los datos personales, y gracias a ella encontré un fallo en el contexto del RAG. También implementé reintentos con espera creciente para los errores temporales del LLM."
