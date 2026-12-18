"""Convert docs/summary.md to a 2-page Word file (uploads to Google Docs as-is).

Handles the subset of Markdown used in summary.md: # / ## headings, paragraphs,
- bullets, pipe tables, **bold**, *italic*, `code`, [links](url) and
![Figure N. caption](path "width in inches") figures.
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
SRC = HERE / "summary.md"
OUT = HERE / "summary_1.18_trust_layer.docx"

NAVY = RGBColor(0x0C, 0x23, 0x4B)


def add_link(p, text, url, size):
    """Real hyperlink run, so the link stays clickable after upload to Google Docs."""
    rid = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
    r = OxmlElement("w:r"); rpr = OxmlElement("w:rPr")
    for tag, val in (("w:color", "1F5FBF"), ("w:u", "single"), ("w:sz", str(int(size * 2)))):
        e = OxmlElement(tag); e.set(qn("w:val"), val); rpr.append(e)
    r.append(rpr); t = OxmlElement("w:t"); t.text = text; r.append(t); h.append(r)
    p._p.append(h)


def add_runs(p, text, size=9.5):
    for part in re.split(r"(\[[^\]]+\]\([^)]+\)|\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)", text):
        if not part:
            continue
        m = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", part)
        if m:
            add_link(p, m.group(1), m.group(2), size)
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("*"):
            r = p.add_run(part[1:-1]); r.italic = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1]); r.font.name = "Consolas"
        else:
            r = p.add_run(part)
        r.font.size = Pt(size)


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Inches(0.7)
    sec.top_margin = sec.bottom_margin = Inches(0.6)
    st = doc.styles["Normal"]
    st.font.name = "Calibri"; st.font.size = Pt(9.5)
    st.paragraph_format.space_after = Pt(2)
    st.paragraph_format.line_spacing = 1.0

    lines = SRC.read_text(encoding="utf-8").splitlines()
    i, para = 0, []
    fig_done = False

    def flush():
        nonlocal para
        if para:
            p = doc.add_paragraph()
            add_runs(p, " ".join(para))
            para = []

    while i < len(lines):
        ln = lines[i].rstrip()
        m = re.match(r'!\[(.*)\]\((\S+)(?: "([\d.]+)")?\)', ln)
        if m:
            flush()
            cap_text, path, width = m.group(1), m.group(2), float(m.group(3) or 6.5)
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.add_run().add_picture(str((HERE / path).resolve()), width=Inches(width))
            num, _, rest = cap_text.partition(". ")
            cap = doc.add_paragraph()
            add_runs(cap, f"**{num}.** {rest}", size=8)
            i += 1
            continue
        if ln.startswith("# "):
            flush()
            p = doc.add_paragraph(); r = p.add_run(ln[2:]); r.bold = True
            r.font.size = Pt(14); r.font.color.rgb = NAVY
        elif ln.startswith("## "):
            flush()
            p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(ln[3:]); r.bold = True; r.font.size = Pt(11); r.font.color.rgb = NAVY
        elif ln.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells):
                    rows.append(cells)
                i += 1
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.style = "Light Grid Accent 1"
            for r_, row in enumerate(rows):
                for c_, cell in enumerate(row):
                    cp = t.cell(r_, c_).paragraphs[0]
                    add_runs(cp, cell if r_ else f"**{cell}**" if cell else "", size=8.5)
                    cp.paragraph_format.keep_with_next = r_ < len(rows) - 1  # never split the table
            continue
        elif ln.startswith("- "):
            flush()
            text = ln[2:]
            while i + 1 < len(lines) and lines[i + 1].startswith("  "):
                i += 1; text += " " + lines[i].strip()
            p = doc.add_paragraph(style="List Bullet"); add_runs(p, text)
        elif ln.strip() == "":
            flush()
        else:
            para.append(ln.strip())
        i += 1
    flush()
    cp = doc.core_properties
    cp.title, cp.author, cp.comments = "Can we trust the atoms? Ask the shot noise.", "", ""
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
