"""Copia los datos locales (docker compose + data/storage) a los servicios configurados en .env.

Evita reingestar (visión y embeddings cuestan): copia filas, archivos y puntos tal cual.

    # 1. completar en .env QDRANT_URL/QDRANT_API_KEY, DATABASE_URL, STORAGE_BACKEND=s3 y S3_*
    # 2. con los contenedores locales encendidos:
    uv run aula-sama-migrate            # muestra qué se copiaría
    uv run aula-sama-migrate --apply    # copia
"""

import argparse
import sys
from pathlib import Path

from qdrant_client import QdrantClient
from sqlalchemy import create_engine, func, select, text

from aula_sama.config import get_settings
from aula_sama.ingestion.indexer import DENSE, Indexer
from aula_sama.ingestion.storage import S3Storage
from aula_sama.registry import Base

_LOCAL_DB = "postgresql+psycopg://postgres:postgres@localhost:5432/aula_sama"
_LOCAL_QDRANT = "http://localhost:6333"
_BATCH = 64


def _check_targets(settings) -> list[str]:
    problems = []
    if "localhost" in settings.qdrant_url or "127.0.0.1" in settings.qdrant_url:
        problems.append("QDRANT_URL apunta a local")
    if "localhost" in settings.database_url or "127.0.0.1" in settings.database_url:
        problems.append("DATABASE_URL apunta a local")
    if settings.storage_backend != "s3" or not settings.s3_bucket:
        problems.append("falta STORAGE_BACKEND=s3 y S3_BUCKET")
    return problems


def migrate_db(src_url: str, dst_url: str, apply: bool) -> None:
    src, dst = create_engine(src_url), create_engine(dst_url, pool_pre_ping=True)
    Base.metadata.create_all(dst)
    tables = Base.metadata.sorted_tables  # sources antes que source_versions (FK)
    with src.connect() as s, dst.begin() as d:
        for table in tables:
            n_src = s.scalar(select(func.count()).select_from(table))
            n_dst = d.scalar(select(func.count()).select_from(table))
            print(f"  {table.name}: {n_src} filas locales, {n_dst} en destino")
            if n_dst:
                raise SystemExit(f"La tabla {table.name} de destino no está vacía; no se sobrescribe.")
        if not apply:
            return
        for table in tables:
            rows = [dict(r._mapping) for r in s.execute(select(table))]
            if rows:
                d.execute(table.insert(), rows)
            if dst.dialect.name == "postgresql":  # los ids se copiaron: avanzar la secuencia
                d.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {table.name}), 0) + 1, false)"
                ))


def migrate_storage(local_dir: Path, settings, apply: bool) -> None:
    files = [p for p in sorted(local_dir.rglob("*")) if p.is_file()]
    size = sum(p.stat().st_size for p in files) / 1e6
    print(f"  {len(files)} archivos ({size:.1f} MB) → s3://{settings.s3_bucket}")
    if not apply:
        return
    storage = S3Storage(settings)
    for i, path in enumerate(files, 1):
        storage.put(path.relative_to(local_dir).as_posix(), path.read_bytes())
        print(f"\r  subidos {i}/{len(files)}", end="", flush=True)
    print()


def migrate_qdrant(src_url: str, settings, apply: bool) -> None:
    collection = settings.qdrant_collection
    src = QdrantClient(url=src_url, timeout=60)
    total = src.count(collection, exact=True).count
    dim = src.get_collection(collection).config.params.vectors[DENSE].size
    print(f"  {total} puntos ({dim} dims) en '{collection}'")
    if not apply:
        return
    target = Indexer(settings)
    target.ensure_collection(dim)  # misma config y payload indexes que la ingesta
    offset, done = None, 0
    while True:
        points, offset = src.scroll(collection, limit=_BATCH, offset=offset, with_payload=True, with_vectors=True)
        if points:
            target.qdrant.upsert(collection, points=[
                {"id": p.id, "vector": p.vector, "payload": p.payload} for p in points
            ])
            done += len(points)
            print(f"\r  copiados {done}/{total}", end="", flush=True)
        if offset is None:
            break
    print()
    remote = target.qdrant.count(collection, exact=True).count
    print(f"  destino: {remote} puntos")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="aula-sama-migrate", description=__doc__.splitlines()[0])
    p.add_argument("--apply", action="store_true", help="copiar de verdad (sin esto solo muestra)")
    p.add_argument("--local-db", default=_LOCAL_DB)
    p.add_argument("--local-qdrant", default=_LOCAL_QDRANT)
    p.add_argument("--local-storage", default="data/storage")
    args = p.parse_args(argv)

    settings = get_settings()
    if problems := _check_targets(settings):
        print("Configura el destino en .env antes de migrar: " + "; ".join(problems), file=sys.stderr)
        return 1

    print("PostgreSQL:")
    migrate_db(args.local_db, settings.database_url, args.apply)
    print("Storage:")
    migrate_storage(Path(args.local_storage), settings, args.apply)
    print("Qdrant:")
    migrate_qdrant(args.local_qdrant, settings, args.apply)
    print("Listo." if args.apply else "Simulación. Repite con --apply para copiar.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
