# 🚀 LeadPilot · Agente comercial con IA

> [!IMPORTANT]
> **Proyecto de portfolio.** *Nexora Solutions S.L.* es una **empresa ficticia**. Su catálogo, sus tarifas, sus comerciales y todos los clientes que aparecen en este proyecto son **inventados**. Ningún email se envía a clientes reales: los correos aprobados llegan a un buzón de pruebas (Mailtrap).

LeadPilot atiende a los posibles clientes de una empresa B2B **desde que escriben hasta que un comercial aprueba la respuesta**:

1. El cliente rellena el formulario web.
2. Un **agente de IA** investiga su empresa, le pone una **nota de 0 a 100** explicando por qué, busca en el **catálogo** los servicios que encajan y **redacta un email** personalizado con precios reales del catálogo.
3. El lead se crea en el **CRM (HubSpot)** y se asigna al comercial adecuado según la nota.
4. Un comercial **revisa y aprueba** el email antes de enviarlo (*human in the loop*).
5. Un **panel** muestra los leads, las notas, la conversión y **cuánto cuesta la IA**.

## 🌐 Demo en vivo

| | Enlace |
|---|---|
| 📝 Formulario de Nexora | https://nexora-formulario.onrender.com |
| 📊 Panel comercial | https://leadpilot-panel.onrender.com |
| ⚙️ API (documentación) | https://leadpilot-api-vqt9.onrender.com/docs |

Puede enviar una solicitud **con datos inventados** y verla aparecer en el panel en unos segundos. El panel público es de **solo lectura** y oculta parte de los emails; solo el equipo comercial puede aprobar o descartar.

> ⏳ La demo usa planes gratuitos: si nadie la ha usado en 15 minutos, la primera petición puede tardar **hasta un minuto** en "despertar" el servidor.

---

## 🏗️ Arquitectura

```mermaid
flowchart LR
    F["📝 Formulario web<br/>(HTML + JS)"] -->|POST /leads| API
    N["🔁 n8n<br/>(webhook, en local)"] -.->|POST /leads| API

    subgraph API["⚙️ API · FastAPI"]
        direction TB
        R["Responde al instante<br/>(202 · procesando)"] --> BG["Trabajo en<br/>segundo plano"]
    end

    BG --> AG

    subgraph AG["🤖 Agente · LangGraph"]
        direction LR
        E["1. Enriquecer<br/>(sector, tamaño,<br/>necesidad)"] --> P["2. Puntuar<br/>(0-100 + motivo)"]
        P --> C["3. Buscar en<br/>el catálogo (RAG)"] --> M["4. Redactar<br/>email"]
    end

    AG <--> G["🧠 Gemini<br/>(LLM + embeddings)"]
    C <--> V[("📚 ChromaDB<br/>catálogo")]
    AG -.->|rastreos| LF["🔭 Langfuse"]

    BG --> DB[("🐘 PostgreSQL<br/>(Neon)")]
    BG --> HS["🗂️ HubSpot<br/>contacto + negocio<br/>+ comercial"]

    PA["📊 Panel · Streamlit"] -->|API key| API
    PA -->|Aprobar| SMTP["✉️ Email (SMTP)<br/>Mailtrap"]
    PA -->|Aprobar / descartar| HS
```

**Flujo de un lead:**

| Paso | Qué ocurre | Dónde |
|---|---|---|
| 1 | El cliente envía el formulario. La API lo guarda y **responde al instante** (`202`) | FastAPI + PostgreSQL |
| 2 | En segundo plano, el agente **enriquece** el lead: sector, tamaño estimado y necesidad | LangGraph + Gemini |
| 3 | Lo **puntúa de 0 a 100** con una rúbrica de franjas y explica el motivo | LangGraph + Gemini |
| 4 | Busca **por significado** los servicios del catálogo que encajan (RAG) | ChromaDB + embeddings |
| 5 | **Redacta el email** usando solo precios y servicios del catálogo | LangGraph + Gemini |
| 6 | Crea **contacto y negocio** en HubSpot. **Lead routing:** nota ≥ 70 → comercial sénior; resto → comercial general | HubSpot API |
| 7 | El comercial revisa, puede **editar** el email y lo **aprueba** (se envía y el negocio pasa a *Calificación*) o lo **descarta** (*Cerrado perdido*) | Panel + SMTP + HubSpot |

---

## 🧰 Tecnologías y por qué

