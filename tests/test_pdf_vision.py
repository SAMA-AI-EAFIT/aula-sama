import io
import shutil
from types import SimpleNamespace

import pymupdf
import pytest

from aula_sama.ingestion import parsers
from aula_sama.ingestion.indexer import _locator

LETTER = pymupdf.paper_rect("letter")
PROSE = "La alerta temprana permite a la comunidad prepararse antes de una creciente súbita. " * 10


def _pdf(pages: list[tuple[pymupdf.Rect, str]]) -> pymupdf.Document:
    """Páginas de texto ("text") o gráficas ("art": muchos trazos y una palabra)."""
    doc = pymupdf.open()
    for rect, kind in pages:
        page = doc.new_page(width=rect.width, height=rect.height)
        if kind == "text":
            page.insert_textbox(pymupdf.Rect(50, 50, rect.width - 50, rect.height - 50), PROSE, fontsize=11)
        else:
            for i in range(150):
                page.draw_circle((60 + i * 3 % (rect.width - 120), 200 + i % 300), 20, color=(0.1, 0.4, 0.8))
            page.insert_text((60, 80), "MORRAL DE VIDA", fontsize=24)
    return doc


@pytest.fixture
def fake_vision(monkeypatch):
    calls = []

    def describe(data, context="", settings=None):
        calls.append(context)
        return f"# Pieza descrita {len(calls)}"

    monkeypatch.setattr(parsers.vision, "describe_image", describe)
    return calls


def test_auto_sends_only_graphic_pages_of_a_long_document():
    doc = _pdf([(LETTER, "text")] * 13 + [(LETTER, "art")])
    assert parsers.graphic_pages(doc, "auto") == [13]
    assert parsers.graphic_pages(doc, "off") == []
    assert parsers.graphic_pages(doc, "all") == list(range(14))


def test_short_pdf_in_poster_format_is_a_graphic_piece():
    poster = pymupdf.Rect(0, 0, 100 / 2.54 * 72, 70 / 2.54 * 72)  # 100 × 70 cm
    assert parsers.graphic_pages(_pdf([(poster, "text")]), "auto") == [0]
    assert parsers.graphic_pages(_pdf([(LETTER, "text")]), "auto") == []
    assert parsers.graphic_pages(_pdf([(pymupdf.paper_rect("a4-l"), "text")]), "auto") == []


def test_parse_pdf_merges_described_pages_in_order(fake_vision):
    doc = _pdf([(LETTER, "text"), (LETTER, "art"), (LETTER, "text")])
    parsed = parsers.parse_pdf(doc.tobytes(), "auto", "Guía técnica")
    assert [s.page for s in parsed.segments] == [1, 2, 3]
    assert parsed.segments[1].text == "# Pieza descrita 1"
    assert "alerta temprana" in parsed.segments[0].text
    assert len(fake_vision) == 1
    assert "Página 2 de «Guía técnica»" in fake_vision[0] and "MORRAL DE VIDA" in fake_vision[0]


def test_parse_pdf_off_never_calls_vision(fake_vision):
    parsed = parsers.parse_pdf(_pdf([(LETTER, "text"), (LETTER, "art")]).tobytes(), "off")
    assert fake_vision == [] and "MORRAL" in parsed.markdown


def test_presentation_locator():
    assert _locator("p. 3-4", "pptx") == "diap. 3-4"
    assert _locator("p. 2", "image") == "img. 2"
    assert _locator("p. 2", "pdf") == "p. 2"


@pytest.mark.skipif(not shutil.which("soffice"), reason="requiere LibreOffice")
def test_office_document_prints_to_pdf():
    import docx

    d = docx.Document()
    d.add_paragraph("Diapositiva de prueba: temporada de lluvias")
    buf = io.BytesIO()
    d.save(buf)
    pdf = parsers.office_to_pdf(buf.getvalue(), "prueba.docx")
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        assert "temporada de lluvias" in doc[0].get_text()


def test_presentation_describes_every_slide(monkeypatch, fake_vision):
    slides = _pdf([(pymupdf.Rect(0, 0, 960, 540), "text")] * 2).tobytes()
    monkeypatch.setattr(parsers, "office_to_pdf", lambda data, name: slides)
    parsed = parsers.parse_upload(b"pptx", "Charla diapiros.pptx")
    assert parsed.source_type == "pptx" and parsed.title_hint == "Charla diapiros"
    assert [s.page for s in parsed.segments] == [1, 2] and len(fake_vision) == 2



def _fake_figure_paragraph(partname: str, blob: bytes):
    rid = "rId1"
    blip = SimpleNamespace(get=lambda attr: rid)
    paragraph = SimpleNamespace(_p=SimpleNamespace(xpath=lambda q: [blip]))
    part = SimpleNamespace(partname=partname, blob=blob)
    document = SimpleNamespace(part=SimpleNamespace(related_parts={rid: part}))
    return paragraph, document


def test_metafile_figures_are_converted_or_skipped(monkeypatch):
    png = b"P" * (parsers.MIN_FIGURE_BYTES + 1)
    monkeypatch.setattr(parsers, "_soffice_convert", lambda data, name, fmt: png)
    assert parsers._docx_figures(*_fake_figure_paragraph("/word/media/image6.emf", b"emf")) == [("image6.png", png)]

    def fail(data, name, fmt):
        raise parsers.ParseError("no")

    monkeypatch.setattr(parsers, "_soffice_convert", fail)
    assert parsers._docx_figures(*_fake_figure_paragraph("/word/media/image6.wmf", b"wmf")) == []


def test_upsert_is_sent_in_batches(monkeypatch):
    from aula_sama.ingestion import indexer as ix_mod
    from aula_sama.models import SourceMetadata
    from aula_sama.models.documents import Chunk

    calls = []
    ix = ix_mod.Indexer.__new__(ix_mod.Indexer)
    ix.settings = SimpleNamespace(embedding_model="voyage-4")
    ix.collection = "c"
    monkeypatch.setattr(ix_mod.Indexer, "embed_documents", lambda self, texts: [[0.1, 0.2]] * len(texts))
    monkeypatch.setattr(ix_mod.Indexer, "ensure_collection", lambda self, dim: None)
    import numpy as np

    vec = SimpleNamespace(indices=np.array([1]), values=np.array([0.5]))
    ix.__dict__["sparse"] = SimpleNamespace(embed=lambda texts: [vec] * len(texts))
    ix.__dict__["qdrant"] = SimpleNamespace(upsert=lambda col, points, wait: calls.append(len(points)))
    n = ix_mod.UPSERT_BATCH * 2 + 5
    chunks = [Chunk(source_id="s", version=1, index=i, text=f"t{i}") for i in range(n)]
    assert ix.upsert(chunks, SourceMetadata(title="T"), "pdf", "") == n
    assert calls == [ix_mod.UPSERT_BATCH, ix_mod.UPSERT_BATCH, 5]
