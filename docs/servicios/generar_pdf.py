# Genera servicios_aula_sama.pdf:
#   uv run --no-project --with reportlab python docs/servicios/generar_pdf.py docs/servicios/servicios_aula_sama.pdf
import sys
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = sys.argv[1]
ACCENT = colors.HexColor("#0F4C5C")
LIGHT = colors.HexColor("#E8F1F2")
GRID = colors.HexColor("#B8C7CA")
CLOUD = colors.HexColor("#FCE9D9")
LOCAL = colors.HexColor("#DFF0DC")
MOVE = colors.HexColor("#DDE7F7")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=20, textColor=ACCENT, alignment=TA_LEFT, spaceAfter=4)
SUB = ParagraphStyle("SUB", parent=ss["Normal"], fontSize=10, textColor=colors.HexColor("#555555"), spaceAfter=14)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=14, textColor=ACCENT, spaceBefore=14, spaceAfter=6)
H3 = ParagraphStyle("H3", parent=ss["Heading3"], fontName="Helvetica-Bold", fontSize=11, textColor=ACCENT, spaceBefore=8, spaceAfter=4)
BODY = ParagraphStyle("BODY", parent=ss["Normal"], fontSize=9.5, leading=13, spaceAfter=6)
CELL = ParagraphStyle("CELL", parent=ss["Normal"], fontSize=8.3, leading=10.5)
HEAD = ParagraphStyle("HEAD", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
FLOW = ParagraphStyle("FLOW", parent=BODY, fontName="Courier", fontSize=8.3, leading=11, backColor=LIGHT, borderPadding=6, spaceBefore=4, spaceAfter=10)
BULLET = ParagraphStyle("BULLET", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=3)

STATUS = {"Nube": CLOUD, "Local": LOCAL, "Movible": MOVE}
LABEL = {"Nube": "Nube (se mantiene)", "Local": "Ya es local", "Movible": "<b>Puede pasar a local</b>"}


def table(header, rows, widths, status_col=None):
    data = [[Paragraph(h, HEAD) for h in header]]
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for r, row in enumerate(rows, start=1):
        cells = []
        for c, v in enumerate(row):
            if status_col is not None and c == status_col:
                style.append(("BACKGROUND", (c, r), (c, r), STATUS[v]))
                v = LABEL[v]
            cells.append(Paragraph(v, CELL))
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle(style))
    return t


def bullets(items):
    return [Paragraph(i, BULLET, bulletText="•") for i in items]


W = [3.6 * cm, 3.9 * cm, 6.4 * cm, 3.0 * cm]
H = ["Etapa", "Servicio / modelo", "Qué hace", "Ubicación"]