| Tecnología | Para qué | Por qué esta |
|---|---|---|
| **Python 3.13 + FastAPI** | API del backend | Rápida, validación automática con Pydantic y documentación en `/docs` |
| **LangGraph + LangChain** | Agente de IA por pasos | Cada paso es un nodo de un grafo: fácil de entender, probar y ampliar |
| **Gemini** (`flash-lite`) | LLM y embeddings | Nivel gratuito y muy barato: **≈ 0,0008 $ por lead** |
| **ChromaDB** | Base de datos vectorial (RAG) | Ligera, sin servidor aparte |
| **PostgreSQL + SQLAlchemy** | Base de datos de leads | Estándar en empresa. En producción, **Neon** (gratis) |
| **HubSpot** (CRM gratuito) | Contactos, negocios, pipeline | CRM muy usado; integración por API REST |
| **n8n** | Automatización (webhook → API) | En local, con Docker. En la demo pública el formulario llama directo a la API |
| **Streamlit** | Panel comercial | Paneles de datos en Python puro |
| **Langfuse** | Observabilidad de la IA | Rastreo de cada paso del agente: entradas, salidas, tiempos y tokens |
| **pytest + set de evaluación** | Calidad | Pruebas del código **y** examen de la IA con métricas |
| **Docker + Docker Compose** | Empaquetado | Base de datos + API + panel con un solo comando |
| **GitHub Actions** | CI | En cada `push`: pruebas + construcción de la imagen Docker |
| **Render** | Despliegue | Plan gratuito, despliegue automático desde GitHub |

> 💸 **Todo el proyecto funciona con planes gratuitos**, sin tarjeta de crédito.

---

## 📏 Evaluación del agente

Un agente de IA no se puede probar solo "a ojo". Creé un **set de evaluación** ([`evaluacion/casos.json`](evaluacion/casos.json)) con **10 leads inventados** (calientes, medios, fríos y casos trampa: spam, estudiante, particular, producto que no vendemos, mensaje vago), cada uno con el **rango de nota que pondría un comercial** y el servicio que debería encontrar el RAG.

El script [`evaluar.py`](evaluar.py) pasa cada caso **3 veces** por el agente y mide:

| Métrica | Antes | Después |
|---|---|---|
| Nota dentro del rango esperado | 76 % | **100 %** |
| Clasificación caliente / no caliente (lead routing) | 84 % | **100 %** |
| El RAG encuentra el servicio correcto | 100 % | **100 %** |
| Variación de la nota del mismo lead (media / máxima) | 1,5 / 10 puntos | 2,5 / 10 puntos |
| Coste medio por lead | 0,00074 $ | 0,00080 $ |

**Qué detectó la evaluación:** el agente era **estable pero sesgado**: inflaba los leads ambiguos (un mensaje vago de una empresa grande sacaba 65-75 y se habría enviado al comercial sénior). La causa era un prompt que solo decía "sube la nota si…". Lo sustituí por una **rúbrica de franjas** con significado de negocio y la regla de que el tamaño de la empresa nunca sube un lead de franja.

Informes completos: [antes](evaluacion/informe_antes.md) · [después](evaluacion/informe_despues.md).

> ⚠️ **Limitación honesta:** la rúbrica se ajustó viendo estos mismos 10 casos, así que existe riesgo de **sobreajuste**. El siguiente paso sería ampliar el set con casos nuevos que el prompt no haya "visto".

---

## 🔭 Observabilidad con Langfuse

Cada lead genera un **rastreo** en Langfuse con el árbol de pasos del agente (`enriquecer → puntuar → buscar_catalogo → redactar_email`), lo que entró y salió de cada uno, el tiempo y los tokens. Los leads reales llevan la etiqueta `produccion` y los del examen `evaluacion`.

Revisando un rastreo de producción descubrí que el contexto del RAG **repetía las condiciones generales** y solo pasaba 1 servicio a la IA en vez de 2. Lo corregí y añadí una prueba para que no vuelva a ocurrir.

Langfuse es **opcional**: sin claves (por ejemplo, en GitHub Actions) el agente funciona igual.

---

## 🛡️ Robustez, seguridad y privacidad

