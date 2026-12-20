# -*- coding: utf-8 -*-
"""reportlab 渲染器：把 tools/generate_report.py 生成的 DOCX 直接排版为 PDF。

不依赖 Microsoft Word COM（本机 Word 自动化曾被“无法创建工作文件”弹窗阻塞）。
按 DOCX 正文顺序读取段落、图片与表格，使用系统微软雅黑 / Consolas 字体并子集嵌入，
保证中文可复制、可检索，架构图、ER 图与真实截图原样嵌入。

用法：
    from docx_pdf_reportlab import export_pdf_with_reportlab
    export_pdf_with_reportlab(docx_path, pdf_path)
"""
from __future__ import annotations

import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph as RLParagraph,
    Spacer,
    Table as RLTable,
    TableStyle,
)

FONT_DIR = Path("C:/Windows/Fonts")
EMU_PER_PT = 12700.0
TWIPS_PER_PT = 20.0

BODY_FONT = "YaHei"
BODY_BOLD = "YaHei-Bold"
CODE_FONT = "Consolas"
CODE_BOLD = "Consolas-Bold"


# ---------------------------------------------------------------- 字体与工具
def _register_fonts():
    if BODY_FONT in pdfmetrics.getRegisteredFontNames():
        return
    pdfmetrics.registerFont(TTFont(BODY_FONT, str(FONT_DIR / "msyh.ttc"), subfontIndex=0))
    pdfmetrics.registerFont(TTFont(BODY_BOLD, str(FONT_DIR / "msyhbd.ttc"), subfontIndex=0))
    pdfmetrics.registerFont(TTFont(CODE_FONT, str(FONT_DIR / "consola.ttf")))
    pdfmetrics.registerFont(TTFont(CODE_BOLD, str(FONT_DIR / "consolab.ttf")))
    pdfmetrics.registerFontFamily(
        BODY_FONT, normal=BODY_FONT, bold=BODY_BOLD, italic=BODY_FONT, boldItalic=BODY_BOLD
    )
    pdfmetrics.registerFontFamily(
        CODE_FONT, normal=CODE_FONT, bold=CODE_BOLD, italic=CODE_FONT, boldItalic=CODE_BOLD
    )


def _pt(length, default=None):
    """python-docx Length(EMU) -> pt。"""
    if length is None:
        return default
    return length / EMU_PER_PT


def _alignment(value):
    return {1: TA_CENTER, 2: TA_RIGHT, 3: TA_JUSTIFY}.get(value, TA_LEFT)


def _hex(color, default=None):
    if color is None:
        return default
    s = str(color).strip().lstrip("#")
    if len(s) != 6:
        return default
    return "#" + s.upper()


# ---------------------------------------------------------------- 行内标记
def _code_spaces(text):
    """保留代码缩进与行内多空格：行首空格全部转 &nbsp;，行内连续空格保留一个可断行空格。"""
    text = text.replace("\t", "    ")
    out = ""
    m = re.match(r"^ +", text)
    if m:
        out = "&nbsp;" * len(m.group(0))
        text = text[len(m.group(0)):]
    esc = escape(text)
    esc = re.sub(r" {2,}", lambda mm: "&nbsp;" * (len(mm.group(0)) - 1) + " ", esc)
    return out + esc


