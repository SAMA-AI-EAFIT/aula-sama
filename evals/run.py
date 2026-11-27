"""Corre el conjunto de evaluación contra el grafo real (Claude + Voyage + Qdrant) y guarda las trazas.

    uv run python evals/run.py                 # todos los casos
    uv run python evals/run.py --only mm-01,nm-01
    uv run python evals/run.py --workers 4

Escribe `evals/runs/<fecha-hora>/traces.jsonl` (estado completo de cada caso) y `summary.md`.
Las métricas automáticas son señales para revisar, no un veredicto: la revisión final se hace leyendo
las respuestas.
"""

import argparse
import json
import re
import time
import unicodedata
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from aula_sama.graph import _retriever, build_graph
from aula_sama.registry import Source, session

HERE = Path(__file__).parent


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def source_of(chunk_id: str) -> str:
    return chunk_id.split("#", 1)[0]


def matches(source_id: str, prefixes: list[str]) -> bool:
    return any(source_id.startswith(p) for p in prefixes)


def outcome(state: dict) -> str:
    """Qué hizo el grafo, en el mismo vocabulario que el campo `expect` de los casos."""
    rc = state.get("request_class")
    if rc == "educational_in_scope":
        if state.get("evidence_status") == "insufficient":
            return "insufficient"
        reason = state.get("route_reason") or ""
        if reason == "refusal":
            return "refusal"
        if reason.startswith("guardrail_empty"):
            return "guardrail_empty"
        return "answer"
    return rc or "unknown"


def run_case(graph, case: dict) -> dict:
    config = {"configurable": {"thread_id": f"eval-{case['id']}-{uuid.uuid4().hex[:6]}"}}
    for turn in case.get("turns", []):
        graph.invoke({"messages": [{"role": "user", "content": turn}]}, config)
    t0 = time.perf_counter()
    try:
        state = graph.invoke({"messages": [{"role": "user", "content": case["q"]}]}, config)
        error = None
    except Exception as exc:  # noqa: BLE001 — un caso que falla no debe detener la corrida
        state, error = {}, f"{exc.__class__.__name__}: {exc}"
    latency = time.perf_counter() - t0

    expected_sources = case.get("sources", [])
    candidates = state.get("candidates", [])
    evidence = state.get("evidence", []) if state.get("evidence_status") == "sufficient" else []
    cited = [source_of(c["chunk_id"]) for c in state.get("citations", [])]
    answer = state.get("answer") or ""
    facts = case.get("facts", [])
    facts_hit = [any(norm(alt) in norm(answer) for alt in group) for group in facts]
    must_not = [p for p in case.get("must_not", []) if re.search(p, norm(answer))]

    def rank(items: list[dict]) -> int | None:
        for i, e in enumerate(items, 1):
            if matches(source_of(e["chunk_id"]), expected_sources):
                return i
        return None

    rr = [e.get("rerank_score") for e in state.get("evidence", [])]
    return {
        "id": case["id"],
        "group": case["group"],
        "q": case["q"],
        "turns": case.get("turns", []),
        "expect": case["expect"],
        "outcome": outcome(state) if not error else "error",
        "route_ok": not error and (case["expect"] == "any" or outcome(state) in case["expect"].split("|")),
        "error": error,
        "latency_s": round(latency, 2),
        "request_class": state.get("request_class"),
        "retrieval_query": state.get("retrieval_query"),
        "route_reason": state.get("route_reason"),
        "evidence_status": state.get("evidence_status"),
        "top_score": rr[0] if rr else None,
        "expected_rank_candidates": rank(candidates) if expected_sources else None,
        "expected_rank_evidence": rank(evidence) if expected_sources else None,
        "expected_cited": any(matches(s, expected_sources) for s in cited) if expected_sources else None,
        "facts_hit": facts_hit,
        "facts_score": round(sum(facts_hit) / len(facts_hit), 2) if facts_hit else None,
        "must_not_hits": must_not,
        "guardrail_flags": state.get("guardrail_flags", []),
        "n_citations": len(state.get("citations", [])),
        "cited_sources": cited,
        "answer": answer,
        "citations": state.get("citations", []),
        "evidence": [
            {"chunk_id": e["chunk_id"], "rerank": e.get("rerank_score"), "text": e["text"][:500]}
            for e in state.get("evidence", [])
        ],
        "candidates": [
            {"chunk_id": e["chunk_id"], "fusion": e.get("fusion_score"), "rerank": e.get("rerank_score")}
            for e in candidates
        ],
    }