- **Ningún lead se pierde:** la API guarda el lead y responde al instante; la IA y HubSpot trabajan en segundo plano. Si fallan, el lead queda en `error_ia` / `error_hubspot` y se puede **reintentar** desde el panel.
- **Reintentos automáticos** con espera creciente (20 s → 40 s) cuando Gemini devuelve errores temporales (`503`, `504`, `429`). Los errores permanentes (por ejemplo, una clave incorrecta) fallan al momento.
- **API protegida:** solo el formulario (`POST /leads`) es público; el resto exige la cabecera `X-API-Key` (comparada con `hmac.compare_digest`).
- **CORS** limitado a la web del formulario.
- **Panel en modo escaparate:** los visitantes ven la demo, pero solo el equipo comercial (con contraseña) puede aprobar o descartar.
- **RGPD:** los emails se muestran parcialmente ocultos en el panel público y **se ocultan antes de enviarse a Langfuse** (`la•••@empresa.es`). El formulario pide usar datos inventados.
- **Secretos:** las claves solo viven en `.env` (local, fuera de Git) o en las variables de entorno cifradas de Render.

---

## 💻 Ejecutarlo en local

**Requisitos:** Docker Desktop y claves gratuitas de Gemini, HubSpot y Mailtrap (Langfuse, opcional).

```bash
git clone https://github.com/JosanHerrera/leadpilot.git
cd leadpilot
cp .env.example .env        # y rellene sus claves
docker compose up --build
```

- API: http://localhost:8000/docs
- Panel: http://localhost:8501
- Formulario: abra `web/index.html` en el navegador (envía a n8n en local; el flujo está en [`n8n/`](n8n/)).

**Pruebas y evaluación** (con un entorno virtual de Python):

```bash
pip install -r requirements-dev.txt
pytest                     # 19 pruebas: no llaman a la IA, ni a HubSpot, ni a la base de datos
python evaluar.py 3        # examen del agente: 10 casos × 3 repeticiones (sí usa Gemini)
```

---

## 📁 Estructura

```
leadpilot/
├── app/
│   ├── main.py             # API FastAPI: endpoints, procesamiento en segundo plano
│   ├── agente/             # Agente LangGraph: estado, nodos (pasos) y grafo
│   ├── rag.py              # Catálogo en ChromaDB (búsqueda por significado)
│   ├── hubspot.py          # CRM: contactos, negocios, lead routing, pipeline
│   ├── correo.py           # Envío de emails por SMTP
│   ├── observabilidad.py   # Langfuse + ocultación de emails
│   ├── reintentos.py       # Reintentos con espera creciente
│   └── config.py, database.py, models.py, schemas.py, llm.py
├── panel/panel.py          # Panel comercial (Streamlit)
├── web/index.html          # Formulario de Nexora
├── n8n/                    # Flujo de n8n exportado
├── data/catalogo.md        # Catálogo y tarifas (ficticios)
├── evaluacion/             # Casos del examen e informes
├── evaluar.py              # Script de evaluación
├── tests/                  # Pruebas automáticas (pytest)
├── Dockerfile, docker-compose.yml
└── .github/workflows/ci.yml
```

---

## 🧭 Decisiones y limitaciones

- **Gemini gratuito en lugar de Azure OpenAI:** el proyecto debía ser 100 % gratis. Contrapartida: el nivel gratuito sufre picos de saturación (`503`), que se mitigan con los reintentos.
- **Render + Neon en lugar de Azure:** planes gratuitos sin tarjeta. Contrapartida: el servidor "duerme" tras 15 minutos sin uso y su disco se borra al reiniciar (por eso el catálogo se indexa al arrancar, en segundo plano).
- **n8n solo en local:** alojarlo en internet no es gratuito. En la demo pública el formulario llama directamente a la API.
- **Sin migraciones de base de datos (Alembic):** las tablas se crean al arrancar. Sería la siguiente mejora para cambiar el esquema sin perder datos.
- **Mejoras pendientes:** ampliar el set de evaluación, ofrecer varias tarifas cuando no se conoce el tamaño de la empresa y procesar emails entrantes además del formulario.

---

## 👤 Autor

**José Antonio Herrera Soto (Josan)** · Técnico Superior en DAM y Máster en IA Generativa y Automatizaciones. Más de 10 años en logística, ahora dedicado a la **automatización de procesos con IA**.

- 💼 LinkedIn: [jose-antonio-herrera-soto](https://www.linkedin.com/in/jose-antonio-herrera-soto-3b5980246)
- 🐙 GitHub: [JosanHerrera](https://github.com/JosanHerrera)
