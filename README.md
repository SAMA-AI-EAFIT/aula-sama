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
```

### Trabajo en varios equipos

El código se sincroniza con git; **los datos no**. Con `docker compose` cada equipo tiene su propio Qdrant, PostgreSQL y `data/storage`. Para compartir el corpus, apuntar `.env` en ambos equipos a los mismos servicios gestionados:

- `QDRANT_URL` / `QDRANT_API_KEY` → Qdrant Cloud.
- `DATABASE_URL` → PostgreSQL gestionado (p. ej. Supabase o Neon).
- `STORAGE_BACKEND=s3` + `S3_*` → bucket S3-compatible (p. ej. Supabase Storage o Cloudflare R2).

Retomar en otro equipo con el corpus en la nube (no hace falta Docker ni `data/`):

```bash
git clone git@github.com:SAMA-AI-EAFIT/aula-sama.git && cd aula-sama
# copiar el .env (con QDRANT_*, DATABASE_URL, STORAGE_BACKEND=s3 y S3_*) a la raíz
uv sync
uv run aula-sama-ingest ruta/a/archivos/* --publisher DAGRAN   # escribe directo en la nube
```

Para pasar a la nube lo ya ingerido sin reingestar: con los contenedores locales encendidos y `.env` apuntando a la nube, `uv run aula-sama-migrate` (simulación) y luego `uv run aula-sama-migrate --apply`. Copia las tablas del registro (el destino debe estar vacío), los archivos de `data/storage` y los puntos de Qdrant con sus vectores.

### Pipeline de ingesta

`src/aula_sama/ingestion/`: registro de fuente → snapshot del original → parse (PDF con `pymupdf4llm` y OCR automático en páginas sin texto; Word con `python-docx` en orden de lectura —subtítulos, listas, tablas, cambios con control aceptados— y sus figuras descritas con Claude (visión) en su posición; YouTube con sus subtítulos o, si no tiene, audio vía `yt-dlp` transcrito con OpenAI `gpt-transcribe` en ventanas cortadas en silencios para conservar timestamps; archivos de audio/video igual; imágenes e infografías convertidas a Markdown con Claude (visión), en orden de lectura y con descripción de mapas/colores; un zip crea una fuente por carpeta; web con `trafilatura`) → chunking estructural (~650 tokens, respetando encabezados y conservando página o timestamps) → embeddings Voyage (`input_type="document"`) + BM25 sparse (`fastembed`) → upsert en Qdrant con IDs deterministas. Reingestar un original idéntico no hace nada; uno modificado crea una versión nueva y reemplaza sus chunks.

### Flujo de respuesta (chat)

`src/aula_sama/graph/` (LangGraph): `classify_request` (Claude, salida estructurada: clase + consulta autocontenida que resuelve el contexto conversacional) → `retrieve_hybrid` (dense + BM25, RRF, 25 candidatos) → `rerank` (Voyage, top 6) → `assess_evidence` (gate determinista sobre el score del reranker; umbrales provisionales en `.env`) → `generate_answer` (Claude con bloques `search_result`: las citas las produce la API y se validan contra la evidencia entregada) → `attach_citations`. Saludos y preguntas aclaratoras (una sola, cuando sin ese dato no hay respuesta útil) las responde el clasificador. Emergencias, consultas de estado actual, temas fuera de alcance y evidencia insuficiente van a `escalate` con mensajes fijos. La persona (guardiana virtual de Aula SAMA), la voz y los límites siguen `docs/structure/Aula_SAMA_reporte_diseno_y_fuentes.pdf` y están en `src/aula_sama/prompts/`. La memoria conversacional es `InMemorySaver` (se pierde al reiniciar).

En el chat, la guardiana tiene cara y voz (`src/aula_sama/chat/persona.py`): cuatro expresiones (neutral, explicando, pensando, seria) elegidas según la ruta de la respuesta, y un botón «Escuchar» con texto a voz de OpenAI (`TTS_MODEL`, `TTS_VOICE`; acepta el ID `voice_...` de una voz personalizada). Las ilustraciones de `src/aula_sama/chat/assets/avatar/` son provisionales: para reemplazarlas basta con dejar `neutral.png`, `explicando.png`, `pensando.png` y `seria.png` en esa carpeta.

### Retos SAMA (trivias)

La página «Retos SAMA» del chat (`src/aula_sama/chat/retos.py`) arma trivias por niveles (Explorador, Investigador, Experto) a partir de los Word de `docs/trivias/` (`TRIVIA_DIR`). Las preguntas, opciones, respuestas y aprendizajes salen tal cual de los documentos revisados: no pasan por el RAG ni por Claude, así que funciona sin API keys. Para agregar un reto basta con dejar otro `.docx` con la misma estructura (`Misión:`, `Nivel N:`, preguntas numeradas, `¡Respuesta! La B. …`, `💡 APRENDIZAJE SAMA - NIVEL N:`); el formato que se reconoce está documentado en `src/aula_sama/trivia.py`. Si un documento no se puede leer, la página lo indica en la barra lateral.

## Estado

Pipeline de ingesta y pantalla de administración implementados. Antes de fijar umbrales y modelos definitivos se debe construir un pequeño conjunto de evaluación con preguntas reales de la comunidad y documentos oficiales del corpus inicial.
