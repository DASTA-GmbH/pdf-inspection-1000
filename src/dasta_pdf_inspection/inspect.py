"""Measure four features in the exercise PDFs without reading their labels."""

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

# Stroke operators draw the separating rules in these templates.
_NEUTRAL = {b"BT", b"ET", b"Tf", b"Td", b"Tm", b"TD", b"T*", b"TL",
            b"RG", b"G", b"w", b"m", b"l", b"S"}


def _linear(value):
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _on_white(rgb):
    luminance = sum(weight * _linear(v) for weight, v in zip((0.2126, 0.7152, 0.0722), rgb))
    return 1.05 / (luminance + 0.05)


def _minimum(page):
    """Assume bare white paper. Abstain on operators outside our subset."""
    stream = page.get_contents()
    if stream is None:
        return None
    rgb = (0.0, 0.0, 0.0)
    stack, ratios = [], []
    for args, op in stream.operations:
        if op == b"q":
            stack.append(rgb)
        elif op == b"Q":
            if not stack:
                return None
            rgb = stack.pop()
        elif op in (b"rg", b"g"):
            rgb = tuple(float(v) for v in args) * (3 if op == b"g" else 1)
            if len(rgb) != 3 or any(not 0 <= v <= 1 for v in rgb):
                return None
        elif op in (b"Tj", b"TJ"):
            strings = args[0] if op == b"TJ" else args
            if any(isinstance(v, (str, bytes)) and v.strip() for v in strings):
                ratios.append(_on_white(rgb))
        elif op not in _NEUTRAL:
            return None
    return min(ratios) if ratios and not stack else None


def _measure(data):
    reader = PdfReader(BytesIO(data), strict=True)
    if reader.is_encrypted:
        raise ValueError("Encrypted documents are outside this exercise")
    notes, minima, texts = [], [], []
    for number, page in enumerate(reader.pages, 1):
        annotations = page["/Annots"] if "/Annots" in page else []
        for ref in annotations:
            annot = ref.get_object()
            if annot.get("/Subtype") == "/Text" and str(annot.get("/Contents", "")).strip():
                notes.append(number)
                break
        minima.append(_minimum(page))
        texts.append(page.extract_text() or "")
    measurable = bool(minima) and None not in minima
    low_pages = [n for n, value in enumerate(minima, 1) if value is not None and value < 4.5]
    author = (reader.metadata or {}).get("/Author", "")
    report = {
        "pages": len(minima),
        "observed": {
            "author": bool(str(author).strip()),
            "note": bool(notes),
            "attachment": any(True for _ in reader.attachment_list),
            "low_contrast": bool(low_pages) if measurable else None,
        },
        "note_pages": notes,
        "low_contrast_pages": low_pages if measurable else None,
        "min_ratio": round(min(minima), 4) if measurable else None,
    }
    return report, texts


def inspect_pdf(source: str | Path | bytes) -> dict:
    """Read trusted exercise bytes or a local path. Return flags and page evidence."""
    data = source if isinstance(source, bytes) else Path(source).read_bytes()
    report, _ = _measure(data)
    return report