def _run_markup(run, default_size, default_color, default_bold, code=False, scale=1.0):
    """把一个 w:r 转成 reportlab Paragraph 的行内标记。"""
    parts = []
    for ch in run._r:
        tag = ch.tag.split("}")[1]
        if tag == "t":
            txt = ch.text or ""
            parts.append(_code_spaces(txt) if code else escape(txt))
        elif tag == "br":
            if ch.get(qn("w:type")) == "page":
                continue
            parts.append("<br/>")
        elif tag == "tab":
            parts.append("&nbsp;" * 4)
    text = "".join(parts)
    if not text:
        return ""
    size = (run.font.size.pt if run.font.size is not None else default_size) * scale
    bold = run.bold if run.bold is not None else default_bold
    col = None
    if run.font.color is not None and run.font.color.type is not None:
        col = _hex(run.font.color.rgb)
    color = col or default_color
    is_code = (run.font.name or "") == "Consolas"
    if is_code:
        face = CODE_BOLD if bold else CODE_FONT
        # Consolas 不含中日韩字形：非 ASCII 片段回退到微软雅黑（与 Word 的字体回退一致）
        text = re.sub(
            r"[^\x00-\x7F]+",
            lambda m: '<font name="%s">%s</font>' % (BODY_BOLD if bold else BODY_FONT, m.group(0)),
            text,
        )
    else:
        face = BODY_BOLD if bold else BODY_FONT
    return '<font name="%s" size="%g" color="%s">%s</font>' % (face, size, color, text)


# ---------------------------------------------------------------- 段落
def _has_page_break(p_el):
    for br in p_el.findall(".//" + qn("w:br")):
        if br.get(qn("w:type")) == "page":
            return True
    return False


def _image_flowables(p_el, doc, avail_w):
    """段落内的内嵌图片 -> reportlab Image（按 DOCX 的 EMU 尺寸与段落间距放置）。"""
    out = []
    pf = Paragraph(p_el, doc).paragraph_format
    sb = _pt(pf.space_before, 0.0)
    sa = _pt(pf.space_after, 0.0)
    for drawing in p_el.findall(".//" + qn("w:drawing")):
        blip = drawing.find(".//" + qn("a:blip"))
        ext = drawing.find(".//" + qn("wp:extent"))
        if blip is None or ext is None:
            continue
        rid = blip.get(qn("r:embed"))
        part = doc.part.related_parts.get(rid)
        if part is None:
            continue
        w = int(ext.get("cx")) / EMU_PER_PT
        h = int(ext.get("cy")) / EMU_PER_PT
        if w > avail_w:
            h = h * avail_w / w
            w = avail_w
        img = Image(io.BytesIO(part.blob), width=w, height=h)
        img.hAlign = "CENTER"
        if sb:
            out.append(Spacer(1, sb))
        out.append(img)
        if sa:
            out.append(Spacer(1, sa))
    return out


def _is_caption(p):
    text = p.text.strip()
    if not (text.startswith("图 ") or text.startswith("表 ")):
        return False
    sizes = [r.font.size.pt for r in p.runs if r.font.size is not None]
    return bool(sizes) and max(sizes) <= 9.5 and p.paragraph_format.alignment == 1


def _fit_scale(p, avail_w, max_size, default_bold, align):
    """居中短行（如封面说明）若按原字号略超版心，则等比微缩，避免越出页边距。"""
    text = p.text.strip()
    if avail_w is None or align != TA_CENTER or not text or len(text) > 80:
        return 1.0
    if any((r.font.name or "") == "Consolas" for r in p.runs):
        return 1.0
    w = pdfmetrics.stringWidth(text, BODY_BOLD if default_bold else BODY_FONT, max_size)
    if avail_w * 0.995 < w < avail_w * 1.15:
        return avail_w * 0.985 / w
    return 1.0


