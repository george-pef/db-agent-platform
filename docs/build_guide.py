"""
Builds docs/ARCHITECTURE_GUIDE.docx and .pdf from docs/ARCHITECTURE_GUIDE.md.
  .docx : python-docx (headings, tables, code blocks, lists; Word updates nothing by hand)
  .pdf  : markdown -> styled HTML -> headless Google Chrome

Run from the project root:  python3proj docs/build_guide.py
"""
import re
import subprocess
import tempfile
from pathlib import Path

import markdown
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SRC = Path("docs/ARCHITECTURE_GUIDE.md")
DOCX = SRC.with_suffix(".docx")
PDF = SRC.with_suffix(".pdf")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FONT, MONO = "Calibri", "Courier New"
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
INK = RGBColor(0x0F, 0x17, 0x2A)
MUTED = "F1F5F9"

INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\*[^*\s][^*]*?\*|\[[^\]]+\]\([^)]+\))")


def shade(el, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    el.append(shd)


def add_inline(par, text, size=None, bold=False, italic=False):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            add_inline(par, part[2:-2], size, True, italic)
        elif part.startswith("`") and part.endswith("`"):
            r = par.add_run(part[1:-1])
            r.font.name = MONO
            r.font.size = Pt((size or 11) - 1.5)
            r.bold = bold
        elif part.startswith("[") and "](" in part:
            add_inline(par, part[1:part.index("](")], size, bold, italic)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            add_inline(par, part[1:-1], size, bold, True)
        else:
            r = par.add_run(part)
            r.bold, r.italic = bold, italic
            if size:
                r.font.size = Pt(size)


def add_code(doc, lines):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.line_spacing = 1.0
    shade(p._p.get_or_add_pPr(), MUTED)
    for i, ln in enumerate(lines):
        r = p.add_run(ln)
        r.font.name = MONO
        r._r.get_or_add_rPr().rFonts.set(qn("w:cs"), MONO)
        r.font.size = Pt(6.5)
        if i < len(lines) - 1:
            r.add_break()


def set_cell_borders(table):
    pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), "CBD5E1")
        borders.append(e)
    pr.append(borders)


def add_table(doc, rows):
    n = len(rows[0])
    t = doc.add_table(rows=len(rows), cols=n)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_cell_borders(t)
    for i, row in enumerate(rows):
        for j, val in enumerate(row[:n]):
            c = t.cell(i, j)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            add_inline(p, val, size=9, bold=(i == 0))
            if i == 0:
                shade(c._tc.get_or_add_tcPr(), "DBEAFE")
    # full text width, columns proportional to their content
    weights = [max(max((len(r[j]) if j < len(r) else 0) for r in rows), 3) ** 0.6 for j in range(n)]
    total_w = Cm(16.6)
    t.autofit = False
    for j, w in enumerate(weights):
        width = int(total_w * w / sum(weights))
        for row in t.rows:
            row.cells[j].width = width
    # repeat the header row on every page
    tr = t.rows[0]._tr.get_or_add_trPr()
    tr.append(OxmlElement("w:tblHeader"))
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def build_docx(md):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    st = doc.styles["Normal"]
    st.font.name, st.font.size = FONT, Pt(11)
    st.element.rPr.rFonts.set(qn("w:cs"), FONT)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.15
    for name, size in (("Title", 24), ("Heading 1", 17), ("Heading 2", 13), ("Heading 3", 11.5)):
        h = doc.styles[name]
        h.font.name, h.font.size, h.font.bold = FONT, Pt(size), True
        h.font.color.rgb = BLUE if name != "Title" else INK
        h.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
            h.element.rPr.rFonts.attrib.pop(qn(attr), None)
        h.element.rPr.rFonts.set(qn("w:ascii"), FONT)
        h.element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
        h.element.rPr.rFonts.set(qn("w:cs"), FONT)

    lines = md.split("\n")
    i = 0
    first_h2 = True
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            i += 1
            block = []
            while not lines[i].startswith("```"):
                block.append(lines[i])
                i += 1
            add_code(doc, block)
        elif ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            rows = [split_row(ln)]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            add_table(doc, rows)
            continue
        elif ln.startswith("# "):
            doc.add_paragraph(ln[2:].strip(), style="Title")
        elif ln.startswith("## "):
            title = ln[3:].strip()
            if not first_h2 and title != "Περιεχόμενα":
                doc.add_page_break()
            first_h2 = False
            doc.add_heading(title, level=1)
        elif ln.startswith("### "):
            doc.add_heading(ln[4:].strip(), level=2)
        elif ln.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].startswith(">"):
                buf.append(lines[i].lstrip("> ").strip())
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            shade(p._p.get_or_add_pPr(), "EFF6FF")
            add_inline(p, " ".join(buf), italic=False)
            continue
        elif re.match(r"^\d+\.\s", ln):
            # numbers are written as text: Word's "List Number" would continue across separate lists
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.7)
            p.paragraph_format.first_line_indent = Cm(-0.7)
            p.paragraph_format.space_after = Pt(3)
            add_inline(p, _joined(lines, i).replace(". ", ".\t", 1))
            p.paragraph_format.tab_stops.add_tab_stop(Cm(0.7))
            i += _extra(lines, i)
        elif re.match(r"^\s*-\s", ln):
            style = "List Bullet 2" if ln.startswith("  ") else "List Bullet"
            add_inline(doc.add_paragraph(style=style), re.sub(r"^\s*-\s+", "", _joined(lines, i)))
            i += _extra(lines, i)
        elif ln.strip() == "---" or not ln.strip():
            pass
        else:
            buf = [ln.strip()]
            while (i + 1 < len(lines) and lines[i + 1].strip()
                   and not re.match(r"^(#|\||```|>|-\s|\d+\.\s|---)", lines[i + 1].strip())):
                i += 1
                buf.append(lines[i].strip())
            add_inline(doc.add_paragraph(), " ".join(buf))
        i += 1

    # page numbers in the footer
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), kind)
            run._r.append(f)
        else:
            t = OxmlElement("w:instrText")
            t.text = text
            run._r.append(t)
    doc.save(DOCX)


