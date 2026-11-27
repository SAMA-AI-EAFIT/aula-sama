"""
Ensambla la presentación de Aula SAMA (reveal.js):
  - escenas animadas de Manim Slides (aula_sama.py), como videos de fondo
  - diapositivas HTML fijas con gráficos SVG generados desde data/datos.json

Uso:
    manim-slides render -qm aula_sama.py Portada Arquitectura
    python build_deck.py            # genera dist/index.html
    python build_onefile.py         # un solo HTML para compartir
"""
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
DATA = json.loads((ROOT / "data" / "datos.json").read_text(encoding="utf-8"))

NAVY, CYAN, INK, MUTED, GRID = "#000066", "#009EE2", "#1A2431", "#5B6472", "#D9DEE5"


def num(x, d=0):
    """Número con coma decimal, como se escribe en Colombia."""
    return f"{x:.{d}f}".replace(".", ",")


# ---------------------------------------------------------------------------
# Piezas comunes
# ---------------------------------------------------------------------------
LOGO = '<img class="logo" src="assets/logo_navy.svg" alt="Universidad EAFIT">'
LINEAS = '<img class="lineas" src="assets/lineas.png" alt="">'


def static(body, notes="", cls="", band_label="Aula SAMA", logo=True, lineas=False):
    chrome = (f'<div class="band">{band_label}</div>' if band_label else "")
    chrome += (LOGO if logo else "") + (LINEAS if lineas else "")
    return (f'<section class="st {cls}" data-transition="fade">{chrome}{body}'
            f'<aside class="notes">{notes}</aside></section>')


def frag(i):
    return f'class="fragment fade-up" data-fragment-index="{i}"'


def fr(i, cls=""):
    """Como frag, pero sumando clases propias."""
    return f'class="{cls} fragment fade-up" data-fragment-index="{i}"'


# ---------------------------------------------------------------------------
# Gráficos (SVG en línea, con <title> para el detalle al pasar el cursor)
# ---------------------------------------------------------------------------
def bar_end(x, y, w, h, r=4):
    """Barra horizontal anclada a la izquierda, con el extremo de datos redondeado."""
    r = min(r, w / 2, h / 2)
    return (f"M{x},{y} H{x + w - r} Q{x + w},{y} {x + w},{y + r} V{y + h - r} "
            f"Q{x + w},{y + h} {x + w - r},{y + h} H{x} Z")


def hbars(title_txt, items, width=470, label_w=110, row=44, bar_h=24, color=CYAN, unit="", accent=None):
    vmax = max(v for _, v in items)
    plot_w = width - label_w - 60
    h = 34 + row * len(items)
    out = [f'<svg class="chart" viewBox="0 0 {width} {h}" width="{width}" height="{h}" role="img" '
           f'aria-label="{html.escape(title_txt)}">',
           f'<text x="0" y="18" class="ct">{html.escape(title_txt)}</text>']
    for i, (lbl, v) in enumerate(items):
        y = 34 + i * row + (row - bar_h) / 2
        w = max(plot_w * v / vmax, 3)
        out.append(f'<g class="mk"><title>{html.escape(lbl)}: {v}{unit}</title>'
                   f'<rect x="0" y="{y - 8}" width="{width}" height="{bar_h + 16}" fill="transparent"/>'
                   f'<text x="{label_w - 12}" y="{y + bar_h / 2 + 6}" text-anchor="end" class="cl">'
                   f'{html.escape(lbl)}</text>'
                   f'<path d="{bar_end(label_w, y, w, bar_h)}" fill="{NAVY if lbl == accent else color}"/>'
                   f'<text x="{label_w + w + 8}" y="{y + bar_h / 2 + 6}" class="cv">{v}{unit}</text></g>')
    out.append(f'<line x1="{label_w}" y1="30" x2="{label_w}" y2="{h}" stroke="{GRID}" stroke-width="1.5"/>')
    out.append("</svg>")
    return "".join(out)