def _render_paragraph(p, doc, avail_w=None):
    """返回该段落对应的 flowable 列表（普通段落 / 空行 / 分页 / 带下边框的一级标题）。"""
    p_el = p._p
    st = p.style
    st_pf = st.paragraph_format
    pf = p.paragraph_format

    def pick(a, b, default=None):
        return a if a is not None else (b if b is not None else default)

    if _has_page_break(p_el) and not p.text.strip():
        return [PageBreak()]

    default_size = st.font.size.pt if st.font.size is not None else 10.5
    col = st.font.color.rgb if (st.font.color is not None and st.font.color.type is not None) else None
    default_color = _hex(col, "#1F2937")
    default_bold = bool(st.font.bold)

    # 段落实际字号以 run 的显式字号为准（未显式设置时才回退到样式字号）
    run_sizes = [r.font.size.pt for r in p.runs if r.font.size is not None]
    max_size = max(run_sizes) if run_sizes else default_size
    align = _alignment(pick(pf.alignment, st_pf.alignment))
    scale = _fit_scale(p, avail_w, max_size, default_bold, align)
    parts = []
    for r in p.runs:
        parts.append(_run_markup(r, default_size, default_color, default_bold, scale=scale))
    markup = "".join(parts).strip()

    ls = pick(pf.line_spacing, st_pf.line_spacing)
    if isinstance(ls, float):
        leading = max_size * 1.2 * ls
    elif ls is not None:
        leading = ls.pt
    else:
        leading = max_size * 1.5
    max_size *= scale
    leading *= scale

    sb = _pt(pick(pf.space_before, st_pf.space_before, 0))
    sa = _pt(pick(pf.space_after, st_pf.space_after, 0))

    if not markup:
        return [Spacer(1, max(leading + sb + sa, 4))]

    fi = _pt(pick(pf.first_line_indent, st_pf.first_line_indent, 0))
    li = _pt(pick(pf.left_indent, st_pf.left_indent, 0))
    if fi < 0 and not li:
        li = -fi
    keep_next = bool(pick(pf.keep_with_next, st_pf.keep_with_next, False))

    # 一级标题底部的橙色分隔线（来自 w:pBdr/w:bottom）
    rule = None
    pPr = p_el.find(qn("w:pPr"))
    if pPr is not None:
        bdr = pPr.find(qn("w:pBdr"))
        if bdr is not None:
            bottom = bdr.find(qn("w:bottom"))
            if bottom is not None and bottom.get(qn("w:val")) not in (None, "none", "nil"):
                rule = (
                    max(0.25, int(bottom.get(qn("w:sz"), "8")) / 8.0),
                    _hex(bottom.get(qn("w:color")), "#E8742A"),
                )

    style = ParagraphStyle(
        "p",
        fontName=BODY_FONT,
        fontSize=max_size,
        leading=leading,
        textColor=colors.HexColor(default_color),
        alignment=align,
        firstLineIndent=fi,
        leftIndent=li,
        spaceBefore=sb,
        spaceAfter=(0 if rule else sa),
        keepWithNext=keep_next,
        wordWrap="CJK",
        splitLongWords=1,
        allowWidows=1,
        allowOrphans=1,
    )
    para = RLParagraph(markup, style)
    if rule:
        return [
            para,
            HRFlowable(width="100%", thickness=rule[0], color=colors.HexColor(rule[1]),
                       spaceBefore=2, spaceAfter=sa, hAlign="LEFT"),
        ]
    return [para]


# ---------------------------------------------------------------- 表格
def _cell_fill(tc):
    tcPr = tc.find(qn("w:tcPr"))
    if tcPr is None:
        return None
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        return None
    fill = shd.get(qn("w:fill"))
    if not fill or fill.lower() in ("auto", "none"):
        return None
    return _hex(fill)


def _cell_valign(tc):
    tcPr = tc.find(qn("w:tcPr"))
    if tcPr is None:
        return None
    v = tcPr.find(qn("w:vAlign"))
    return v.get(qn("w:val")) if v is not None else None