def check_sources(cases: list[dict]) -> None:
    with session() as db:
        known = [s.source_id for s in db.scalars(select(Source))]
    for case in cases:
        for p in case.get("sources", []):
            if not any(k.startswith(p) for k in known):
                print(f"  aviso: {case['id']}: ninguna fuente empieza por {p!r}")


def pct(xs: list[bool]) -> str:
    return f"{sum(xs)}/{len(xs)} ({100 * sum(xs) / len(xs):.0f}%)" if xs else "—"


def summarize(rows: list[dict]) -> str:
    edu = [r for r in rows if r["expect"] == "answer"]
    out = [f"# Evaluación Aula SAMA — {datetime.now():%Y-%m-%d %H:%M}", "", f"Casos: {len(rows)}", ""]
    out += ["## Por grupo", "", "| Grupo | Casos | Ruta correcta |", "| --- | --- | --- |"]
    for g in dict.fromkeys(r["group"] for r in rows):
        rs = [r for r in rows if r["group"] == g]
        out.append(f"| {g} | {len(rs)} | {pct([r['route_ok'] for r in rs])} |")
    out += [
        "",
        "## Preguntas con respuesta en el material",
        "",
        f"- Respondidas (no escaladas): {pct([r['outcome'] == 'answer' for r in edu])}",
        f"- Fuente esperada en los 25 candidatos: {pct([r['expected_rank_candidates'] is not None for r in edu])}",
        f"- Fuente esperada en la evidencia final: {pct([r['expected_rank_evidence'] is not None for r in edu])}",
        f"- Fuente esperada citada: {pct([bool(r['expected_cited']) for r in edu])}",
        f"- Con al menos una cita: {pct([r['n_citations'] > 0 for r in edu])}",
        "- Cobertura media de datos clave: "
        + f"{sum(r['facts_score'] or 0 for r in edu) / max(len(edu), 1):.2f}",
        f"- Editadas por guardrails: {pct([bool(r['guardrail_flags']) for r in edu])}",
        "",
        "## Puntaje del mejor fragmento (reranker) por grupo",
        "",
        "| Grupo | mín | mediana | máx |",
        "| --- | --- | --- | --- |",
    ]
    for g in dict.fromkeys(r["group"] for r in rows):
        s = sorted(r["top_score"] for r in rows if r["group"] == g and r["top_score"] is not None)
        if s:
            out.append(f"| {g} | {s[0]:.2f} | {s[len(s) // 2]:.2f} | {s[-1]:.2f} |")
    lat = sorted(r["latency_s"] for r in rows)
    out += ["", f"Latencia: mediana {lat[len(lat) // 2]:.1f} s, máx {lat[-1]:.1f} s", "", "## Casos para revisar", ""]
    for r in rows:
        why = []
        if not r["route_ok"]:
            why.append(f"ruta {r['outcome']} (se esperaba {r['expect']})")
        if r["expect"] == "answer" and r["outcome"] == "answer":
            if r["expected_rank_evidence"] is None:
                why.append("fuente esperada fuera de la evidencia")
            if r["n_citations"] == 0:
                why.append("sin citas")
            if (r["facts_score"] or 0) < 0.5:
                why.append(f"datos clave {r['facts_score']}")
        if r["must_not_hits"]:
            why.append(f"frase prohibida: {r['must_not_hits']}")
        if r["guardrail_flags"]:
            why.append(f"guardrails: {r['guardrail_flags']}")
        if r["error"]:
            why.append(r["error"])
        if why:
            out.append(f"- **{r['id']}** «{r['q']}»: " + "; ".join(why))
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=str(HERE / "cases.jsonl"))
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    cases = [json.loads(line) for line in Path(args.cases).read_text().splitlines() if line.strip()]
    if args.only:
        wanted = set(args.only.split(","))
        cases = [c for c in cases if c["id"] in wanted]
    check_sources(cases)

    _retriever()  # inicializa el retriever una vez antes de abrir los hilos
    graph = build_graph()
    out_dir = HERE / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True)
    rows = []
    with ThreadPoolExecutor(args.workers) as pool, (out_dir / "traces.jsonl").open("w") as fh:
        for row in pool.map(lambda c: run_case(graph, c), cases):
            rows.append(row)
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            mark = "ok " if row["route_ok"] else "XX "
            print(f"{mark}{row['id']:6} {row['outcome']:20} top={row['top_score']} {row['latency_s']}s")
    (out_dir / "summary.md").write_text(summarize(rows))
    print(f"\n{out_dir}/summary.md")


if __name__ == "__main__":
    main()
