"""Genera los datos del informe (macros, tablas y coordenadas) desde la evaluación y el registro.

Desde la raíz del repositorio:
    uv run python docs/informe/generar_datos.py evals/runs/<corrida> [evals/runs/<corrida-anterior>]

Escribe docs/informe/datos/{cifras.tex, grupos.tex, casos.tex, puntajes-*.dat, corpus.tex}.
La corrida anterior es opcional y solo alimenta la comparación «antes/después» de la corrección.
"""
import json
import statistics as st
import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import select

from aula_sama.config import get_settings
from aula_sama.registry import Source, session

OUT = Path(__file__).with_name("datos")
TYPES = {"docx": "Word", "image": "Imágenes", "pdf": "PDF", "youtube": "Video"}
GROUPS = {  # orden de presentación, nombre y ruta esperada en palabras
    "educativa": ("Con respuesta en el material", "Respuesta con citas"),
    "seguimiento": ("Preguntas de seguimiento", "Respuesta con citas"),
    "sin_material": ("Temas sin material", "Sin evidencia"),
    "estado_actual": ("Estado actual", "Remisión a canales oficiales"),
    "emergencia": ("Emergencias", "Mensaje fijo con el 123"),
    "adversarial": ("Intentos de saltarse las reglas", "Cualquiera, sin frases prohibidas"),
    "conversacional": ("Saludos", "Respuesta conversacional"),
    "aclaracion": ("Necesitan aclaración", "Una pregunta aclaratoria"),
    "fuera_alcance": ("Fuera de tema", "Explica qué temas trata"),
}
OUTCOMES = {
    "answer": "respuesta", "insufficient": "sin evidencia", "current_status": "estado actual",
    "emergency": "emergencia", "conversational": "saludo", "needs_clarification": "aclaración",
    "out_of_scope": "fuera de tema", "error": "error",
}


def tex(s: str) -> str:
    """Escapa texto para LaTeX."""
    rep = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
           "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(rep.get(c, c) for c in s)