def _extra(lines, i):
    """Continuation lines of a list item (indented, not a new item)."""
    n = 0
    while (i + n + 1 < len(lines) and lines[i + n + 1].startswith("  ")
           and not re.match(r"^\s*-\s", lines[i + n + 1])):
        n += 1
    return n


def _joined(lines, i):
    return " ".join(l.strip() for l in lines[i:i + _extra(lines, i) + 1])


CSS = """
@page{size:A4;margin:20mm 18mm}
body{font-family:-apple-system,"Helvetica Neue",Arial,sans-serif;font-size:10.5pt;line-height:1.5;color:#0f172a}
h1{font-size:24pt;margin:0 0 10pt;letter-spacing:-.02em}
h2{font-size:16pt;color:#1d4ed8;margin:0 0 8pt;padding-bottom:4pt;border-bottom:1px solid #dbeafe;break-before:page;break-after:avoid}
h2:first-of-type{break-before:auto}
h3{font-size:12pt;color:#1d4ed8;margin:14pt 0 4pt;break-after:avoid}
hr{display:none}
table{border-collapse:collapse;width:100%;margin:8pt 0 12pt;font-size:9pt;break-inside:auto}
th{background:#dbeafe;text-align:left}
th,td{border:1px solid #cbd5e1;padding:4pt 6pt;vertical-align:top}
tr{break-inside:avoid}
thead{display:table-header-group}
code{font-family:Menlo,monospace;font-size:.86em;background:#f1f5f9;padding:0 2pt;border-radius:2pt}
pre{background:#f1f5f9;padding:8pt;border-radius:4pt;font-size:6.6pt;line-height:1.14;overflow:hidden;break-inside:avoid}
pre code{background:none;padding:0;font-size:inherit}
blockquote{margin:8pt 0;padding:6pt 10pt;background:#eff6ff;border-left:3pt solid #2563eb}
blockquote p{margin:0}
a{color:inherit;text-decoration:none}
"""


def build_pdf(md):
    # tables directly after a text line need a blank line for the markdown parser
    fixed = re.sub(r"([^\n|])\n(\|.+\|\n\|[\s:|-]+\|)", r"\1\n\n\2", md)
    fixed = re.sub(r"(\|\n)([^\n|])", r"\1\n\2", fixed)
    body = markdown.markdown(fixed, extensions=["tables", "fenced_code", "sane_lists", "toc"])
    html = f'<!doctype html><html lang="el"><meta charset="utf-8"><style>{CSS}</style><body>{body}</body></html>'
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF.resolve()}", f"file://{f.name}"],
                   check=True, capture_output=True, timeout=120)


if __name__ == "__main__":
    text = SRC.read_text(encoding="utf-8")
    build_docx(text)
    build_pdf(text)
    print("Written:", DOCX, PDF)
