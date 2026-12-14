# Aula-SAMA

Aula-SAMA es un asistente educativo basado en RAG para apoyar a la comunidad general en la comprensión de la gestión del riesgo y el monitoreo de amenazas en Antioquia, inicialmente en temas como inundaciones, movimientos en masa y avenidas torrenciales.

El proyecto prioriza cuatro propiedades: **grounding en fuentes oficiales**, **trazabilidad**, **abstención segura cuando la evidencia no es suficiente** y **capacidad de evolución sin mezclar el RAG educativo con un futuro sistema operacional de alertas**.

## Arquitectura propuesta

![Arquitectura Aula-SAMA](docs/diagrams/aula-sama-architecture.svg)

La arquitectura detallada, decisiones técnicas y criterios de evolución están en [`docs/1_architecture.md`](docs/1_architecture.md). La fuente editable del diagrama está en [`docs/diagrams/aula-sama-architecture.mmd`](docs/diagrams/aula-sama-architecture.mmd).

## Stack recomendado

- **Orquestación:** LangGraph.
- **Vector store:** Qdrant con vectores dense + sparse y fusión RRF como baseline.
- **Embeddings:** Voyage AI, modelo configurable; comenzar con `voyage-4` y evaluar una variante mayor si la mejora justifica costo/latencia.
- **Reranking:** Voyage, modelo configurable y fijado por configuración.
- **LLM:** Claude API para generación grounded y tool use controlado por el grafo.
- **Estado conversacional:** `InMemorySaver` en desarrollo; `PostgresSaver` en producción.
- **Persistencia documental:** almacenamiento de originales + registro de fuentes/versiones separado de Qdrant.
- **Observabilidad:** trazas del grafo, retrieval, fuentes utilizadas, abstenciones y evaluaciones offline.

## Principios de diseño

1. El LLM **no es el componente que decide por sí solo** si una respuesta tiene soporte suficiente.
2. No se usa un único score de “confianza” arbitrario; la suficiencia se calibra con un conjunto de evaluación.
3. Las fuentes externas se consultan mediante un nodo/tool explícito y auditable.
4. Qdrant sirve para recuperación; no sustituye un registro de fuentes ni el almacenamiento de los documentos originales.
5. El sistema educativo puede crecer hacia más herramientas, pero un futuro sistema operacional de alertas se implementa como una **capa de eventos independiente**.

## Estructura objetivo del repositorio

```text
.
├── README.md
├── docs/
│   ├── 1_architecture.md
│   └── diagrams/
│       ├── aula-sama-architecture.mmd
│       └── aula-sama-architecture.svg
├── src/
│   └── aula_sama/
│       ├── graph/
│       ├── retrieval/
│       ├── ingestion/
│       ├── tools/
│       ├── prompts/
│       └── models/
├── evals/
├── tests/
└── .env.example
```

## Desarrollo

