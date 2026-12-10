"""
docx_helpers.py - small layer over python-docx for consistent, classroom-
friendly Word documents (title page, TOC, headings, code blocks, callouts,
tables, figures).
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

IMG = Path(__file__).resolve().parent / "img"
NAVY = RGBColor(0x1B, 0x2A, 0x41)
AZURE = RGBColor(0x00, 0x5A, 0x9E)
GREY = RGBColor(0x5C, 0x6B, 0x7A)
CALLOUT = {
    "note": ("E8F1FB", "0078D4", "Note"),
    "tip": ("EAF5E5", "3D9A2B", "Tip"),
    "warning": ("FFF4E5", "D98C00", "Important"),
    "danger": ("FDECEC", "C62828", "Warning"),
    "lab": ("F2ECFB", "6B4FB3", "In this lab"),
}


def _shade(element, hex_fill: str):
    pr = element.get_or_add_tcPr() if element.tag.endswith("}tc") else element.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    pr.append(shd)


def _cell_borders(cell, color="BFC8D2", left_color=None, left_size=24):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        if edge == "left" and left_color:
            el.set(qn("w:sz"), str(left_size))
            el.set(qn("w:color"), left_color)
        else:
            el.set(qn("w:sz"), "4")
            el.set(qn("w:color"), color)
        borders.append(el)
    tcPr.append(borders)


def _field(paragraph, instr: str, placeholder: str = ""):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = instr
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = placeholder
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    for el in (fld_begin, instr_el, fld_sep, txt, fld_end):
        run._r.append(el)


INLINE = re.compile(r"(\*\*.+?\*\*|`.+?`|\*.+?\*)")


class Doc:
    def __init__(self, title: str, subtitle: str, audience: str, header: str):
        self.d = Document()
        self.title = title
        sec = self.d.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.orientation = WD_ORIENT.PORTRAIT
        for side in ("left_margin", "right_margin"):
            setattr(sec, side, Cm(2.2))
        sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)
        self._styles()
        self._title_page(title, subtitle, audience)
        # header / footer
        hp = sec.header.paragraphs[0]
        hp.text = header
        hp.style = self.d.styles["Header"]
        hp.runs[0].font.size = Pt(8.5)
        hp.runs[0].font.color.rgb = GREY
        sec.different_first_page_header_footer = True
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = fp.add_run("Page ")
        r.font.size = Pt(8.5)
        _field(fp, "PAGE", "1")

    # ---------------------------------------------------------------- styles
    def _styles(self):
        st = self.d.styles
        normal = st["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(11)
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
        normal.paragraph_format.space_after = Pt(6)
        normal.paragraph_format.line_spacing = 1.12
        spec = {"Title": (26, NAVY, 0, 6), "Heading 1": (18, AZURE, 18, 8),
                "Heading 2": (14, NAVY, 14, 6), "Heading 3": (12, AZURE, 10, 4)}
        for name, (size, color, before, after) in spec.items():
            s = st[name]
            s.font.name = "Calibri"
            rpr = s.element.get_or_add_rPr()
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = OxmlElement("w:rFonts")
                rpr.append(rfonts)
            for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                rfonts.set(qn(attr), "Calibri")
            for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if rfonts.get(qn(attr)) is not None:
                    del rfonts.attrib[qn(attr)]
            s.font.size = Pt(size)
            s.font.bold = True
            s.font.color.rgb = color
            s.paragraph_format.space_before = Pt(before)
            s.paragraph_format.space_after = Pt(after)
            s.paragraph_format.keep_with_next = True

    def _title_page(self, title, subtitle, audience):
        for _ in range(5):
            self.d.add_paragraph()
        p = self.d.add_paragraph(style="Title")
        p.add_run(title)
        p = self.d.add_paragraph()
        r = p.add_run(subtitle)
        r.font.size = Pt(15)
        r.font.color.rgb = AZURE
        p = self.d.add_paragraph()
        self._rule(p)
        for line in audience:
            q = self.d.add_paragraph()
            rr = q.add_run(line)
            rr.font.color.rgb = GREY
            rr.font.size = Pt(11)
        q = self.d.add_paragraph()
        rr = q.add_run(f"Version 1.0 · {date.today():%B %Y}")
        rr.font.color.rgb = GREY
        rr.font.size = Pt(10)
        self.page_break()
        cp = self.d.add_paragraph()
        cr = cp.add_run("Contents")
        cr.bold = True
        cr.font.size = Pt(18)
        cr.font.color.rgb = AZURE
        p = self.d.add_paragraph()
        _field(p, 'TOC \\o "1-2" \\h \\z \\u',
               "Right-click here and choose 'Update Field' to build the table of contents.")
        self.page_break()

    @staticmethod
    def _rule(p, color="0078D4"):
        pPr = p._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "12")
        bottom.set(qn("w:color"), color)
        bdr.append(bottom)
        pPr.append(bdr)

    # ---------------------------------------------------------------- blocks
    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def h1(self, text, toc=True):
        return self.d.add_heading(text, level=1)

    def h2(self, text):
        return self.d.add_heading(text, level=2)

    def h3(self, text):
        return self.d.add_heading(text, level=3)

    def _inline(self, p, text, size=None, color=None):
        for part in INLINE.split(text):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**"):
                r = p.add_run(part[2:-2])
                r.bold = True
            elif part.startswith("`") and part.endswith("`"):
                r = p.add_run(part[1:-1])
                r.font.name = "Consolas"
                r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(0xA3, 0x1F, 0x5B)
            elif part.startswith("*") and part.endswith("*") and len(part) > 2:
                r = p.add_run(part[1:-1])
                r.italic = True
            else:
                r = p.add_run(part)
            if size:
                r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color
        return p

    def p(self, text, size=None, color=None, align=None, after=None):
        p = self._inline(self.d.add_paragraph(), text, size, color)
        if align == "center":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if after is not None:
            p.paragraph_format.space_after = Pt(after)
        return p

    def labelled(self, label, text):
        p = self.d.add_paragraph()
        r = p.add_run(label + " ")
        r.bold = True
        r.font.color.rgb = AZURE
        self._inline(p, text)
        p.paragraph_format.space_after = Pt(4)
        return p

    def bullets(self, items, style="List Bullet"):
        for it in items:
            p = self.d.add_paragraph(style=style)
            self._inline(p, it)
            p.paragraph_format.space_after = Pt(2)

    def numbered(self, items):
        for i, it in enumerate(items, start=1):
            p = self.d.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.9)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(f"{i}.  ")
            r.bold = True
            self._inline(p, it)

    def code(self, text, title=None):
        if title:
            t = self.d.add_paragraph()
            r = t.add_run(title)
            r.bold = True
            r.font.size = Pt(9)
            r.font.color.rgb = GREY
            t.paragraph_format.space_after = Pt(0)
            t.paragraph_format.keep_with_next = True
        p = self.d.add_paragraph()
        _shade(p._p, "F3F5F8")
        pPr = p._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        for edge in ("top", "left", "bottom", "right"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4" if edge != "left" else "18")
            el.set(qn("w:space"), "4")
            el.set(qn("w:color"), "C9D2DC" if edge != "left" else "0078D4")
            bdr.append(el)
        pPr.append(bdr)
        p.paragraph_format.left_indent = Cm(0.25)
        p.paragraph_format.right_indent = Cm(0.25)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.0
        lines = text.strip("\n").split("\n")
        for i, line in enumerate(lines):
            r = p.add_run(line)
            r.font.name = "Consolas"
            r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
            r.font.size = Pt(8.8)
            if line.lstrip().startswith("#"):
                r.font.color.rgb = RGBColor(0x2E, 0x7D, 0x32)
            if i < len(lines) - 1:
                r.add_break()
        return p

    def callout(self, kind, text, title=None):
        fill, edge, default_title = CALLOUT[kind]
        t = self.d.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = t.rows[0].cells[0]
        cell.width = Cm(16.4)
        _shade(cell._tc, fill)
        _cell_borders(cell, color=fill, left_color=edge)
        p = cell.paragraphs[0]
        r = p.add_run((title or default_title) + ": ")
        r.bold = True
        r.font.color.rgb = RGBColor.from_string(edge)
        paragraphs = text if isinstance(text, list) else [text]
        self._inline(p, paragraphs[0])
        for extra in paragraphs[1:]:
            self._inline(cell.add_paragraph(), extra)
        for q in cell.paragraphs:
            q.paragraph_format.space_after = Pt(3)
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def table(self, headers, rows, widths=None, font=9.5, header_fill="1B2A41"):
        t = self.d.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.style = self.d.styles["Table Grid"]
        widths = widths or [16.4 / len(headers)] * len(headers)
        for i, h in enumerate(headers):
            c = t.rows[0].cells[i]
            c.width = Cm(widths[i])
            _shade(c._tc, header_fill)
            p = c.paragraphs[0]
            r = p.add_run(h)
            r.bold = True
            r.font.size = Pt(font)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        # repeat header row on each page
        trPr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        trPr.append(th)
        for ri, row in enumerate(rows):
            cells = t.add_row().cells
            for i, val in enumerate(row):
                cells[i].width = Cm(widths[i])
                if ri % 2 == 1:
                    _shade(cells[i]._tc, "F4F6F9")
                p = cells[i].paragraphs[0]
                self._inline(p, str(val), size=font)
                p.paragraph_format.space_after = Pt(1)
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def figure(self, name, width_cm=16.0, caption=None, path=None):
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path or (IMG / name)), width=Cm(width_cm))
        if caption:
            c = self.d.add_paragraph()
            c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = c.add_run(caption)
            r.italic = True
            r.font.size = Pt(9)
            r.font.color.rgb = GREY

    def term(self, number, name, definition, simple, example, lab, figure=None, fig_width=13):
        self.h2(f"{number}. {name}")
        self.labelled("Technical definition:", definition)
        self.labelled("In simple words:", simple)
        self.labelled("Real-world example:", example)
        if figure:
            self.figure(figure, fig_width)
        self.labelled("In this lab:", lab)

    def save(self, path: Path):
        self.d.core_properties.title = self.title
        self.d.core_properties.author = "Azure AI Infrastructure Lab"
        self.d.save(str(path))