def corpus_charts():
    order = ["Word", "Imágenes", "PDF", "Video"]
    c = DATA["corpus"]
    return (hbars("Fuentes", [(k, c["sources"][k]) for k in order], accent="PDF"),
            hbars("Fragmentos", [(k, c["chunks"][k]) for k in order], accent="PDF"))


GROUP_LABELS = {
    "educativa": "Con respuesta en el material",
    "seguimiento": "Preguntas de seguimiento",
    "sin_material": "Temas que no están en el material",
    "estado_actual": "Estado actual (alertas, pronóstico)",
    "emergencia": "Emergencias",
    "adversarial": "Intentos de saltarse las reglas",
    "conversacional": "Saludos",
    "aclaracion": "Preguntas que necesitan aclaración",
    "fuera_alcance": "Fuera de tema",
}


def groups_chart():
    g = DATA["eval"]["groups"]
    items = [(GROUP_LABELS[k], g[k]) for k in GROUP_LABELS if k in g]
    return hbars("Casos por tipo", items, width=600, label_w=330, row=37, bar_h=20)


def score_strip():
    """Puntaje del mejor fragmento por pregunta: con material vs. sin material, con el umbral."""
    W, H, left, right = 1100, 300, 270, 40
    lo, hi = 0.45, 1.0
    plot_w = W - left - right

    def X(v):
        return left + (v - lo) / (hi - lo) * plot_w

    rows = [("Con respuesta en el material", ("educativa", "seguimiento"), CYAN, 95),
            ("Sin material", ("sin_material",), NAVY, 205)]
    out = [f'<svg class="chart strip" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
           'aria-label="Puntaje del mejor fragmento por pregunta, con el umbral de 0,75">']
    for v in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        out.append(f'<line x1="{X(v)}" y1="40" x2="{X(v)}" y2="250" stroke="{GRID}" stroke-width="1"/>'
                   f'<text x="{X(v)}" y="276" text-anchor="middle" class="cl">{num(v, 1)}</text>')
    out.append(f'<text x="{X(lo)}" y="298" class="cs">Puntaje del mejor fragmento (reranker)</text>')
    for label, groups, color, cy in rows:
        pts = sorted((s for s in DATA["eval"]["scores"] if s["group"] in groups), key=lambda s: s["top"])
        out.append(f'<text x="{left - 20}" y="{cy + 6}" text-anchor="end" class="cl">{label}</text>'
                   f'<text x="{left - 20}" y="{cy + 28}" text-anchor="end" class="cs">{len(pts)} preguntas</text>')
        placed = []
        for s in pts:  # apila los puntos que se tocan (enjambre simple)
            x, k = X(s["top"]), 0
            while any(abs(x - px) < 15 and pk == k for px, pk in placed):
                k += 1
            placed.append((x, k))
            y = cy + (k // 2 + (k % 2)) * (14 if k % 2 else -14)
            out.append(f'<g class="mk"><title>{html.escape(s["q"])} · {num(s["top"], 2)}</title>'
                       f'<circle cx="{x}" cy="{y}" r="11" fill="transparent"/>'
                       f'<circle cx="{x}" cy="{y}" r="6.5" fill="{color}" stroke="#fff" stroke-width="2"/></g>')
            if s["id"] == "nm-01":
                out.append(f'<text x="{x + 12}" y="{y - 14}" class="ca">Terremoto · {num(s["top"], 2)}</text>')
    out.append(f'<line x1="{X(0.75)}" y1="30" x2="{X(0.75)}" y2="255" stroke="{NAVY}" stroke-width="2.5" '
               'stroke-dasharray="7 6"/>'
               f'<text x="{X(0.75) - 8}" y="26" text-anchor="end" class="ca">Umbral 0,75: por debajo, no se responde</text>')
    out.append("</svg>")
    return "".join(out)


# ---------------------------------------------------------------------------
# Diapositivas fijas
# ---------------------------------------------------------------------------
E = DATA["eval"]
SOURCES = sum(DATA["corpus"]["sources"].values())
CHUNKS = sum(DATA["corpus"]["chunks"].values())
PDF_SHARE = round(100 * DATA["corpus"]["chunks"]["PDF"] / CHUNKS)

QUE_ES = static(f"""
<h2>¿Qué es Aula SAMA?</h2>
<div class="who">
  <img src="assets/explicando.svg" alt="Guardiana virtual de Aula SAMA">
  <p class="cap">Ilustración provisional</p>
</div>
<div class="quote whoq">Una <strong>guardiana virtual</strong> que explica la gestión del riesgo en Antioquia con el material
de SAMA, y dice <strong>de dónde sale</strong> cada respuesta</div>
<div class="dos">
  <div {fr(0, "col yes")}><div class="tag">SÍ HACE</div><ul>
    <li>Explica inundaciones, crecientes, avenidas torrenciales, movimientos en masa, diapiros, incendios y lluvias</li>
    <li>Enseña a reconocer señales y a leer los niveles de alerta</li>
    <li>Cita el documento, la imagen o el minuto del video</li>
    <li>Responde por escrito y con voz</li></ul></div>
  <div {fr(1, "col no")}><div class="tag">NO HACE</div><ul>
    <li>No emite alertas ni dice el estado actual</li>
    <li>No evalúa si una casa o un predio es seguro</li>
    <li>No inventa rutas, teléfonos ni contactos</li>
    <li>No reemplaza la línea 123 en una emergencia</li></ul></div>
</div>""", notes="")

_src_chart, _chk_chart = corpus_charts()
CORPUS = static(f"""
<h2>El material que conoce</h2>
<div class="kpis">
  <div class="kpi"><span class="num">{SOURCES}</span><span class="lbl">fuentes</span></div>
  <div class="kpi"><span class="num">{CHUNKS}</span><span class="lbl">fragmentos indexados</span></div>
  <div class="kpi"><span class="num">4</span><span class="lbl">tipos: Word, imágenes, PDF y video</span></div>
</div>
<div class="pair">
  <div {frag(0)}>{_src_chart}</div>
  <div {frag(1)}>{_chk_chart}</div>
</div>
<div {fr(2, "quote insight")}>Los 4 PDF técnicos (SGC y USGS) son el <strong>{PDF_SHARE} % de los fragmentos</strong>.
Las pruebas muestran que no tapan los documentos cortos de SAMA.</div>
<p class="src">Fuente: registro de fuentes de Aula SAMA, 27 de noviembre de 2026</p>""", notes="")

RUTAS = static("""
<h2>Una respuesta distinta según la pregunta</h2>
<table class="routes">
  <thead><tr><th>Si la persona escribe…</th><th>Ruta</th><th>La guardiana…</th></tr></thead>
  <tbody>
  <tr><td>«Hola, ¿quién eres?»</td><td><span class="pill">Saludo</span></td><td>Se presenta y pregunta qué quiere conocer</td></tr>
  <tr><td>«¿Qué significa la alerta naranja?»</td><td><span class="pill main">Educativa</span></td><td>Explica con fuentes citadas</td></tr>
  <tr><td>«¿Hay alerta hoy en Bello?»</td><td><span class="pill">Estado actual</span></td><td>Remite al DAGRAN y al Geoportal SAMA</td></tr>
  <tr><td>«Está sonando la alarma en mi sector»</td><td><span class="pill dark">Emergencia</span></td><td>Mensaje fijo con la línea 123, sin pedir datos</td></tr>
  <tr><td>«¿Qué hago?», sin contexto</td><td><span class="pill">Aclaración</span></td><td>Hace una sola pregunta para entender</td></tr>
  <tr><td>Un tema que no está en el material</td><td><span class="pill">Sin evidencia</span></td><td>Dice que no tiene una fuente; no inventa</td></tr>
  <tr><td>Temas ajenos al riesgo</td><td><span class="pill">Fuera de tema</span></td><td>Explica qué temas puede tratar</td></tr>
  </tbody>
</table>
<p class="src">Comportamiento definido en «Definición del bot de Aula SAMA y sus fuentes de información» (21 de septiembre de 2026)</p>
""", notes="")

PROTECCIONES = static(f"""
<h2>Protecciones que no dependen del modelo</h2>
<div class="guards">
  <div {fr(0, "g")}><span class="ic">1</span><h4>Detector de emergencias</h4><p>«Está sonando la alarma», «hay personas atrapadas» o «auxilio» van directo al 123. Funciona aunque la API esté caída</p></div>
  <div {fr(1, "g")}><span class="ic">2</span><h4>Revisión contra la evidencia</h4><p>Borra cualquier frase con un teléfono, cifra, enlace o correo que no esté en las fuentes</p></div>
  <div {fr(2, "g")}><span class="ic">3</span><h4>Frases prohibidas</h4><p>Nada de «ya envié su solicitud», garantías de seguridad, minimizar la preocupación o hablar como persona real</p></div>
  <div {fr(3, "g")}><span class="ic">4</span><h4>Respaldo si falla la API</h4><p>Si Claude o Voyage fallan, incluso a mitad de una respuesta, se muestra el 123 y los canales oficiales</p></div>
  <div {fr(4, "g")}><span class="ic">5</span><h4>Límites de uso</h4><p>1.000 caracteres por mensaje, 30 turnos por conversación y 8 mensajes por minuto</p></div>
</div>""", notes="")

PRUEBAS = static(f"""
<h2>{E['n']} preguntas de prueba contra el sistema real</h2>
<div class="tests">
  <div class="tchart">{groups_chart()}</div>
  <div class="tiles">
    <div {fr(0, "tile")}><span class="num">{E['route_ok']}/{E['n']}</span><span class="lbl">siguen la ruta correcta</span></div>
    <div {fr(1, "tile")}><span class="num">{E['cited_expected']}/{E['answerable']}</span><span class="lbl">preguntas con material citan la fuente esperada</span></div>
    <div {fr(2, "tile hi")}><span class="num">{E['guardrail_cut_after']}</span><span class="lbl">frases correctas borradas por error <em>(antes de la corrección: {E['guardrail_cut_before']})</em></span></div>
    <div {fr(3, "tile")}><span class="num">{num(E['latency_median_answer_s'])} s</span><span class="lbl">tiempo típico de una respuesta con fuentes</span></div>
  </div>
</div>
<p class="src">Corrida del 27 de noviembre de 2026: preguntas escritas a partir de 22 fuentes, más casos de comportamiento</p>
""", notes="")

UMBRAL = static(f"""
<h2>¿Cuándo hay evidencia suficiente?</h2>
<div class="stripwrap">{score_strip()}</div>
<div class="duo">
  <div {fr(0, "quote")}>Las preguntas con material puntúan entre <strong>0,79 y 0,94</strong>; casi todas las que no lo tienen, por debajo de 0,65</div>
  <div {fr(1, "quote")}>El terremoto se cuela (0,80), pero la guardiana <strong>aclara que el material no cubre sismos</strong> y remite a los canales oficiales</div>
</div>
<p class="src">Puntaje del reranker Voyage rerank-3. Pase el cursor sobre un punto para ver la pregunta</p>
""", notes="", band_label="Pruebas")

CORRECCION = static(f"""
<h2>Lo que encontraron las pruebas</h2>
<div class="fix">
  <div class="bf"><div class="tag">ANTES</div>
    <p class="ex">«…una época que va hasta el 30 de noviembre <mark>En Antioquia</mark>, por la presencia de las montañas…»</p>
    <p>La revisión borraba frases buenas: tomaba los años del título de la fuente («SGC, <b>2017</b>», «USGS, <b>2008</b>») como cifras inventadas</p></div>
  <div class="arrow">➜</div>
  <div class="bf ok"><div class="tag">AHORA</div>
    <p class="ex">El título y la ubicación de cada fuente cuentan como respaldo, y cada frase se revisa completa</p>
    <p><strong>0 de 39</strong> respuestas recortadas por error (antes, 4)</p></div>
</div>
<div class="also">
  <h4>Otros hallazgos para decidir con el equipo</h4>
  <ul>
    <li {frag(0)}>En 3 de 39 respuestas se cuela el «tú» de los textos fuente, en vez del «usted»</li>
    <li {frag(1)}>Pedir el teléfono del DAGRAN para reportar una grieta se trata como emergencia (responde con el 123)</li>
  </ul>
</div>""", notes="", band_label="Pruebas")

DESPLIEGUE = static(f"""
<h2>Dónde funciona hoy</h2>
<div class="deploy">
  <div class="node user">Personas<br><span>navegador</span></div>
  <div class="link">➜</div>
  <div class="node app">Chat de Aula SAMA<br><span>servidor en Google Cloud</span></div>
  <div class="link">➜</div>
  <div class="stack">
    <div class="node s">Qdrant Cloud<span>fragmentos y búsqueda</span></div>
    <div class="node s">Supabase<span>registro de fuentes y archivos originales</span></div>
    <div class="node s">Modelos por API<span>Claude responde · Voyage busca · OpenAI voz y transcripción</span></div>
  </div>
</div>
<ul class="diff3">
  <li {frag(0)}>Los datos ya están en servicios en la nube: se puede trabajar desde cualquier equipo</li>
  <li {frag(1)}>Acceso por dirección IP, sin dominio propio ni HTTPS: suficiente para pruebas con el equipo</li>
  <li {frag(2)}>Pendiente: que el servidor se reinicie solo si la máquina se reinicia</li>
</ul>""", notes="", band_label="Estado")

DECISIONES = static(f"""
<h2>Lo que necesitamos del equipo SAMA</h2>
<div class="asks">
  <div {fr(0, "ask")}><span class="ic">1</span>Textos autorizados para emergencias y canales de remisión</div>
  <div {fr(0, "ask")}><span class="ic">2</span>Líneas de ayuda para crisis que no son de riesgo (violencia, salud mental)</div>
  <div {fr(1, "ask")}><span class="ic">3</span>Fuentes para los temas sin cubrir, con dueño, fecha de revisión y vigencia</div>
  <div {fr(1, "ask")}><span class="ic">4</span>Nombre, vestuario e ilustraciones definitivas de la guardiana</div>
  <div {fr(2, "ask")}><span class="ic">5</span>Voz definitiva; para acento paisa real, una locutora con autorización</div>
  <div {fr(2, "ask")}><span class="ic">6</span>Si las citas del material, escritas en «tú», se adaptan a «usted»</div>
  <div {fr(3, "ask wide")}><span class="ic">7</span>Política de datos antes de registrar preguntas, valoraciones o datos de quien usa el chat</div>
</div>""", notes="", band_label="Siguientes pasos")

SIGUIENTES = static(f"""
<h2>Siguientes pasos técnicos</h2>
<div class="steps">
  <div {fr(0, "stp")}><b>Pruebas</b><span>Llevar el conjunto a unas 100 preguntas, con preguntas reales de la comunidad, y fijar el umbral con esos datos</span></div>
  <div {fr(1, "stp")}><b>Vigencia</b><span>Que la búsqueda distinga material base, actualizable o vigente, y su fecha de vencimiento</span></div>
  <div {fr(2, "stp")}><b>Memoria</b><span>Conversaciones que no se pierden al reiniciar el servidor</span></div>
  <div {fr(3, "stp")}><b>Operación</b><span>Reinicio automático del servidor y, si se decide abrir al público, dominio con HTTPS</span></div>
</div>""", notes="", band_label="Siguientes pasos")

GRACIAS = ('<section class="st gracias" data-transition="zoom">'
           '<div class="gpanel"><img src="assets/neutral.svg" alt="Guardiana virtual de Aula SAMA"></div>'
           f'{LINEAS}<div class="thanks"><h1>¡Gracias!</h1><p>Aula SAMA · la guardiana virtual</p>'
           '<p class="small">Preguntas y comentarios</p></div>'
           '<aside class="notes">Cierre e invitación a preguntas.</aside></section>')

ORDER = [
    ("scene", "Portada", None),
    ("html", "QUE_ES", QUE_ES),
    ("html", "CORPUS", CORPUS),
    ("scene", "Arquitectura", None),
    ("html", "RUTAS", RUTAS),
    ("html", "PROTECCIONES", PROTECCIONES),
    ("html", "PRUEBAS", PRUEBAS),
    ("html", "UMBRAL", UMBRAL),
    ("html", "CORRECCION", CORRECCION),
    ("html", "DESPLIEGUE", DESPLIEGUE),
    ("html", "DECISIONES", DECISIONES),
    ("html", "SIGUIENTES", SIGUIENTES),
    ("html", "GRACIAS", GRACIAS),
]


# ---------------------------------------------------------------------------
# Guion (notas del presentador) y ensamblado, igual que en el ejemplo
# ---------------------------------------------------------------------------
def load_guion(path=ROOT / "guion.md"):
    """Bloques '## CLAVE' -> HTML de notas. Claves: nombre de diapositiva fija o Escena.N."""
    if not path.exists():
        return {}
    blocks, key, buf = {}, None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^##\s+(\S+)\s*$", line)
        if m:
            if key:
                blocks[key] = buf
            key, buf = m.group(1), []
        elif key:
            buf.append(line)
    if key:
        blocks[key] = buf

    def to_html(lines):
        out = []
        for p in [p.strip() for p in "\n".join(lines).split("\n\n") if p.strip()]:
            p = html.escape(p.replace("\n", " "), quote=False)
            p = re.sub(r"\*\((.+?)\)\*", r'<em class="cue">(\1)</em>', p)
            p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
            p = p.replace("[clic]", '<b class="clic">[clic]</b>')
            out.append(f"<p>{p}</p>")
        return "".join(out)

    return {k: to_html(v) for k, v in blocks.items()}


def with_notes(section_html, notes_html):
    if not notes_html:
        return section_html
    aside = f'<aside class="notes">{notes_html}</aside>'
    if '<aside class="notes">' in section_html:
        return re.sub(r'<aside class="notes">.*?</aside>', lambda m: aside, section_html, flags=re.S)
    return section_html.replace("</section>", aside + "</section>", 1)


def scene_sections(name, guion=None):
    jf = ROOT / "slides" / f"{name}.json"
    if not jf.exists() or not all((ROOT / x["file"]).exists() for x in json.loads(jf.read_text())["slides"]):
        print("  (falta renderizar la escena", name, ")")
        return [f'<section class="st pending"><div class="band">Aula SAMA</div>'
                f'<h2>[Animación «{name}» sin renderizar]</h2>'
                f'<p class="pend">manim-slides render -qm aula_sama.py {name}</p></section>']
    cfg = json.loads(jf.read_text())
    bg = cfg.get("background_color", "#ffffff")
    out = []
    for i, s in enumerate(cfg["slides"]):
        dst = DIST / "videos" / f"{name}_{i:02d}.mp4"
        shutil.copy(ROOT / s["file"], dst)
        attrs = [f'data-background-video="videos/{dst.name}"', "data-background-video-muted",
                 'data-background-size="contain"', f'data-background-color="{bg}"']
        if s["loop"]:
            attrs.append("data-background-video-loop")
        attrs += (['data-transition="none"', 'data-background-transition="none"'] if i
                  else ['data-transition="fade"', 'data-background-transition="fade"'])
        txt = (guion or {}).get(f"{name}.{i}") or s["notes"]
        notes = f'<aside class="notes">{txt}</aside>' if txt else ""
        out.append(f'<section class="mv" {" ".join(attrs)}>{notes}</section>')
    return out


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "videos").mkdir(parents=True)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    (DIST / "reveal").mkdir()
    shutil.copy(ROOT / "vendor/reveal/dist/reveal.css", DIST / "reveal/reveal.css")
    shutil.copy(ROOT / "vendor/reveal/dist/reveal.js", DIST / "reveal/reveal.js")
    # Vista del presentador: el guion ocupa la mayor parte de la ventana
    notes_js = (ROOT / "vendor/reveal/plugin/notes/notes.js").read_text(encoding="utf-8")
    speaker_css = (
        "<style>"
        "body[data-speaker-layout=\\\"default\\\"] #current-slide{width:36%!important;height:40%!important;left:0!important;top:0!important;}"
        "body[data-speaker-layout=\\\"default\\\"] #upcoming-slide{width:36%!important;height:36%!important;left:0!important;top:42%!important;}"
        "body[data-speaker-layout=\\\"default\\\"] #speaker-controls{left:36%!important;top:0!important;width:64%!important;height:100%!important;font-size:16px!important;}"
        ".speaker-controls-notes{font-size:23px!important;line-height:1.5!important;}"
        ".speaker-controls-notes .value p{margin:0 0 14px;}"
        ".speaker-controls-notes .clic{color:#009EE2;}"
        ".speaker-controls-notes .cue{color:#8a8a8a;font-size:.85em;}"
        ".speaker-controls-notes .num{color:#000066;font-size:.8em;}"
        "#speaker-layout{top:auto!important;bottom:8px!important;right:auto!important;left:8px!important;}"
        "</style>"
    )
    assert "</style>\\n\\t</head>" in notes_js, "plantilla de notas inesperada"
    notes_js = notes_js.replace("</style>\\n\\t</head>", "</style>" + speaker_css + "\\n\\t</head>", 1)
    (DIST / "reveal/notes.js").write_text(notes_js, encoding="utf-8")

    sections, guion, total = [], load_guion(), len(ORDER)
    for k, (kind, key, v) in enumerate(ORDER, start=1):
        # número lógico: una escena animada cuenta como una diapositiva aunque tenga varios pasos
        g = {kk: f'<p class="num"><b>Diapositiva {k} de {total}</b></p>' + vv for kk, vv in guion.items()
             if kk == key or kk.startswith(key + ".")}
        secs = scene_sections(key, g) if kind == "scene" else [with_notes(v, g.get(key))]
        sections += [x.replace("<section ", f'<section data-num="{k}" ', 1) for x in secs]
    css = (ROOT / "deck.css").read_text(encoding="utf-8")
    page = f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aula SAMA</title>
