# Presentación · Avance de Aula SAMA (equipo SAMA–DAGRAN)

Escenas animadas con **Manim Slides** + diapositivas
**HTML fijas**, ensambladas en **reveal.js** (copia local, funciona sin internet). 13 diapositivas, 15 a 18 minutos.

| Archivo | Qué es |
|---|---|
| `aula_sama.py` | Escenas animadas: `Portada` y `Arquitectura` (recorrido de una pregunta por el RAG, en 8 pasos) |
| `build_deck.py` | Diapositivas fijas, gráficos SVG, orden y ensamblado |
| `data/datos.json` | Datos de los gráficos: corpus (registro de fuentes) y la corrida de evaluación del 27-11-2026 |
| `guion.md` | Discurso; se muestra en la vista del presentador (tecla `S`) |
| `deck.css` | Estilo de la plantilla |
| `assets/` | Logos, líneas decorativas e ilustraciones provisionales de la guardiana |

## Requisitos (una vez)

```bash
sudo apt install -y libcairo2-dev libpango1.0-dev pkg-config ffmpeg
uv venv .venv -p 3.12 && VIRTUAL_ENV=.venv uv pip install "manim==0.19.0" manim-slides
```

## Render y ensamblado

```bash
.venv/bin/manim-slides render -qm aula_sama.py Portada Arquitectura   # 720p30 (-qh para 1080p60)
python3 build_deck.py && python3 build_onefile.py                     # dist/ y aula_sama_presentacion.html
cd dist && python3 -m http.server 8000                                 # abrir http://localhost:8000
```

Sin renderizar, las dos escenas aparecen como una diapositiva gris con el comando que falta.

## Actualizar los gráficos

Los gráficos se dibujan desde `data/datos.json`. Tras una nueva corrida de `evals/run.py`, regenerarlo desde la raíz del
repositorio con `uv run python presentation/aula-sama/data/exportar_datos.py evals/runs/<corrida>` y ejecutar `python3 build_deck.py`.

## Durante la presentación

- `→` / `espacio`: siguiente paso. `S`: vista del presentador. `N`: guion en la misma ventana. `F`: pantalla completa.
- En la diapositiva del umbral, pasar el cursor sobre un punto muestra la pregunta y su puntaje.
