"""Fabrique de CV PDF SYNTHÉTIQUES, en mémoire (aucun PDF n'est versionné : *.pdf est ignoré).

Source : data/eval/cv/<id>.cv.json (texte inventé). Sert aux tests et à scripts/eval_cv.py.
Mises en page : une colonne, deux colonnes, bandeau latéral, tableau, design chargé,
PDF « brut » (accents œ et €, que les polices de base de fpdf2 ne savent pas écrire),
PDF image seule (simule un scan).
"""

import io
import json
from pathlib import Path
from typing import Any

from fpdf import FPDF
from PIL import Image, ImageDraw

EVAL_DIR = Path(__file__).resolve().parents[3] / "data" / "eval" / "cv"
# fpdf2 (polices de base) n'écrit que le latin-1 : on remplace les rares signes hors latin-1.
_LATIN1 = str.maketrans({"–": "-", "—": "-", "•": "-", "’": "'", "œ": "oe", "€": "EUR"})


def _l1(text: str) -> str:
    return text.translate(_LATIN1)


def load_specs(subset: str | None = None) -> list[dict[str, Any]]:
    """subset : « tuning » (jeu de réglage), « test » (jeu gelé) ou None (les deux)."""
    folders = [subset] if subset else ["tuning", "test"]
    return [
        json.loads(p.read_text(encoding="utf-8"))
        for folder in folders
        for p in sorted((EVAL_DIR / folder).glob("*.cv.json"))
    ]


def load_expected(cv_id: str) -> dict[str, Any]:
    for folder in ("tuning", "test"):
        path = EVAL_DIR / folder / f"{cv_id}.expected.json"
        if path.exists():
            data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
            return data
    raise FileNotFoundError(cv_id)


def build_pdf(spec: dict[str, Any]) -> bytes:
    layout = spec["layout"]
    if layout == "raw_winansi":
        return _raw_pdf(spec)
    if layout == "image_only":
        return _image_pdf(spec)
    return _fpdf_pdf(spec)


def _col_writer(pdf: FPDF, x: float, width: float, size: float = 10) -> Any:
    def write(text: str, *, bold: bool = False, gap: float = 0, white: bool = False) -> None:
        pdf.set_x(x)
        pdf.set_font("Helvetica", "B" if bold else "", size + (1 if bold else 0))
        pdf.set_text_color(*((255, 255, 255) if white else (20, 20, 20)))
        pdf.multi_cell(width, 5, _l1(text), new_x="LMARGIN", new_y="NEXT")
        if gap:
            pdf.ln(gap)

    return write