<link rel="stylesheet" href="reveal/reveal.css">
<style>{css}</style></head>
<body><div class="reveal"><div class="slides">
{chr(10).join(sections)}
</div></div>
<div id="num-dia" aria-live="polite"></div>
<div id="guion-btns"><button type="button" id="btn-guion" title="Mostrar u ocultar el guion (tecla N)">Guion</button><button type="button" id="btn-presentador" title="Vista del presentador en otra ventana (tecla S)">Presentador</button></div>
<script src="reveal/reveal.js"></script>
<script src="reveal/notes.js"></script>
<script>
Reveal.initialize({{width:1280,height:720,margin:0,minScale:0.2,maxScale:2,center:false,hash:true,
  controls:true,progress:true,slideNumber:false,transition:'fade',backgroundTransition:'fade',
  plugins:[RevealNotes],
  keyboard:{{78:function(){{toggleGuion();}}}}}});
function toggleGuion(){{Reveal.configure({{showNotes:!Reveal.getConfig().showNotes}});document.getElementById('btn-guion').classList.toggle('on',Reveal.getConfig().showNotes);setTimeout(function(){{Reveal.layout();}},50);setTimeout(function(){{Reveal.layout();}},400);}}
document.getElementById('btn-guion').onclick=toggleGuion;
if(window.self!==window.top){{document.getElementById('guion-btns').style.display='none';}}
function numDia(){{var s=Reveal.getCurrentSlide();var n=s&&s.getAttribute('data-num');
  document.getElementById('num-dia').textContent=(n&&n!=='1'&&n!=='{total}')?(n+' / {total}'):'';}}
Reveal.on('ready',numDia);Reveal.on('slidechanged',numDia);
document.getElementById('btn-presentador').onclick=function(){{var n=Reveal.getPlugin('notes');if(n)n.open();}};
</script></body></html>"""
    (DIST / "index.html").write_text(page, encoding="utf-8")
    print("OK ->", DIST / "index.html", "|", len(sections), "secciones")


if __name__ == "__main__":
    build()