def _cell_flowables(cell):
    flows = []
    paras = cell.paragraphs
    is_code = any((r.font.name or "") == "Consolas" for p in paras for r in p.runs)
    for p in paras:
        runs = p.runs
        sizes = [r.font.size.pt for r in runs if r.font.size is not None]
        max_size = max(sizes) if sizes else 9.0
        parts = []
        for r in runs:
            parts.append(_run_markup(r, max_size, "#1F2937", False, code=is_code))
        markup = "".join(parts).strip()
        if is_code:
            style = ParagraphStyle(
                "code", fontName=CODE_FONT, fontSize=max_size, leading=max_size * 1.52,
                textColor=colors.HexColor("#1F2937"), wordWrap="CJK", splitLongWords=1,
                spaceBefore=0, spaceAfter=0, allowWidows=1, allowOrphans=1,
            )
            flows.append(RLParagraph(markup or "&nbsp;", style))
        else:
            align = _alignment(p.paragraph_format.alignment)
            style = ParagraphStyle(
                "cell", fontName=BODY_FONT, fontSize=max_size, leading=max_size * 1.5,
                textColor=colors.HexColor("#1F2937"), wordWrap="CJK", splitLongWords=1,
                alignment=align, spaceBefore=0, spaceAfter=0, allowWidows=1, allowOrphans=1,
            )
            flows.append(RLParagraph(markup or "&nbsp;", style))
    if not flows:
        flows.append(RLParagraph("&nbsp;", ParagraphStyle("empty", fontName=BODY_FONT, fontSize=9, leading=12)))
    return flows


def _row_is_header(row):
    trPr = row._tr.find(qn("w:trPr"))
    if trPr is None:
        return False
    h = trPr.find(qn("w:tblHeader"))
    return h is not None and h.get(qn("w:val"), "true") not in ("0", "false")


def _render_table(tbl, doc, avail_w):
    tblEl = tbl._tbl
    tblPr = tblEl.find(qn("w:tblPr"))
    has_style = tblPr.find(qn("w:tblStyle")) is not None

    grid = tblEl.find(qn("w:tblGrid"))
    col_w = [int(g.get(qn("w:w"))) / TWIPS_PER_PT for g in grid.findall(qn("w:gridCol"))]
    total = sum(col_w)
    if total > avail_w:
        col_w = [w * avail_w / total for w in col_w]

    border_color, border_w = "#D9E2E8", 0.5
    b = tblPr.find(qn("w:tblBorders"))
    if b is not None:
        e = b.find(qn("w:top"))
        if e is not None and e.get(qn("w:color")):
            border_color = _hex(e.get(qn("w:color")), border_color)
            border_w = max(0.25, int(e.get(qn("w:sz"), "4")) / 8.0)

    mar = {"top": 3.5, "left": 5.5, "bottom": 3.5, "right": 5.5}
    m = tblPr.find(qn("w:tblCellMar"))
    if m is not None:
        for side in mar:
            e = m.find(qn("w:" + side))
            if e is not None and e.get(qn("w:type")) == "dxa":
                mar[side] = int(e.get(qn("w:w"))) / TWIPS_PER_PT

    rows = tbl.rows

    # 封面三色强调条：无边框、无文字、带底色的单行表
    if (not has_style and len(rows) == 1 and len(rows[0].cells) == len(col_w)
            and all(not c.text.strip() for c in rows[0].cells)
            and any(_cell_fill(c._tc) for c in rows[0].cells)):
        cmds = []
        for ci, c in enumerate(rows[0].cells):
            fill = _cell_fill(c._tc)
            if fill:
                cmds.append(("BACKGROUND", (ci, 0), (ci, 0), colors.HexColor(fill)))
        t = RLTable([["" for _ in col_w]], colWidths=col_w, rowHeights=[5], hAlign="CENTER")
        t.setStyle(TableStyle(cmds))
        return t

    data, cmds = [], []
    for ri, row in enumerate(rows):
        row_cells = []
        for ci, cell in enumerate(row.cells):
            tc = cell._tc
            fill = _cell_fill(tc)
            if fill:
                cmds.append(("BACKGROUND", (ci, ri), (ci, ri), colors.HexColor(fill)))
            v = _cell_valign(tc)
            cmds.append(("VALIGN", (ci, ri), (ci, ri),
                         {"center": "MIDDLE", "bottom": "BOTTOM"}.get(v, "TOP")))
            row_cells.append(_cell_flowables(cell))
        data.append(row_cells)

    base = [
        ("LEFTPADDING", (0, 0), (-1, -1), mar["left"]),
        ("RIGHTPADDING", (0, 0), (-1, -1), mar["right"]),
        ("TOPPADDING", (0, 0), (-1, -1), mar["top"]),
        ("BOTTOMPADDING", (0, 0), (-1, -1), mar["bottom"]),
    ]
    if has_style:
        base.append(("GRID", (0, 0), (-1, -1), border_w, colors.HexColor(border_color)))
    t = RLTable(data, colWidths=col_w, repeatRows=(1 if _row_is_header(rows[0]) else 0),
                hAlign="CENTER", splitByRow=1)
    t.setStyle(TableStyle(base + cmds))
    return t