story = [
    Paragraph("Aula SAMA — Servicios del sistema", H1),
    Paragraph("Inventario de servicios de la ingesta y del RAG, y qué puede pasar a un servidor local · 16 de diciembre de 2026", SUB),
    Paragraph("Resumen", H2),
    Paragraph(
        "Aula SAMA tiene dos partes: la <b>ingesta</b>, que convierte los documentos, presentaciones, imágenes y videos "
        "en fragmentos indexados, y el <b>RAG</b> (el chat), que responde preguntas citando esos fragmentos. "
        "Los modelos de IA se usan como servicios en la nube (Anthropic, Voyage AI y OpenAI) y se mantienen así. "
        "Las tres bases de datos (Qdrant, Postgres y el almacén de archivos) y el servidor del chat "
        "<b>pueden pasar a un servidor local sin cambiar el código</b>: solo cambia la configuración (.env).", BODY),
    Spacer(1, 4),
    table(
        ["Indicador", "Valor actual"],
        [
            ["Fragmentos indexados (Qdrant)", "10.395"],
            ["Fuentes registradas (Postgres)", "211 — 94 PDF, 56 Word, 30 videos, 25 carpetas de imágenes, 5 presentaciones, 1 YouTube"],
            ["Archivos almacenados (GCS)", "2,35 GB en 428 objetos (originales, texto extraído y transcripciones)"],
        ],
        [5.2 * cm, 11.7 * cm],
    ),
    Spacer(1, 6),
    table(
        ["Color", "Significado"],
        [["Local", "El componente ya corre en la máquina, sin servicio externo."],
         ["Nube", "Servicio de IA en la nube; se mantiene en la nube."],
         ["Movible", "Hoy está en la nube; puede pasar al servidor local."]],
        [4.2 * cm, 12.7 * cm], status_col=0,
    ),

    Paragraph("1. Ingesta", H2),
    Paragraph("Se ejecuta por lotes desde la línea de comandos o desde la app de administración, cada vez que llega material nuevo. "
              "Un archivo que no cambió (mismo hash) se salta sin costo.", BODY),
    Paragraph("1. archivo → extracción de texto / OCR / conversión (local)<br/>"
              "2. imágenes y diapositivas → descripción (Claude) · audio → transcripción (OpenAI)<br/>"
              "3. texto → fragmentos → embeddings (Voyage + BM25)<br/>"
              "4. fragmentos → Qdrant · original y texto → almacén de archivos · registro → Postgres", FLOW),
    table(H, [
        ["Extracción de texto", "pymupdf4llm, python-docx", "Convierte PDF y Word a texto estructurado (Markdown) con páginas y encabezados.", "Local"],
        ["OCR", "RapidOCR", "Lee el texto de PDF escaneados.", "Local"],
        ["Conversión", "LibreOffice (headless)", "Convierte PowerPoint a PDF y figuras EMF/WMF a PNG.", "Local"],
        ["Descripción visual", "Anthropic Claude (claude-opus-5-5)", "Describe en texto mapas, pósters, diagramas, diapositivas e imágenes, para que se puedan buscar.", "Nube"],
        ["Transcripción", "OpenAI (gpt-transcribe)", "Transcribe el audio de videos y reels.", "Nube"],
        ["Embeddings densos", "Voyage AI (voyage-4, 1024 dim.)", "Vector de significado de cada fragmento.", "Nube"],
        ["Embeddings dispersos", "fastembed (Qdrant/bm25, español)", "Vector de palabras clave de cada fragmento.", "Local"],
        ["Índice vectorial", "Qdrant Cloud (AWS us-east-2)", "Guarda los fragmentos, sus dos vectores y metadatos.", "Movible"],
        ["Almacén de archivos", "Google Cloud Storage (us-east1)", "Guarda el original, el texto extraído y las transcripciones de cada versión.", "Movible"],
        ["Registro de fuentes", "Cloud SQL, Postgres 16 (us-east1)", "Metadatos, versiones y hashes de cada fuente; evita reprocesar lo que no cambió.", "Movible"],
        ["Administración", "App Streamlit (admin)", "Interfaz para subir y gestionar fuentes.", "Local"],
    ], W, status_col=3),

    Paragraph("2. RAG (chat)", H2),
    Paragraph("Corre en línea con cada pregunta. El flujo está orquestado con LangGraph. "
              "<b>El chat solo consulta Qdrant</b>; el almacén de archivos y Postgres no intervienen al responder.", BODY),
    Paragraph("1. pregunta → clasificación (Claude)<br/>"
              "2. búsqueda híbrida en Qdrant: Voyage 30 + BM25 30 → fusión RRF → 25 candidatos<br/>"
              "3. reranking (Voyage rerank-3) → 6 mejores → filtro de evidencia<br/>"
              "4. respuesta con citas (Claude) → verificación", FLOW),
    table(H, [
        ["Interfaz y servidor", "Streamlit + Caddy (HTTPS) en VM GCP e2-standard-2", "Sirve el chat en aulasama.thelabsoft.com.", "Movible"],
        ["Orquestación", "LangGraph", "Encadena clasificación, búsqueda, reranking, evaluación de evidencia, respuesta y verificación.", "Local"],
        ["Clasificación", "Anthropic Claude (claude-opus-5-5)", "Decide si la pregunta es educativa, conversacional, de emergencia o fuera de alcance.", "Nube"],
        ["Embedding de la pregunta", "Voyage AI (voyage-4)", "Vector de significado de la pregunta.", "Nube"],
        ["BM25 de la pregunta", "fastembed (Qdrant/bm25)", "Vector de palabras clave de la pregunta.", "Local"],
        ["Búsqueda híbrida", "Qdrant", "Combina búsqueda semántica y por palabras clave (RRF).", "Movible"],
        ["Reranking", "Voyage AI (rerank-3)", "Reordena los 25 candidatos y deja los 6 más relevantes.", "Nube"],
        ["Filtro de evidencia", "Código propio", "Solo responde si el mejor fragmento puntúa ≥ 0,75 y cada fragmento usado ≥ 0,5 (provisionales).", "Local"],
        ["Generación", "Anthropic Claude (claude-opus-5-5)", "Redacta la respuesta citando los fragmentos.", "Nube"],
        ["Voz (opcional)", "OpenAI (gpt-4o-mini-tts)", "Lee la respuesta en voz alta.", "Nube"],
    ], W, status_col=3),
]