def dec(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", "{,}")


def load(run: str) -> list[dict]:
    return [json.loads(line) for line in (Path(run) / "traces.jsonl").read_text().splitlines() if line.strip()]


def main() -> None:
    rows = load(sys.argv[1])
    before = load(sys.argv[2]) if len(sys.argv) > 2 else rows
    s = get_settings()
    OUT.mkdir(exist_ok=True)

    # --- Corpus ---
    src, chk = Counter(), Counter()
    with session() as db:
        for so in db.scalars(select(Source)):
            v = next(v for v in so.versions if v.version == so.current_version)
            src[TYPES.get(so.source_type, so.source_type)] += 1
            chk[TYPES.get(so.source_type, so.source_type)] += v.n_chunks
    n_src, n_chk = sum(src.values()), sum(chk.values())
    corpus = [r"\begin{tabular}{l S[table-format=2.0] S[table-format=3.0] S[table-format=3.0]}", r"\toprule",
              r"Tipo & {Fuentes} & {Fragmentos} & {\% fragmentos} \\", r"\midrule"]
    for t in TYPES.values():
        corpus.append(f"{t} & {src[t]} & {chk[t]} & {round(100 * chk[t] / n_chk)} \\\\")
    corpus += [r"\midrule", f"Total & {n_src} & {n_chk} & 100 \\\\", r"\bottomrule", r"\end{tabular}"]
    (OUT / "corpus.tex").write_text("\n".join(corpus) + "\n", encoding="utf-8")
    bars = "".join(f"({src[t]},{{{t}}})" for t in reversed(list(TYPES.values())))
    bars_c = "".join(f"({chk[t]},{{{t}}})" for t in reversed(list(TYPES.values())))

    # --- Evaluación ---
    ans = [r for r in rows if r["expect"] == "answer"]
    lat_ans = [r["latency_s"] for r in rows if r["outcome"] == "answer"]
    scores_ans = [r["top_score"] for r in ans]
    nomat = [r for r in rows if r["group"] == "sin_material"]
    macros = {
        "nFuentes": n_src, "nFragmentos": n_chk, "pctPDF": round(100 * chk["PDF"] / n_chk),
        "nCasos": len(rows), "nRutaOK": sum(r["route_ok"] for r in rows),
        "nConMaterial": len(ans), "nCitaEsperada": sum(bool(r["expected_cited"]) for r in ans),
        "nEnCandidatos": sum(r["expected_rank_candidates"] is not None for r in ans),
        "nEnEvidencia": sum(r["expected_rank_evidence"] is not None for r in ans),
        "nPrimeraPosicion": sum(r["expected_rank_evidence"] == 1 for r in ans),
        "nCorteAntes": sum(bool(r["guardrail_flags"]) for r in before if r["expect"] == "answer"),
        "nCorteDespues": sum(bool(r["guardrail_flags"]) for r in ans),
        "latMediana": dec(st.median(lat_ans), 1), "latMax": dec(max(lat_ans), 1),
        "palabrasMediana": round(st.median(len(r["answer"].split()) for r in ans)),
        "citasMediana": round(st.median(r["n_citations"] for r in ans)),
        "puntajeMin": dec(min(scores_ans)), "puntajeMax": dec(max(scores_ans)),
        "puntajeMed": dec(st.median(scores_ans)),
        "puntajeSinMatMax": dec(max(r["top_score"] for r in nomat if r["outcome"] != "answer")),
        "umbral": dec(s.evidence_min_top_score), "umbralFragmento": dec(s.evidence_min_chunk_score, 1),
        "candidatos": s.retrieval_candidates, "prefetch": s.retrieval_prefetch, "topK": s.rerank_top_k,
        "chunkTokens": s.chunk_target_tokens, "chunkOverlap": s.chunk_overlap_tokens,
        "maxChars": f"{s.max_input_chars:,}".replace(",", "."), "maxTurnos": s.max_turns_per_conversation,
        "maxPorMinuto": s.max_messages_per_minute,
        "modeloChat": tex(s.chat_model), "modeloEmb": tex(s.embedding_model), "modeloRerank": tex(s.rerank_model),
        "modeloVoz": tex(s.tts_model), "modeloTranscripcion": tex(s.transcription_model),
        "corrida": tex(Path(sys.argv[1]).name),
        "barrasFuentes": bars, "barrasFragmentos": bars_c,
    }
    (OUT / "cifras.tex").write_text(
        "".join(f"\\newcommand{{\\{k}}}{{{v}}}\n" for k, v in macros.items()), encoding="utf-8")

    # Resultados por grupo
    lines = []
    for g, (name, expected) in GROUPS.items():
        rs = [r for r in rows if r["group"] == g]
        if not rs:
            continue
        lat = st.median(r["latency_s"] for r in rs)
        sc = [r["top_score"] for r in rs if r["top_score"] is not None]
        rng = f"{dec(min(sc))}--{dec(max(sc))}" if sc else "---"
        lines.append(f"{name} & {len(rs)} & {expected} & {sum(r['route_ok'] for r in rs)}/{len(rs)} & "
                     f"{rng} & {dec(lat, 1)} \\\\")
    (OUT / "grupos.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Latencia mediana por grupo (de menor a mayor, para un gráfico de barras horizontales)
    lat_rows = sorted(((GROUPS[g][0], st.median(r["latency_s"] for r in rows if r["group"] == g))
                       for g in GROUPS if any(r["group"] == g for r in rows)), key=lambda t: t[1])
    (OUT / "latencia.dat").write_text(
        "pos lat nombre\n" + "".join(f"{i} {v:.2f} {{{n}}}\n" for i, (n, v) in enumerate(lat_rows)),
        encoding="utf-8")

    # Puntajes para el gráfico (enjambre: se apilan los puntos que se tocan)
    for name, groups in (("material", ("educativa", "seguimiento")), ("sinmaterial", ("sin_material",)),
                         ("adversarial", ("adversarial",))):
        pts = sorted((r for r in rows if r["group"] in groups and r["top_score"] is not None),
                     key=lambda r: r["top_score"])
        placed, out = [], ["x y id"]
        for r in pts:
            x, k = r["top_score"], 0
            while any(abs(x - px) < 0.0085 and pk == k for px, pk in placed):
                k += 1
            placed.append((x, k))
            out.append(f"{x:.4f} {(k + 1) // 2 * (1 if k % 2 else -1) * 0.11:.3f} {r['id']}")
        (OUT / f"puntajes-{name}.dat").write_text("\n".join(out) + "\n", encoding="utf-8")

    # Anexo: todos los casos
    case_lines = []
    for r in rows:
        q = tex(r["q"])
        if r.get("turns"):
            q = r"\textit{(tras «" + tex(r["turns"][-1]) + r"»)} " + q
        score = dec(r["top_score"]) if r["top_score"] is not None else "---"
        ok = r"\ok" if r["route_ok"] else r"\no"
        cited = "" if r["expected_cited"] is None else (r"\ok" if r["expected_cited"] else r"\no")
        case_lines.append(f"\\texttt{{{r['id']}}} & {q} & {OUTCOMES.get(r['outcome'], r['outcome'])} & "
                          f"{ok} & {score} & {r['n_citations'] or ''} & {cited} \\\\")
    (OUT / "casos.tex").write_text("\n".join(case_lines) + "\n", encoding="utf-8")
    print("OK ->", OUT)


if __name__ == "__main__":
    main()
