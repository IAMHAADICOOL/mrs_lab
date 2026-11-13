# Helpers for building the report with python-docx.
# Text markup used in the strings: **bold**, *italic*, `code`.
# References are written as {fig:key}, {tab:key}, {sec:key}, {eq:key}; they are filled in on a second pass.
import io
import os
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BODY_FONT = 'Arial'
CODE_FONT = 'Courier New'
BLUE = RGBColor(0x1F, 0x38, 0x64)
GREY = RGBColor(0x59, 0x59, 0x59)
TEXT_WIDTH_CM = 17.0

plt.rcParams['mathtext.fontset'] = 'stix'


def _set_font(run_or_style, name, size=None, bold=None, italic=None, color=None):
    f = run_or_style.font
    f.name = name
    rpr = run_or_style._element.get_or_add_rPr() if hasattr(run_or_style, '_element') and hasattr(run_or_style._element, 'get_or_add_rPr') else None
    if rpr is not None:
        rfonts = rpr.find(qn('w:rFonts'))
        if rfonts is None:
            rfonts = OxmlElement('w:rFonts')
            rpr.append(rfonts)
        for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
            rfonts.set(qn(a), name)
    if size is not None:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    if color is not None:
        f.color.rgb = color


def _shade(paragraph_or_cell, fill):
    el = paragraph_or_cell._p.get_or_add_pPr() if hasattr(paragraph_or_cell, '_p') else paragraph_or_cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    el.append(shd)


def _cell_borders(cell, color='BFBFBF', sz=4, sides=('top', 'left', 'bottom', 'right'), val='single'):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn('w:tcBorders'))
    if borders is None:
        borders = OxmlElement('w:tcBorders')
        tcPr.append(borders)
    for s in ('top', 'left', 'bottom', 'right'):
        el = OxmlElement('w:' + s)
        if s in sides:
            el.set(qn('w:val'), val)
            el.set(qn('w:sz'), str(sz))
            el.set(qn('w:color'), color)
        else:
            el.set(qn('w:val'), 'nil')
        borders.append(el)


def _cell_margins(cell, top=40, bottom=40, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement('w:tcMar')
    for side, v in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        el = OxmlElement('w:' + side)
        el.set(qn('w:w'), str(v))
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tcPr.append(mar)


def _set_col_widths(table, widths_cm):
    table.autofit = False
    tblPr = table._tbl.tblPr
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)
    grid = table._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn('w:gridCol'))):
        gc.set(qn('w:w'), str(int(widths_cm[i] * 567)))
    for row in table.rows:
        for i, c in enumerate(row.cells):
            c.width = Cm(widths_cm[i])


def _no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:cantSplit')
    trPr.append(el)


