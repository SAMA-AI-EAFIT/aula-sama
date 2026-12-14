# Aula SAMA: hoja de ruta hacia producción

27 de noviembre de 2026 · Borrador para discutir con el equipo SAMA–DAGRAN y el equipo de Java

## Resumen

Aula SAMA funciona hoy como piloto: responde con el material de SAMA, cita sus fuentes y pasó una evaluación de 61 casos. La interfaz definitiva **no** será el chat de Streamlit, sino una aplicación en **Java**. Por eso el siguiente paso es convertir el motor en Python en un **servicio con una API HTTP** estable, que la aplicación en Java consuma.

- **Taller del lunes 30 de noviembre:** se usa el piloto actual de `main` tal como está. No se cambia nada antes del taller.
- **El trabajo de la API va en una rama aparte** (`feat/api`), para no tocar el piloto que se muestra.
- Lo que más condiciona la salida a producción no es técnico: son las **decisiones pendientes del equipo SAMA** (textos de emergencia, política de datos y fuentes con dueño y vigencia).

## Dónde estamos

| Ya funciona | Falta para producción |
| --- | --- |
| Búsqueda híbrida, reordenador y umbral de evidencia | Una API que pueda usar otra aplicación (hoy todo pasa por Streamlit) |
| Citas validadas contra la evidencia | Memoria de conversación persistente (hoy se pierde al reiniciar) |
| Protecciones que no dependen del modelo (emergencias, fallas, revisión de respuestas) | HTTPS, dominio y manejo de secretos fuera del `.env` |
| Datos en servicios gestionados (Qdrant Cloud, Cloud SQL y Google Cloud Storage) | Monitoreo, alertas y presupuesto de API |
| Evaluación de 61 casos con trazas | Despliegue automático con pruebas y evaluación como requisito |
| 85 pruebas automáticas | Datos de uso real (requiere la política de datos) |

## Arquitectura objetivo

```mermaid
flowchart LR
    U[Personas] --> J[Aplicación Java<br/>interfaz y su backend]
    J -- "HTTPS + clave de API" --> A[API Aula SAMA<br/>FastAPI en Cloud Run]
    A --> G[Grafo RAG<br/>el mismo de hoy]
    G --> Q[(Qdrant Cloud)]
    A --> P[(Cloud SQL<br/>PostgreSQL)]
    A --> S[(Google Cloud Storage<br/>archivos originales)]
    G --> M[Modelos por API<br/>Claude · Voyage · OpenAI]
    ADM[Administración<br/>Streamlit interno o Java] -- "clave de administración" --> A
```

- **La API envuelve lo que ya existe:** el grafo de LangGraph, la voz, los Retos SAMA y la ingesta. Streamlit deja de ser la interfaz pública; puede quedar como herramienta interna mientras la aplicación en Java no tenga su propia pantalla de administración.
- **La aplicación Java llama a la API desde su backend**, no desde el navegador. Así la clave de API nunca llega a quien usa la aplicación, y la API no necesita manejar cuentas de usuarios finales.
- **Cloud Run** en vez de la VM actual: HTTPS incluido, reinicio automático, despliegues sin caída y costo cero cuando no hay tráfico. La VM se puede borrar cuando la API esté en Cloud Run.

## Contrato de la API v1 (borrador)

FastAPI publica la especificación **OpenAPI** automáticamente en `/openapi.json`. El equipo de Java puede generar su cliente con `openapi-generator` en vez de escribirlo a mano. Todas las rutas van bajo `/v1`; los cambios incompatibles irán en `/v2`.

### Chat

| Método y ruta | Qué hace |
| --- | --- |
| `POST /v1/conversations` | Crea una conversación. Devuelve `conversation_id`. |
| `POST /v1/conversations/{id}/messages` | Envía una pregunta y devuelve la respuesta completa (ver abajo). |
| `POST /v1/conversations/{id}/messages` con `Accept: text/event-stream` | Igual, pero va enviando el texto mientras se genera (eventos `token`, luego `final`). |
| `GET /v1/conversations/{id}` | Historial de la conversación. |
| `POST /v1/messages/{message_id}/feedback` | Valoración de una respuesta (útil / no útil y comentario opcional). |
| `POST /v1/speech` | Texto a voz de una respuesta. Devuelve `audio/mpeg`. |

