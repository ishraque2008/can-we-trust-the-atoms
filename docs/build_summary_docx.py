"""Convert docs/summary.md to a 2-page Word file (uploads to Google Docs as-is).

Handles the subset of Markdown used in summary.md: # / ## headings, paragraphs,
- bullets, pipe tables, **bold**. Inserts figure 1 after the results table.
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
SRC = HERE / "summary.md"
FIG = HERE.parent / "figures" / "fig1_trust_layer.png"
OUT = HERE / "summary_1.18_trust_layer.docx"

NAVY = RGBColor(0x0C, 0x23, 0x4B)


def add_runs(p, text, size=9.5):
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)", text):
        if not part:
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
        if ln.startswith("# "):
            flush()
            p = doc.add_paragraph(); r = p.add_run(ln[2:]); r.bold = True
            r.font.size = Pt(14); r.font.color.rgb = NAVY
        elif ln.startswith("## "):
            flush()
            p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(5)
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
            if not fig_done and FIG.exists():
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.add_run().add_picture(str(FIG), width=Inches(4.25))
                cap = doc.add_paragraph()
                add_runs(cap, "**Figure 1.** (a) Failure rate among accepted images vs coverage, raw finder, 4,848 test images. "
                              "(b) Images passing F1 ≥ 0.8 per dose level. (c) Mean position error vs the Cramér-Rao bound "
                              "(grey: physically impossible). (d) Experimental image: 'false' detections are unlabelled edge columns.",
                         size=8.5)
                fig_done = True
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
    fig2 = HERE.parent / "figures" / "fig2_enhancer_audit.png"
    if fig2.exists():
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(fig2), width=Inches(6.3))
        cap = doc.add_paragraph()
        add_runs(cap, "**Figure 2.** Enhancer audit, same fixed finder, 252 synthetic test images. (a) Mean image F1 per dose level. "
                      "(b) Mean position error divided by the Cramér-Rao bound; the dashed line is the physical limit.", size=8.5)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