# ---------------------------------------------------------------- 主流程
def _footer_text(page_no):
    return "SK3017 Python Web 企业级项目开发 · 课程设计报告 · 个人记账本　　第 %d 页" % page_no


def export_pdf_with_reportlab(docx_path, pdf_path):
    """读取 docx_path，按原顺序排版并写出 pdf_path；返回页数。"""
    _register_fonts()
    doc = Document(str(docx_path))
    sec = doc.sections[0]
    pw, ph = sec.page_width / EMU_PER_PT, sec.page_height / EMU_PER_PT
    ml, mr = sec.left_margin / EMU_PER_PT, sec.right_margin / EMU_PER_PT
    mt, mb = sec.top_margin / EMU_PER_PT, sec.bottom_margin / EMU_PER_PT
    frame_w = pw - ml - mr
    frame_h = ph - mt - mb

    def on_page(canvas, doc_template):
        canvas.saveState()
        canvas.setFont(BODY_FONT, 8.5)
        canvas.setFillColor(colors.HexColor("#7C8594"))
        canvas.drawCentredString(pw / 2.0, 32, _footer_text(canvas.getPageNumber()))
        canvas.restoreState()

    out_pdf = Path(pdf_path)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    pdf = BaseDocTemplate(
        str(out_pdf), pagesize=(pw, ph), leftMargin=ml, rightMargin=mr, topMargin=mt, bottomMargin=mb,
        title="课程设计报告：个人记账本（收支管理 + 图表统计）",
        author="SK3017 Python Web 企业级项目开发 课程设计",
        subject="小橘记账本 · Flask REST API + JWT + MySQL 8 + Vue 3 + ECharts",
        keywords="SK3017; Flask; JWT; MySQL; Vue 3; ECharts; 课程设计",
        creator="tools/generate_report.py + tools/docx_pdf_reportlab.py (reportlab)",
    )
    frame = Frame(ml, mb, frame_w, frame_h, id="body",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    pdf.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=on_page)])

    story = []
    children = [c for c in doc.element.body.iterchildren() if c.tag in (qn("w:p"), qn("w:tbl"))]
    i = 0
    while i < len(children):
        child = children[i]
        if child.tag == qn("w:tbl"):
            story.append(Spacer(1, 3))
            story.append(_render_table(Table(child, doc), doc, frame_w))
            story.append(Spacer(1, 5))
            i += 1
            continue
        p = Paragraph(child, doc)
        images = _image_flowables(child, doc, frame_w)
        if images:
            cap = None
            if i + 1 < len(children) and children[i + 1].tag == qn("w:p"):
                nxt = Paragraph(children[i + 1], doc)
                if _is_caption(nxt):
                    cap = _render_paragraph(nxt, doc, frame_w)
                    i += 1
            if cap:
                story.append(KeepTogether(images + [Spacer(1, 2)] + cap))
            else:
                story.extend(images)
        else:
            story.extend(_render_paragraph(p, doc, frame_w))
        i += 1

    pdf.build(story)
    return pdf.page


if __name__ == "__main__":
    import sys

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "docs" / "课程设计报告.docx"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else src.with_suffix(".pdf")
    pages = export_pdf_with_reportlab(src, dst)
    print("pdf:", dst, dst.stat().st_size, "bytes,", pages, "pages")