Respuesta de un mensaje:

```json
{
  "message_id": "msg_01J...",
  "route": "answer",
  "answer": "Una avenida torrencial es una creciente muy rápida…[1]",
  "citations": [
    {"n": 1, "label": "Aula SAMA – Contenido ampliado: crecientes súbitas…", "url": "https://…", "source_type": "docx", "locator": "Avenidas torrenciales"}
  ],
  "expression": "explicando",
  "is_emergency": false
}
```

- `route` es uno de: `answer`, `insufficient_evidence`, `emergency`, `current_status`, `conversational`, `needs_clarification`, `out_of_scope`, `too_long`, `service_unavailable`. La aplicación Java puede mostrar cada caso de forma distinta; por ejemplo, destacar visualmente el mensaje de emergencia cuando `is_emergency` es verdadero.
- `answer` viene en Markdown con las marcas `[n]` al final de cada línea; `citations` dice a qué fuente lleva cada número.
- `expression` es la cara de la guardiana que corresponde a la respuesta (`neutral`, `explicando`, `pensando` o `seria`).
- **Si Claude o Voyage fallan, la API responde igual con HTTP 200**, `route: "service_unavailable"` y el mensaje con la línea 123 y los canales oficiales. La persona nunca debe quedarse sin esa información por un error técnico.

### Retos SAMA

| Método y ruta | Qué hace |
| --- | --- |
| `GET /v1/retos` | Lista de retos disponibles. |
| `GET /v1/retos/{slug}` | Un reto completo: niveles, preguntas, opciones, respuestas correctas y aprendizajes. |

### Administración (clave aparte)

| Método y ruta | Qué hace |
| --- | --- |
| `GET /v1/admin/sources` | Fuentes indexadas, con versión y estado. |
| `POST /v1/admin/sources` | Sube un archivo (multipart) o registra un enlace (YouTube o web). La ingesta tarda, así que devuelve un `job_id`. |
| `GET /v1/admin/jobs/{job_id}` | Estado de una ingesta: pendiente, en proceso, lista o fallida. |
| `DELETE /v1/admin/sources/{source_id}` | Borra una fuente y sus fragmentos. |
| `GET /v1/admin/search?q=…` | Prueba la búsqueda sin generar respuesta, para verificar lo indexado. |

### Reglas comunes

- **Autenticación:** encabezado `X-API-Key`. Una clave por aplicación cliente y otra distinta para administración.
- **Límites de uso** en el servidor (hoy dependen de la sesión de Streamlit): 1.000 caracteres por mensaje, 30 turnos por conversación y un máximo de mensajes por minuto por conversación y por clave. Al superarlos, HTTP 429.
- **Salud:** `GET /healthz` (el proceso está vivo) y `GET /readyz` (puede llegar a Qdrant y a la base de datos).
- **Errores** con un formato único: `{"error": {"code": "...", "message": "..."}}`.

## Fases

Las duraciones son estimaciones gruesas para una persona; se ajustan cuando el equipo de Java confirme lo que necesita.

### Fase 0 · Taller (lunes 30 de noviembre)

- Se presenta con el piloto actual (`main`), la presentación y el informe técnico.
- Se recogen en el taller las decisiones del equipo SAMA y las respuestas a las preguntas abiertas de este documento.
- Al encender la VM, verificar que la app arrancó sola (`curl https://aulasama.thelabsoft.com/_stcore/health`).

### Fase 1 · API v1 (rama `feat/api`, unas 2 semanas)

- Capa FastAPI sobre el grafo, la voz, los Retos SAMA y la ingesta, con el contrato de arriba.
- Memoria de conversación persistente en PostgreSQL (el checkpointer de LangGraph para Postgres), en vez de `InMemorySaver`.
- Claves de API, límites de uso en el servidor y respuesta de emergencia ante fallas.
- Respuesta en streaming (SSE) además de la respuesta completa.
- Ingesta en segundo plano con estado consultable.
- Pruebas de la API y la misma evaluación de 61 casos corriendo contra la API.
- Imagen de Docker.
- **Hito:** el equipo de Java integra contra un entorno de pruebas con la especificación OpenAPI.