Requisitos: [uv](https://docs.astral.sh/uv/) y Docker. Todo lo demás (OCR, `ffmpeg`, runtime JS de `yt-dlp`) se instala dentro del entorno con `uv sync`.

```bash
uv sync                      # crea .venv con Python 3.12 y las versiones fijadas en uv.lock
cp .env.example .env         # completar API keys (nunca commitear .env)
docker compose up -d         # Qdrant + PostgreSQL locales
uv run streamlit run src/aula_sama/admin/app.py   # pantalla de administración
uv run streamlit run src/aula_sama/chat/app.py --server.port 8502   # chat + Retos SAMA (demo)
uv run pytest                # tests
```

Ingesta por línea de comandos (útil para cargas en lote):

```bash
uv run aula-sama-ingest corpus/*.pdf --publisher DAGRAN --hazard inundacion
uv run aula-sama-ingest "https://www.youtube.com/watch?v=..." --title "Charla SIATA"
uv run aula-sama-ingest docs/documentos_tecnicos/*.docx --publisher DAGRAN
uv run aula-sama-ingest charlas/*.pptx --publisher EAFIT                    # requiere LibreOffice
uv run aula-sama-ingest piezas/*.pdf --estimate                             # páginas que irían a Claude, sin ingerir
```

Las páginas gráficas de un PDF (afiches, tarjetas, mapas, portadillas con poco texto) se renderizan y se describen con Claude; las de texto siguen por pymupdf4llm/OCR. `--pdf-vision all|off` fuerza todas o ninguna. Un PDF corto (≤ 12 páginas) en formato que no es carta/A4/oficio se trata entero como pieza gráfica.

### Trabajo en varios equipos

El código se sincroniza con git; **los datos no**. Con `docker compose` cada equipo tiene su propio Qdrant, PostgreSQL y `data/storage`. Para compartir el corpus, apuntar `.env` en ambos equipos a los mismos servicios gestionados:

- `QDRANT_URL` / `QDRANT_API_KEY` → Qdrant Cloud.
- `DATABASE_URL` → PostgreSQL gestionado. En uso: Cloud SQL `aula-sama-db` (Postgres 16, `us-east1`, proyecto `aula-sama-workshop`; base y usuario `aula_sama`, `?sslmode=require`), con copias diarias y protección contra borrado. Solo acepta conexiones de las IP autorizadas: si cambias de red, agrega la nueva con `gcloud sql instances patch aula-sama-db --authorized-networks=IP1/32,IP2/32 --project aula-sama-workshop` (la lista se reemplaza completa). Reemplazó a Supabase, que pausaba el proyecto tras una semana sin uso; el registro se reconstruyó el 2026-12-10 desde Qdrant y el bucket.
- `QDRANT_URL` → con `:443` explícito: sin puerto el cliente usa el 6333, que bloquean algunas redes (p. ej. la de la universidad).
- `STORAGE_BACKEND=s3` + `S3_*` → bucket S3-compatible. En uso: Google Cloud Storage `gs://aula-sama-workshop-sources` (`us-east1`, privado), con `S3_ENDPOINT_URL=https://storage.googleapis.com`, `S3_REGION=auto` y una clave HMAC de la cuenta de servicio `aula-sama-storage`, que solo tiene acceso a ese bucket. Supabase Storage (gratis) no alcanza: 1 GB en total y 50 MB por archivo.

Retomar en otro equipo con el corpus en la nube (no hace falta Docker ni `data/`):

```bash
git clone git@github.com:SAMA-AI-EAFIT/aula-sama.git && cd aula-sama
# copiar el .env (con QDRANT_*, DATABASE_URL, STORAGE_BACKEND=s3 y S3_*) a la raíz
uv sync
uv run aula-sama-ingest ruta/a/archivos/* --publisher DAGRAN   # escribe directo en la nube
```

Para pasar a la nube lo ya ingerido sin reingestar: con los contenedores locales encendidos y `.env` apuntando a la nube, `uv run aula-sama-migrate` (simulación) y luego `uv run aula-sama-migrate --apply`. Copia las tablas del registro (el destino debe estar vacío), los archivos de `data/storage` y los puntos de Qdrant con sus vectores.

### Pipeline de ingesta

`src/aula_sama/ingestion/`: registro de fuente → snapshot del original → parse (PDF con `pymupdf4llm` y OCR automático en páginas sin texto, salvo las páginas gráficas (poco texto y mucha imagen o dibujo, que no sean un escaneo de prosa), que se renderizan y se describen con Claude (visión); PowerPoint se imprime a PDF con LibreOffice y cada diapositiva se describe con Claude; Word con `python-docx` en orden de lectura —subtítulos, listas, tablas, cambios con control aceptados— y sus figuras descritas con Claude (visión) en su posición; YouTube con sus subtítulos o, si no tiene, audio vía `yt-dlp` transcrito con OpenAI `gpt-transcribe` en ventanas cortadas en silencios para conservar timestamps; archivos de audio/video igual; imágenes e infografías convertidas a Markdown con Claude (visión), en orden de lectura y con descripción de mapas/colores; un zip crea una fuente por carpeta; web con `trafilatura`) → chunking estructural (~650 tokens, respetando encabezados y conservando página o timestamps) → embeddings Voyage (`input_type="document"`) + BM25 sparse (`fastembed`) → upsert en Qdrant con IDs deterministas. Reingestar un original idéntico no hace nada; uno modificado crea una versión nueva y reemplaza sus chunks.

### Flujo de respuesta (chat)

`src/aula_sama/graph/` (LangGraph): `classify_request` (Claude, salida estructurada: clase + consulta autocontenida que resuelve el contexto conversacional) → `retrieve_hybrid` (dense + BM25, RRF, 25 candidatos) → `rerank` (Voyage, top 6) → `assess_evidence` (gate determinista sobre el score del reranker; umbrales provisionales en `.env`) → `generate_answer` (Claude con bloques `search_result`: las citas las produce la API y se validan contra la evidencia entregada) → `attach_citations`. Saludos y preguntas aclaratoras (una sola, cuando sin ese dato no hay respuesta útil) las responde el clasificador. Emergencias, consultas de estado actual, temas fuera de alcance y evidencia insuficiente van a `escalate` con mensajes fijos. La persona (guardiana virtual de Aula SAMA), la voz y los límites siguen `docs/structure/Aula_SAMA_reporte_diseno_y_fuentes.pdf` y están en `src/aula_sama/prompts/`. La memoria conversacional es `InMemorySaver` (se pierde al reiniciar).

En el chat, la guardiana tiene cara y voz (`src/aula_sama/chat/persona.py`): cuatro expresiones (neutral, explicando, pensando, seria) elegidas según la ruta de la respuesta, y un botón «Escuchar» con texto a voz de OpenAI (`TTS_MODEL`, `TTS_VOICE`; acepta el ID `voice_...` de una voz personalizada). Las ilustraciones de `src/aula_sama/chat/assets/avatar/` son provisionales: para reemplazarlas basta con dejar `neutral.png`, `explicando.png`, `pensando.png` y `seria.png` en esa carpeta.

### Retos SAMA (trivias)

La página «Retos SAMA» del chat (`src/aula_sama/chat/retos.py`) arma trivias por niveles (Explorador, Investigador, Experto) a partir de los Word de `docs/trivias/` (`TRIVIA_DIR`). Las preguntas, opciones, respuestas y aprendizajes salen tal cual de los documentos revisados: no pasan por el RAG ni por Claude, así que funciona sin API keys. Para agregar un reto basta con dejar otro `.docx` con la misma estructura (`Misión:`, `Nivel N:`, preguntas numeradas, `¡Respuesta! La B. …`, `💡 APRENDIZAJE SAMA - NIVEL N:`); el formato que se reconoce está documentado en `src/aula_sama/trivia.py`. Si un documento no se puede leer, la página lo indica en la barra lateral.

### Evaluación

`evals/cases.jsonl` tiene 61 casos: 39 preguntas con respuesta en el material (escritas a partir de 22 fuentes, 3 de ellas de seguimiento) y 22 de comportamiento (sin material, estado actual, emergencias, saludos, aclaración, fuera de tema e intentos de saltarse las reglas). `PYTHONPATH=src uv run python evals/run.py` los corre contra el sistema real (Claude, Voyage y Qdrant; unos 3 minutos) y guarda en `evals/runs/<fecha-hora>/` la traza completa de cada caso y un `summary.md`. Las métricas automáticas señalan qué leer; la revisión final es manual.

### Despliegue

El chat corre en la VM `aula-sama-vm` de Google Cloud (proyecto `aula-sama-workshop`, zona `us-east1-b`, IP estática `aula-sama-ip` = `104.196.34.76`, dominio `aulasama.thelabsoft.com` con un registro A a esa IP; puertos 80 y 443 abiertos por las reglas `allow-aula-sama-80` y `allow-aula-sama-443`). La app es el servicio de systemd `aula-sama` (`deploy/aula-sama.service`), que escucha solo en `127.0.0.1:8502`; delante está **Caddy** (`deploy/Caddyfile`, instalado en `/etc/caddy/Caddyfile`), que sirve el chat por HTTPS con un certificado de Let's Encrypt que obtiene y renueva solo, redirige HTTP a HTTPS y manda a quien entre por la IP al dominio. Ambos servicios arrancan con la máquina y se reinician solos si se caen. Para cambiar la configuración de Caddy: editar `deploy/Caddyfile`, copiarlo a `/etc/caddy/Caddyfile` y correr `sudo systemctl reload caddy`; su log está en `/var/log/caddy/aulasama.log`. El puerto 80 debe seguir abierto: Let's Encrypt lo usa para renovar el certificado. El código está en `~/aula-sama` (rama `main`) y el log en `~/streamlit.log`.

```bash
gcloud compute instances start aula-sama-vm --zone us-east1-b --project aula-sama-workshop   # encender
gcloud compute ssh aula-sama-vm --zone us-east1-b --project aula-sama-workshop --tunnel-through-iap   # entrar (IAP: funciona aunque la red bloquee el 22)
cd ~/aula-sama && git pull && sudo systemctl restart aula-sama                               # actualizar
sudo systemctl status aula-sama; tail -f ~/streamlit.log                                     # revisar
gcloud compute instances stop aula-sama-vm --zone us-east1-b --project aula-sama-workshop    # apagar
```

El servicio está habilitado para arrancar con la máquina y se verificó que se recupera solo si el proceso se cae y que arranca solo al encender la VM (responde en unos 30 s; probado el 2026-11-28). El chat queda en **https://aulasama.thelabsoft.com** (usa solo los puertos 80 y 443, que pasan por firewalls como el de la universidad, donde están bloqueados el 8502 y el 22); la IP está reservada en el proyecto, así que no cambia al apagar y encender la VM, y se conserva aunque se borre la VM (para dársela a una nueva: `gcloud compute instances create ... --address aula-sama-ip`). Mientras esté reservada tiene un costo pequeño por hora; si ya no se necesita, liberarla con `gcloud compute addresses delete aula-sama-ip --region us-east1 --project aula-sama-workshop`. Tras encenderla, comprobar con `curl https://aulasama.thelabsoft.com/_stcore/health` (debe responder `ok`); si no, entrar por SSH y correr `sudo systemctl status aula-sama caddy`. Si se cambia la IP de la VM, hay que actualizar el registro A del dominio y la redirección por IP del `Caddyfile`. Si cambian las dependencias, correr `uv sync` en la VM antes de reiniciar el servicio.

### Presentación e informe

- `docs/presentation/aula-sama/`: presentación de avance para el equipo SAMA–DAGRAN (reveal.js + Manim Slides). Cómo renderizar las animaciones y armarla: su `README.md`. Manim va en un `.venv` propio dentro de esa carpeta, **no** en el entorno de la app.
- `docs/informe/`: informe técnico en LaTeX (arquitectura y evaluación). Las cifras se regeneran desde una corrida con `uv run python docs/informe/generar_datos.py evals/runs/<corrida>` y se compila con `latexmk -pdf informe.tex`.

## Estado

*Actualizado el 27 de noviembre de 2026.*

**Funciona:** ingesta de PDF, Word, PowerPoint, imágenes, zip, YouTube, audio, video y web; pantalla de administración; chat con citas, avatar y voz; Retos SAMA; datos en la nube (Qdrant Cloud, PostgreSQL en Cloud SQL y originales en Google Cloud Storage); despliegue en Google Cloud como servicio. Corpus: 60 fuentes y 528 fragmentos. Pruebas automáticas: 85, todas en verde.

**Última evaluación** (`evals/runs/20261127-165228`, no versionada): 61/61 casos por la ruta esperada; las 39 preguntas con material citan la fuente esperada; mediana de 11 s por respuesta con fuentes. Se corrigió la revisión automática, que borraba frases correctas con años del título de la fuente (pasó de 4 respuestas recortadas a 0).

**Hallazgos abiertos:**
- El umbral de evidencia (0,75) deja pasar «¿qué hacer durante un terremoto?» (0,80); la respuesta es segura porque aclara que el material no cubre sismos. Recalibrar con preguntas reales.
- En 3 de 39 respuestas se cuela el «tú» de los textos fuente en vez del «usted».
- Pedir el teléfono del DAGRAN para reportar una grieta se clasifica como emergencia (responde con el 123).
- Cerca del umbral, un mismo caso puede cambiar de ruta entre corridas, porque el clasificador reescribe la consulta distinto cada vez.

**Siguiente:**
- Presentar el avance al equipo SAMA–DAGRAN (presentación e informe listos) y llevar las decisiones pendientes: textos de emergencia, líneas de ayuda para crisis, fuentes para los temas sin cubrir, identidad y voz de la guardiana, «tú» o «usted» en las citas y política de datos.
- Ampliar la evaluación a unas 100 preguntas con preguntas reales de la comunidad y fijar el umbral con esos datos.
- Vigencia de las fuentes en la búsqueda y memoria de conversación persistente (hoy se pierde al reiniciar).