story += [PageBreak(),
    Paragraph("3. Paso a servidor local (bases de datos)", H2),
    Paragraph("El código ya soporta las tres bases en local; el repositorio incluye un docker-compose.yml con Qdrant y Postgres. "
              "Se cambian QDRANT_URL, DATABASE_URL y STORAGE_BACKEND / STORAGE_LOCAL_DIR en el .env; las claves de las APIs no cambian. "
              "Esfuerzo estimado: medio día, sin interrupción del chat.", BODY),
    table(["Componente", "Hoy", "En el servidor local", "Cómo se migra"], [
        ["Índice vectorial", "Qdrant Cloud", "Qdrant en Docker", "Snapshot de la colección y restauración. Se conservan los embeddings: no hay que volver a pagar Voyage."],
        ["Registro de fuentes", "Cloud SQL (Postgres 16)", "Postgres en Docker", "pg_dump y pg_restore."],
        ["Almacén de archivos", "Google Cloud Storage", "Carpeta en disco (o MinIO, compatible con S3)", "gcloud storage rsync (≈ 2,35 GB)."],
        ["Servidor del chat", "VM en GCP + Caddy", "Mismo servicio systemd y Caddy (carpeta deploy/)", "git clone y copia del .env."],
    ], [3.3 * cm, 3.4 * cm, 4.2 * cm, 6.0 * cm]),
    KeepTogether([
        Paragraph("Requisitos del servidor", H3),
        *bullets([
            "<b>Salida a internet por HTTPS</b> hacia Anthropic, Voyage AI y OpenAI: cada pregunta del chat llama a Voyage y a Claude.",
            "<b>Acceso al chat:</b> si lo usan personas fuera de EAFIT, IP o dominio público con puertos 80 y 443 abiertos (certificado HTTPS automático con Caddy). Si es solo interno, basta la red local.",
            "<b>Recursos:</b> unos 4 GB de RAM y 20 GB de disco para el volumen actual; Docker; LibreOffice si el servidor hará ingestas.",
            "<b>Respaldos:</b> programar copias de los volúmenes de Qdrant y Postgres y de la carpeta de archivos (hoy GCP hace el respaldo diario de la base).",
        ]),
    ]),
    KeepTogether([
        Paragraph("Qué cambia", H3),
        *bullets([
            "<b>Ventajas:</b> desaparece el costo de Cloud SQL, GCS y la VM; los datos almacenados quedan en EAFIT; no aplica el límite del plan de Qdrant Cloud.",
            "<b>Responsabilidades nuevas:</b> disponibilidad, actualizaciones y respaldos pasan al equipo.",
            "<b>Lo que no cambia:</b> los modelos siguen en la nube, así que las preguntas y los fragmentos usados como evidencia siguen viajando a las APIs de Anthropic y Voyage (y el audio a OpenAI durante la ingesta).",
        ]),
    ]),
]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(2 * cm, 1.2 * cm, "Aula SAMA — Servicios del sistema")
    canvas.drawRightString(letter[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(OUT, pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                        title="Aula SAMA — Servicios del sistema", author="Aula SAMA")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("ok")