def _fpdf_pdf(spec: dict[str, Any]) -> bytes:
    layout = spec["layout"]
    pdf = FPDF(format="A4", unit="mm")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.set_margins(10, 10, 10)
    pdf.add_page()
    header = spec["header"]
    sections = spec["sections"]

    if layout in ("sidebar", "sidebar_full"):
        pdf.set_fill_color(230, 230, 235)
        pdf.rect(0, 0, 68, 297, style="F")  # bandeau latéral gris sur toute la hauteur
        # Les titres du bandeau sont en tête de la colonne gauche ; l'en-tête y est aussi.
        left = _col_writer(pdf, 6, 58, 9)
        right = _col_writer(pdf, 75, 125, 10)
        left(header[0], bold=True, gap=2)
        if layout == "sidebar_full":  # variante : toutes les lignes d'en-tête dans le bandeau
            for ln in header[1:]:
                left(ln)
        pdf.set_y(pdf.get_y())
        y_left = pdf.get_y()
        for s in (x for x in sections if x["column"] == 0):
            pdf.set_y(y_left)
            left(s["title"], bold=True)
            for ln in s["lines"]:
                left(ln)
            y_left = pdf.get_y() + 3
        y_right = 12.0
        for s in (x for x in sections if x["column"] == 1):
            pdf.set_y(y_right)
            right(s["title"], bold=True)
            for ln in s["lines"]:
                right(ln)
            y_right = pdf.get_y() + 3
        return bytes(pdf.output())

    if layout == "design":
        pdf.set_fill_color(30, 60, 120)
        pdf.rect(0, 0, 210, 38, style="F")  # grand bandeau de couleur avec texte blanc
        write = _col_writer(pdf, 10, 190)
        pdf.set_y(10)
        write(header[0], bold=True, white=True)
        for ln in header[1:]:
            write(ln, white=True)
        pdf.set_y(44)
        for s in sections:
            pdf.set_fill_color(255, 140, 60)
            pdf.rect(10, pdf.get_y() + 1, 3, 5, style="F")
            pdf.set_x(15)
            write(s["title"], bold=True)
            for ln in s["lines"]:
                write(ln)
            pdf.ln(3)
        return bytes(pdf.output())

    if layout == "two_columns":
        write_full = _col_writer(pdf, 10, 95)
        write_full(header[0], bold=True)
        for ln in header[1:]:
            write_full(ln)
        top = pdf.get_y() + 4
        for col, x in ((0, 10), (1, 112)):
            w = _col_writer(pdf, x, 88)
            pdf.set_y(top)
            for s in (x for x in sections if x["column"] == col):
                w(s["title"], bold=True)
                for ln in s["lines"]:
                    w(ln)
                pdf.ln(3)
        return bytes(pdf.output())

    # single, table
    write = _col_writer(pdf, 10, 190)
    write(header[0], bold=True)
    for ln in header[1:]:
        write(ln)
    pdf.ln(3)
    for s in sections:
        write(s["title"], bold=True)
        if layout == "table" and s["title"].startswith("COMP"):
            pdf.set_font("Helvetica", size=10)
            with pdf.table(first_row_as_headings=False) as table:
                for ln in s["lines"]:
                    row = table.row()
                    for cell in ln.split("|"):
                        row.cell(_l1(cell))
            pdf.ln(2)
            continue
        for ln in s["lines"]:
            write(ln)
        pdf.ln(3)
    return bytes(pdf.output())


def _raw_pdf(spec: dict[str, Any]) -> bytes:
    """PDF minimal écrit à la main : police Helvetica + WinAnsiEncoding (couvre œ, é, €)."""
    lines: list[tuple[str, int]] = [(spec["header"][0], 14), *[(h, 10) for h in spec["header"][1:]]]
    for s in spec["sections"]:
        lines.append(("", 6))
        lines.append((s["title"], 11))
        lines.extend((ln, 10) for ln in s["lines"])
    ops = ["BT"]
    y = 800.0
    for text, size in lines:
        y -= size + 3
        data = text.encode("cp1252", errors="replace")
        esc = data.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
        ops.append(f"/F1 {size} Tf 1 0 0 1 40 {y:.1f} Tm ".encode() + b"(" + esc + b") Tj")  # type: ignore[arg-type]
    ops.append("ET")
    stream = b"\n".join(o if isinstance(o, bytes) else o.encode() for o in ops)
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, start=1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    return out.getvalue()


def _image_pdf(spec: dict[str, Any]) -> bytes:
    """Page avec seulement une image du texte (comme un CV scanné) : aucun texte extractible."""
    img = Image.new("RGB", (794, 1123), "white")
    draw = ImageDraw.Draw(img)
    y = 40
    for s in spec["sections"]:
        for text in [s["title"], *s["lines"]]:
            draw.text((40, y), _l1(text), fill="black")
            y += 18
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    pdf = FPDF(format="A4", unit="mm")
    pdf.add_page()
    pdf.image(buf, x=0, y=0, w=210)
    return bytes(pdf.output())


def get_matcher() -> Any:
    """Détecteur de compétences chargé depuis le vrai dictionnaire (pour les tests de service)."""
    from app.adapters.cv.skills import SkillMatcher, load_skills_file

    return SkillMatcher(load_skills_file(EVAL_DIR.parents[1] / "skills_dictionary.json"))