class Ctx:
    def __init__(self, labels=None):
        self.doc = Document()
        self.labels = labels or {}
        self.new_labels = {}
        self.n = {'fig': 0, 'tab': 0, 'eq': 0, 'lst': 0}
        self.h = [0, 0, 0]
        self._setup()

    # ------------------------------------------------------------------ document setup
    def _setup(self):
        d = self.doc
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2.0)
        sec.top_margin, sec.bottom_margin = Cm(1.9), Cm(1.9)
        st = d.styles['Normal']
        _set_font(st, BODY_FONT, size=10)
        st.paragraph_format.space_after = Pt(5)
        st.paragraph_format.line_spacing = 1.12
        for name, size, before, after in (('Heading 1', 14.5, 13, 4), ('Heading 2', 11.5, 9, 3), ('Heading 3', 10.5, 7, 2)):
            h = d.styles[name]
            _set_font(h, BODY_FONT, size=size, bold=True, color=BLUE)
            h.paragraph_format.space_before = Pt(before)
            h.paragraph_format.space_after = Pt(after)
            h.paragraph_format.keep_with_next = True
        lb = d.styles['List Bullet']
        _set_font(lb, BODY_FONT, size=10)
        lb.paragraph_format.space_after = Pt(2)
        cp = d.core_properties
        cp.author = 'MRS lab group'
        cp.title = 'MRS Lab 1 and Lab 2 report'
        cp.comments = ''
        cp.last_modified_by = ''
        # footer with page number
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = fp.add_run('Multi-Robot Systems, laboratory exercises 1 and 2    |    page ')
        _set_font(r, BODY_FONT, size=8, color=GREY)
        r2 = fp.add_run()
        _set_font(r2, BODY_FONT, size=8, color=GREY)
        for kind, text in (('begin', None), (None, 'PAGE'), ('end', None)):
            if kind:
                el = OxmlElement('w:fldChar')
                el.set(qn('w:fldCharType'), kind)
            else:
                el = OxmlElement('w:instrText')
                el.set(qn('xml:space'), 'preserve')
                el.text = text
            r2._r.append(el)

    # ------------------------------------------------------------------ references
    def expand(self, text):
        def sub(m):
            kind, key = m.group(1), m.group(2)
            val = self.labels.get(kind + ':' + key)
            if val is None:
                return '??'
            return {'fig': 'Figure ', 'tab': 'Table ', 'sec': 'Section ', 'eq': 'equation (', 'lst': 'Listing '}[kind] + val + (')' if kind == 'eq' else '')
        return re.sub(r'\{(fig|tab|sec|eq|lst):([A-Za-z0-9_]+)\}', sub, text)

    def _runs(self, p, text, size=None, color=None, italic=None, bold=None):
        text = self.expand(text)
        parts = re.split(r'(\*\*.+?\*\*|`.+?`|\*[^*\s][^*]*?\*|_\{[^}]*\}|\^\{[^}]*\})', text)
        for part in parts:
            if not part:
                continue
            if part.startswith('**') and part.endswith('**') and len(part) > 4:
                r = p.add_run(part[2:-2])
                _set_font(r, BODY_FONT, size=size, bold=True, color=color, italic=italic)
            elif part.startswith('`') and part.endswith('`') and len(part) > 2:
                r = p.add_run(part[1:-1])
                _set_font(r, CODE_FONT, size=(size or 10) - 0.5, color=color)
            elif (part.startswith('_{') or part.startswith('^{')) and part.endswith('}'):
                inner = part[2:-1]
                it = inner.startswith('*') and inner.endswith('*') and len(inner) > 2
                r = p.add_run(inner[1:-1] if it else inner)
                _set_font(r, BODY_FONT, size=size, italic=True if it else italic, color=color, bold=bold)
                if part.startswith('_'):
                    r.font.subscript = True
                else:
                    r.font.superscript = True
            elif part.startswith('*') and part.endswith('*') and len(part) > 2:
                r = p.add_run(part[1:-1])
                _set_font(r, BODY_FONT, size=size, italic=True, color=color, bold=bold)
            else:
                r = p.add_run(part)
                _set_font(r, BODY_FONT, size=size, color=color, italic=italic, bold=bold)

    # ------------------------------------------------------------------ text blocks
    def heading(self, level, label, text):
        if level == 1:
            self.h = [self.h[0] + 1, 0, 0]
            num = f'{self.h[0]}'
        elif level == 2:
            self.h[1] += 1
            self.h[2] = 0
            num = f'{self.h[0]}.{self.h[1]}'
        else:
            self.h[2] += 1
            num = f'{self.h[0]}.{self.h[1]}.{self.h[2]}'
        self.new_labels['sec:' + label] = num
        p = self.doc.add_heading(level=level)
        r = p.add_run(f'{num}  {text}')
        _set_font(r, BODY_FONT, size={1: 14.5, 2: 11.5, 3: 10.5}[level], bold=True, color=BLUE)
        return p

    def unnumbered_heading(self, text, level=1):
        p = self.doc.add_heading(level=level)
        r = p.add_run(text)
        _set_font(r, BODY_FONT, size={1: 14.5, 2: 11.5, 3: 10.5}[level], bold=True, color=BLUE)
        return p

    def p(self, text, align=None, space_after=None, keep_next=False, size=None, italic=None, color=None):
        para = self.doc.add_paragraph()
        self._runs(para, text, size=size, italic=italic, color=color)
        if align == 'center':
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif align == 'justify':
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if space_after is not None:
            para.paragraph_format.space_after = Pt(space_after)
        if keep_next:
            para.paragraph_format.keep_with_next = True
        return para

    def bullets(self, items):
        for it in items:
            para = self.doc.add_paragraph(style='List Bullet')
            self._runs(para, it)

    def page_break(self):
        self.doc.add_page_break()

    # ------------------------------------------------------------------ equations
    def equation(self, key, latex, size=12.5):
        self.n['eq'] += 1
        n = self.n['eq']
        self.new_labels['eq:' + key] = str(n)
        path = os.path.join(HERE, 'eq', f'{key}.png')
        fig = plt.figure(figsize=(0.1, 0.1))
        fig.text(0, 0, '$' + latex + '$', fontsize=size, color='#111111')
        fig.savefig(path, dpi=300, bbox_inches='tight', pad_inches=0.04, transparent=True)
        plt.close(fig)
        w_px, _ = Image.open(path).size
        width_cm = w_px / 300 * 2.54
        para = self.doc.add_paragraph()
        para.paragraph_format.space_before = Pt(2)
        para.paragraph_format.space_after = Pt(4)
        ts = para.paragraph_format.tab_stops
        ts.add_tab_stop(Cm(TEXT_WIDTH_CM / 2), WD_TAB_ALIGNMENT.CENTER)
        ts.add_tab_stop(Cm(TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
        para.add_run('\t')
        para.add_run().add_picture(path, width=Cm(min(width_cm, 15.5)))
        r = para.add_run(f'\t({n})')
        _set_font(r, BODY_FONT, size=10)
        return para

    # ------------------------------------------------------------------ figures and tables
    def _caption(self, kind, key, text, keep_with_prev=False):
        self.n[kind] += 1
        n = self.n[kind]
        self.new_labels[kind + ':' + key] = str(n)
        cap = self.doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_before = Pt(2)
        cap.paragraph_format.space_after = Pt(8)
        r = cap.add_run(('Figure ' if kind == 'fig' else 'Table ') + f'{n}. ')
        _set_font(r, BODY_FONT, size=9, bold=True, color=GREY)
        self._runs(cap, text, size=9, color=GREY)
        return cap

    def figure(self, key, path, caption, width_cm=14.0):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.keep_with_next = True
        para.paragraph_format.space_after = Pt(0)
        para.add_run().add_picture(path, width=Cm(width_cm))
        self._caption('fig', key, caption)

    def figure_row(self, key, paths, caption, widths_cm=None, subcaptions=None):
        """Two or more pictures side by side with one caption."""
        k = len(paths)
        widths_cm = widths_cm or [TEXT_WIDTH_CM / k - 0.3] * k
        t = self.doc.add_table(rows=1, cols=k)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        _set_col_widths(t, [TEXT_WIDTH_CM / k] * k)
        _no_split(t.rows[0])
        for i, pth in enumerate(paths):
            c = t.rows[0].cells[i]
            _cell_borders(c, sides=())
            _cell_margins(c, 0, 0, 30, 30)
            para = c.paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_after = Pt(0)
            para.paragraph_format.keep_with_next = True
            para.add_run().add_picture(pth, width=Cm(widths_cm[i]))
            if subcaptions:
                sp = c.add_paragraph()
                sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                sp.paragraph_format.space_after = Pt(0)
                r = sp.add_run(subcaptions[i])
                _set_font(r, BODY_FONT, size=8.5, italic=True, color=GREY)
        self._caption('fig', key, caption)

    def table(self, key, caption, headers, rows, widths_cm, align=None, size=8.5, header_fill='DCE6F2', bold_first_col=False):
        """caption above the table (usual for tables)."""
        self.n['tab'] += 1
        n = self.n['tab']
        self.new_labels['tab:' + key] = str(n)
        cap = self.doc.add_paragraph()
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.space_before = Pt(6)
        cap.paragraph_format.space_after = Pt(3)
        r = cap.add_run(f'Table {n}. ')
        _set_font(r, BODY_FONT, size=9, bold=True, color=GREY)
        self._runs(cap, caption, size=9, color=GREY)
        t = self.doc.add_table(rows=1 + len(rows), cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        _set_col_widths(t, widths_cm)
        align = align or ['l'] * len(headers)
        for ri, row in enumerate([headers] + rows):
            _no_split(t.rows[ri])
            for ci, val in enumerate(row):
                c = t.rows[ri].cells[ci]
                _cell_borders(c)
                _cell_margins(c)
                para = c.paragraphs[0]
                para.paragraph_format.space_after = Pt(0)
                para.paragraph_format.line_spacing = 1.0
                if len(rows) <= 8 and ri < len(rows):
                    para.paragraph_format.keep_with_next = True
                if align[ci] == 'c':
                    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                elif align[ci] == 'r':
                    para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                if ri == 0:
                    _shade(c, header_fill)
                    self._runs(para, str(val), size=size, bold=True)
                else:
                    self._runs(para, str(val), size=size, bold=True if (bold_first_col and ci == 0) else None)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(2)
        sp.paragraph_format.line_spacing = 0.6
        return t

    def placeholder(self, what, where=None, size_note=None):
        """A box that marks a screenshot or other item still to be added."""
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        _set_col_widths(t, [TEXT_WIDTH_CM - 1.0])
        _no_split(t.rows[0])
        c = t.rows[0].cells[0]
        _shade(c, 'FFF4CE')
        _cell_borders(c, color='C9A227', sz=8, val='dashed')
        _cell_margins(c, 90, 90, 140, 140)
        para = c.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_after = Pt(2)
        r = para.add_run('SCREENSHOT TO ADD')
        _set_font(r, BODY_FONT, size=9, bold=True, color=RGBColor(0x7A, 0x5C, 0x00))
        p2 = c.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(0)
        self._runs(p2, what, size=9)
        if size_note:
            p3 = c.add_paragraph()
            p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p3.paragraph_format.space_after = Pt(0)
            self._runs(p3, size_note, size=8.5, color=GREY, italic=True)
        return t

    def placeholder_figure(self, key, what, caption, size_note=None):
        self.placeholder(what, size_note=size_note)
        self._caption('fig', key, caption)

    def code(self, lines, size=7.5):
        """Code block: monospace, light grey background. `lines` is a list of strings."""
        first = True
        for ln in lines:
            para = self.doc.add_paragraph()
            pf = para.paragraph_format
            pf.space_after = Pt(0)
            pf.line_spacing = 1.0
            pf.left_indent = Cm(0.25)
            _shade(para, 'F3F4F6')
            ppr = para._p.get_or_add_pPr()
            bdr = OxmlElement('w:pBdr')
            left = OxmlElement('w:left')
            left.set(qn('w:val'), 'single')
            left.set(qn('w:sz'), '12')
            left.set(qn('w:space'), '4')
            left.set(qn('w:color'), '8EA9DB')
            bdr.append(left)
            ppr.append(bdr)
            r = para.add_run(ln.replace('\t', '    ') if ln else ' ')
            _set_font(r, CODE_FONT, size=size)
            first = False
        gap = self.doc.add_paragraph()
        gap.paragraph_format.space_after = Pt(2)
        gap.paragraph_format.line_spacing = 0.5

    def listing(self, key, caption, lines, size=7.5):
        """Caption above, then a code block."""
        self.n['lst'] += 1
        n = self.n['lst']
        self.new_labels['lst:' + key] = str(n)
        cap = self.doc.add_paragraph()
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.space_before = Pt(4)
        cap.paragraph_format.space_after = Pt(2)
        r = cap.add_run(f'Listing {n}. ')
        _set_font(r, BODY_FONT, size=9, bold=True, color=GREY)
        self._runs(cap, caption, size=9, color=GREY)
        self.code(lines, size=size)

    def save(self, path):
        self.doc.save(path)


def extract_function(path, name, drop_docstring=True, drop_comments=True, start_marker=None, end_marker=None):
    """Return the lines of function `name` from a source file. Optionally cut between two marker substrings."""
    lines = open(path).read().split('\n')
    start = None
    for i, ln in enumerate(lines):
        if re.match(r'\s*def ' + re.escape(name) + r'\(', ln):
            start = i
            break
    if start is None:
        raise ValueError('function not found: ' + name)
    indent = len(lines[start]) - len(lines[start].lstrip())
    end = len(lines)
    for j in range(start + 1, len(lines)):
        ln = lines[j]
        if ln.strip() and (len(ln) - len(ln.lstrip())) <= indent:
            end = j
            break
    body = lines[start:end]
    while body and not body[-1].strip():
        body.pop()
    if start_marker or end_marker:
        s = 0
        e = len(body)
        if start_marker:
            s = next(i for i, ln in enumerate(body) if start_marker in ln)
        if end_marker:
            e = next(i for i, ln in enumerate(body) if end_marker in ln and i > s)
        body = body[s:e]
    out = []
    in_doc = False
    for k, ln in enumerate(body):
        s = ln.strip()
        if drop_docstring and (s.startswith('"""') and k <= 2 or in_doc):
            if s.startswith('"""') and s.count('"""') >= 2 and not in_doc:
                continue
            if s.startswith('"""') and not in_doc:
                in_doc = True
                continue
            if '"""' in s and in_doc:
                in_doc = False
                continue
            continue
        if drop_comments and s.startswith('#'):
            continue
        out.append(ln)
    # strip trailing inline comments is not done: code stays as written
    # remove blank-line runs
    cleaned = []
    for ln in out:
        if not ln.strip() and cleaned and not cleaned[-1].strip():
            continue
        cleaned.append(ln)
    # de-indent
    ind = min((len(l) - len(l.lstrip()) for l in cleaned if l.strip()), default=0)
    return [l[ind:] if l.strip() else '' for l in cleaned]