### Fase 2 · Infraestructura y operación (1 a 2 semanas, en paralelo al final de la fase 1)

- Cloud Run con dominio y HTTPS; entornos separados de **pruebas** y **producción**.
- Secretos en Secret Manager y cuenta de servicio con permisos mínimos.
- Integración continua: pruebas en cada cambio; la evaluación como requisito antes de desplegar a producción.
- Monitoreo: chequeos de disponibilidad, alertas de errores y alertas de presupuesto en Anthropic, Voyage y OpenAI.
- Registros estructurados con latencia, ruta y costo por respuesta, **sin el texto de las personas** hasta que exista la política de datos.
- Retirar la VM cuando la API esté en Cloud Run.

### Fase 3 · Piloto cerrado con usuarios reales (4 a 6 semanas)

- Con un grupo acotado, por ejemplo Guardianes SAMA o algunos municipios.
- Con la política de datos aprobada: registrar preguntas y valoraciones.
- Revisión semanal de una muestra de respuestas.
- Ampliar la evaluación a unas 100 preguntas, con preguntas reales, y fijar el umbral de evidencia con esos datos.
- Resolver los hallazgos abiertos: el «tú» que se cuela de las fuentes, el umbral cerca de 0,75 y qué hacer cuando piden un teléfono para reportar.

### Fase 4 · Salida pública

- Gobierno del contenido: cada fuente con dueño, fecha de revisión y vigencia, y una revisión antes de publicar material nuevo.
- Optimización de costo y latencia: medir el costo por conversación, evaluar un modelo más pequeño para algunos pasos y guardar en caché las preguntas repetidas.
- Prueba de carga según el tráfico esperado.
- Si se decide: otros canales sobre la misma API, como WhatsApp.

## Lo que depende del equipo SAMA

| Decisión | Necesaria para |
| --- | --- |
| Textos autorizados de emergencia y canales de remisión | Fase 3 (no se abre a usuarios reales con textos provisionales) |
| Política de datos (qué se registra, por cuánto tiempo, con qué consentimiento) | Fase 3 |
| Fuentes para los temas sin cubrir, con dueño, fecha de revisión y vigencia | Fase 4 |
| Líneas de ayuda para crisis que no son de riesgo | Fase 3 |
| Nombre, imagen y voz definitivos de la guardiana | Fase 4 |
| «Tú» o «usted» en las citas del material | Fase 3 |

## Preguntas abiertas para el equipo de Java

1. ¿La aplicación llamará a la API desde su backend (recomendado) o directamente desde el navegador o el móvil?
2. ¿Necesitan el texto en streaming, o les basta la respuesta completa?
3. ¿La administración de fuentes la hará la aplicación en Java, o se mantiene una herramienta interna?
4. ¿Las personas usarán la aplicación sin cuenta, o habrá usuarios identificados? Cambia cómo se agrupan las conversaciones y los límites de uso.
5. ¿Dónde se hospeda la aplicación en Java? Si también está en Google Cloud, la API puede quedar en una red privada.
6. ¿Cómo mostrarán las citas y el Markdown? Podemos entregar también una versión en texto plano.
7. ¿Necesitan la voz de la guardiana desde el inicio?

## Riesgos

- **Textos de emergencia provisionales:** es el error más grave posible en este dominio. Bloquea la fase 3.
- **El contrato cambia tarde:** si el equipo de Java integra antes de cerrar el contrato, cada cambio cuesta en los dos lados. Mitigación: revisar este borrador con ellos antes de empezar la fase 1 y versionar la API desde el inicio.
- **Costo de las API sin techo:** cada respuesta usa Claude Opus. Mitigación: alertas de presupuesto desde la fase 2 y medición del costo por conversación.
- **Material que se desactualiza:** sin dueño ni vigencia, el corpus envejece en silencio.
- **Material con instrucciones escondidas:** un documento ingerido podría intentar dirigir las respuestas. Mitigación: revisión antes de publicar material nuevo.
