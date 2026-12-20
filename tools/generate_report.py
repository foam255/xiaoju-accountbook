# -*- coding: utf-8 -*-
"""生成《课程设计报告》DOCX、报告用架构图/ER 图，并导出 PDF。

用法（在 课设 目录下）：
    .venv\\Scripts\\python.exe tools\\generate_report.py            # 生成图表、DOCX，并用 reportlab 渲染 PDF
    .venv\\Scripts\\python.exe tools\\generate_report.py --no-pdf   # 仅生成图表与 DOCX
    .venv\\Scripts\\python.exe tools\\generate_report.py --word-pdf # 改用本机 Word COM 导出 PDF（可选，易受弹窗阻塞）

依赖：python-docx、Pillow、reportlab。PDF 由 tools/docx_pdf_reportlab.py 按 DOCX 排版直接渲染
（微软雅黑 / Consolas 子集嵌入，中文可复制可检索），不依赖 Microsoft Word；
只有显式传入 --word-pdf 时才调用本机 Word COM。
内容中的实测数字来自 2026-12-26 收尾真实 HTTP/MySQL 核对与 pytest 结果，文档与代码保持一致。
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PROJECT = Path(__file__).resolve().parents[1]
DOCS = PROJECT / "docs"
DIAG = DOCS / "diagrams"
SHOTS = PROJECT / "screenshots"
FONTS = Path("C:/Windows/Fonts")

# 配色（暖色扁平：米白底、橙色主强调、青绿辅色、深蓝/紫用于区分实体）
BG = "#FFF9F3"
INK = "#1F2937"
MUTED = "#5B6573"
TEAL = "#0F6B63"
ORANGE = "#D9651F"
ORANGE_D = "#9A3D0B"
GRAY_LINE = "#64748B"


def _font(size, bold=False):
    name = "msyhbd.ttc" if bold else "msyh.ttc"
    return ImageFont.truetype(str(FONTS / name), size=size, index=0)


def _arrow(draw, points, color=GRAY_LINE, width=4, head=15):
    draw.line(points, fill=color, width=width, joint="curve")
    (x1, y1), (x2, y2) = points[-2], points[-1]
    dx, dy = x2 - x1, y2 - y1
    length = max((dx * dx + dy * dy) ** 0.5, 1)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    base = (x2 - ux * head, y2 - uy * head)
    draw.polygon([(x2, y2), (base[0] + px * head * 0.55, base[1] + py * head * 0.55),
                  (base[0] - px * head * 0.55, base[1] - py * head * 0.55)], fill=color)


def _box(draw, xy, fill="#FFFFFF", outline="#F2A36B", width=3, radius=20, shadow=True):
    x1, y1, x2, y2 = xy
    if shadow:
        draw.rounded_rectangle((x1 + 6, y1 + 6, x2 + 6, y2 + 6), radius=radius, fill="#F1E6D8")
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_architecture(path):
    W, H = 1500, 860
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # 三个区域
    _box(d, (22, 28, 530, 838), fill="#FFF3E8", outline="#F0A36B", radius=26)
    _box(d, (620, 28, 1070, 838), fill="#EAF7F4", outline="#3FA79B", radius=26)
    _box(d, (1160, 28, 1482, 838), fill="#EEF3FB", outline="#6B8FD1", radius=26)
    d.text((276, 66), "浏览器 · 表现层（Vue 3 SPA）", font=_font(30, True), fill="#B45309", anchor="mm")
    d.text((845, 66), "Flask 应用 · 接口与业务层", font=_font(30, True), fill=TEAL, anchor="mm")
    d.text((1321, 66), "数据层", font=_font(30, True), fill="#264B8F", anchor="mm")

    def client_box(y1, y2, title, body):
        _box(d, (52, y1, 500, y2), outline="#F0A36B")
        d.text((276, y1 + 34), title, font=_font(28, True), fill=ORANGE_D, anchor="mm")
        if body:
            d.multiline_text((276, (y1 + 34 + y2) / 2 + 12), body, font=_font(25), fill=INK, anchor="mm", align="center", spacing=9)

    client_box(118, 262, "Vue 3 SPA · 7 个页面", "登录/注册 · 账单 · 新增/编辑\n统计图表 · 预算管理 · 分类管理")
    client_box(290, 398, "vue-router（history 模式）", "meta.auth 守卫 · 未知路径→/records")
    client_box(426, 574, "Axios 实例 · baseURL=/api", "请求拦截自动附带 Bearer token\n响应拦截：401 清 token 跳登录")
    client_box(602, 786, "ECharts 5 数据可视化", "分类占比环图 · 近 6 月收支柱图\n每日趋势折线图（联动更新）")

    def server_box(y1, y2, title, body):
        _box(d, (642, y1, 1048, y2), outline="#3FA79B")
        d.text((845, y1 + 32), title, font=_font(28, True), fill=TEAL, anchor="mm")
        d.multiline_text((845, (y1 + 32 + y2) / 2 + 11), body, font=_font(25), fill=INK, anchor="mm", align="center", spacing=9)

    server_box(108, 238, "静态托管 · frontend/dist", "/assets/* 按扩展名设置 MIME\n非 /api 路径 → 回退 index.html")
    server_box(266, 446, "/api Blueprint + JWT", "@jwt_required 校验令牌与过期\n参数校验 · 统一响应 JSON\n预算预警 · 用户数据隔离")
    server_box(476, 590, "SQLAlchemy 模型层", "User · Category\nTransaction · Budget")
    server_box(620, 786, "原生 SQL 统计（text()）", "SUM + GROUP BY 服务端聚合\n汇总 / 饼图 / 柱图 / 折线")

    # 数据库圆柱
    dx1, dy1, dx2, dy2 = 1196, 196, 1448, 722
    d.ellipse((dx1, dy1, dx2, dy1 + 62), fill="#D9E6FB", outline="#6B8FD1", width=4)
    d.rectangle((dx1, dy1 + 31, dx2, dy2 - 31), fill="#F5F8FE", outline="#6B8FD1", width=4)
    d.line((dx1, dy2 - 31, dx1, dy2 - 62), fill="#6B8FD1", width=4)
    d.line((dx2, dy2 - 31, dx2, dy2 - 62), fill="#6B8FD1", width=4)
    d.ellipse((dx1, dy2 - 62, dx2, dy2), fill="#F5F8FE", outline="#6B8FD1", width=4)
    d.text((1322, 300), "MySQL 8.0", font=_font(32, True), fill="#1E3A8A", anchor="mm")
    d.text((1322, 352), "sk3017_ledger", font=_font(25, True), fill="#264B8F", anchor="mm")
    d.multiline_text((1322, 540), "users\ncategories\ntransactions\nbudgets", font=_font(28), fill=INK, anchor="mm", align="center", spacing=22)
    d.text((1322, 672), "utf8mb4 · InnoDB", font=_font(23), fill=MUTED, anchor="mm")

    # 交互箭头
    _arrow(d, [(500, 500), (570, 500), (570, 360), (642, 360)], color="#D9651F", width=5)
    d.multiline_text((572, 556), "HTTP JSON\nBearer token", font=_font(23), fill=ORANGE_D, anchor="mm", align="center", spacing=6)
    _arrow(d, [(1048, 480), (1110, 480), (1110, 400), (1196, 400)], color=TEAL, width=5)
    d.multiline_text((1110, 540), "PyMySQL\n参数绑定", font=_font(23), fill=TEAL, anchor="mm", align="center", spacing=6)
    _arrow(d, [(642, 172), (540, 172), (540, 190), (500, 190)], color="#3B82F6", width=4)
    d.text((568, 142), "同源托管 SPA", font=_font(22), fill="#1D4ED8", anchor="mm")
    img.save(path)
    return path


def draw_er(path):
    W, H = 1500, 940
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    def entity(x, y, w, title, color, fields, row_h=38, header=58, title_size=30, field_size=21):
        h = header + len(fields) * row_h + 22
        _box(d, (x, y, x + w, y + h), fill="#FFFFFF", outline=color, width=3, radius=16, shadow=True)
        d.rounded_rectangle((x, y, x + w, y + header), radius=16, fill=color)
        d.rectangle((x, y + header - 18, x + w, y + header), fill=color)
        d.text((x + w / 2, y + header / 2), title, font=_font(title_size, True), fill="#FFFFFF", anchor="mm")
        cy = y + header + 24
        for f in fields:
            d.text((x + 20, cy), f, font=_font(field_size), fill=INK, anchor="lm")
            cy += row_h
        return (x, y, x + w, y + h)

    users = entity(40, 300, 390, "users（用户）", "#B45309",
                   ["id  PK  INT", "username  UK  VARCHAR(80)", "password_hash  VARCHAR(255)", "created_at  DATETIME"])
    cats = entity(545, 50, 440, "categories（分类）", "#0F6B63",
                  ["id  PK  INT", "user_id  FK → users.id", "name  VARCHAR(80)", "type  income | expense", "is_default  TINYINT(1)", "created_at  DATETIME"])
    txs = entity(545, 480, 460, "transactions（账单）", "#3B5BDB",
                 ["id  PK  INT", "user_id  FK → users.id", "category_id  FK → categories.id", "type  income | expense", "amount  DECIMAL(10,2) ≥ 0", "txn_date  DATE", "note  VARCHAR(255)", "created_at  DATETIME", "updated_at  DATETIME"])
    buds = entity(1090, 540, 370, "budgets（预算）", "#9C36B5",
                  ["id  PK  INT", "user_id  FK → users.id", "year_month  CHAR(7)（保留字）", "amount  DECIMAL(10,2) ≥ 0", "created_at  DATETIME", "updated_at  DATETIME"])

    _arrow(d, [(430, 330), (487, 330), (487, 190), (545, 190)], color="#B45309", width=4)
    d.text((450, 165), "1 : N 拥有", font=_font(24), fill="#7C2D12", anchor="ma")
    _arrow(d, [(430, 470), (487, 470), (487, 620), (545, 620)], color="#3B5BDB", width=4)
    d.text((450, 598), "1 : N 记录", font=_font(24), fill="#1E3A8A", anchor="ma")
    _arrow(d, [(225, 300), (225, 26), (1275, 26), (1275, 540)], color="#9C36B5", width=4)
    d.text((700, 4), "1 : N 设置预算（每个用户每月至多 1 条）", font=_font(24), fill="#6B21A8", anchor="ma")
    _arrow(d, [(765, 358), (765, 480)], color="#0F6B63", width=4)
    d.text((783, 419), "1 : N 归类（被账单引用时禁止删除分类）", font=_font(24), fill=TEAL, anchor="lm")
    d.text((40, 922), "PK 主键 · UK 唯一键 · FK 外键（user_id 均 ON DELETE CASCADE；transactions.category_id 不级联）", font=_font(21), fill=MUTED, anchor="lm")
    img.save(path)
    return path


# ----------------------------------------------------------------------------
# DOCX 辅助
# ----------------------------------------------------------------------------
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

CN_FONT = "微软雅黑"
MONO = "Consolas"


def _rgb(hexstr):
    return RGBColor.from_string(hexstr.lstrip("#"))


def style_run(run, size=10.5, bold=False, color=INK, font=CN_FONT, italic=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = _rgb(color)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), font)
    rfonts.set(qn("w:hAnsi"), font)
    rfonts.set(qn("w:eastAsia"), CN_FONT if font == MONO else font)


def add_inline(p, text, size=10.5, color=INK, bold=False, font=CN_FONT):
    """支持 **加粗** 的轻量内联格式。"""
    for part in re.split(r"(\*\*.+?\*\*)", text):
        if not part:
            continue
        is_b = part.startswith("**") and part.endswith("**") and len(part) > 4
        run = p.add_run(part[2:-2] if is_b else part)
        style_run(run, size=size, bold=(bold or is_b), color=color, font=font)


def shade(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def set_table_borders(table, color="D9E2E8", sz=4):
    tblpr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblpr.append(borders)


def set_cell_margins(table, top=70, bottom=70, left=110, right=110):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for edge, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr.append(mar)


def set_repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def set_row_cant_split(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trpr.append(el)


class Report:
    def __init__(self):
        self.doc = Document()
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.top_margin, sec.bottom_margin = Cm(2.1), Cm(2.0)
        sec.left_margin, sec.right_margin = Cm(2.3), Cm(2.3)
        sec.header_distance, sec.footer_distance = Cm(1.2), Cm(1.1)
        sec.different_first_page_header_footer = True
        self._setup_styles()
        self._setup_footer(sec)

    def _setup_styles(self):
        styles = self.doc.styles
        normal = styles["Normal"]
        normal.font.name = CN_FONT
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = _rgb(INK)
        rpr = normal.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.insert(0, rfonts)
        rfonts.set(qn("w:ascii"), CN_FONT)
        rfonts.set(qn("w:hAnsi"), CN_FONT)
        rfonts.set(qn("w:eastAsia"), CN_FONT)
        pf = normal.paragraph_format
        pf.line_spacing = 1.42
        pf.space_before = Pt(0)
        pf.space_after = Pt(4)
        for lvl, size, color, before, after in ((1, 16, TEAL, 14, 8), (2, 12.5, "#B45309", 10, 5), (3, 11, INK, 8, 4)):
            st = styles[f"Heading {lvl}"]
            st.font.name = CN_FONT
            st.font.size = Pt(size)
            st.font.bold = True
            st.font.color.rgb = _rgb(color)
            rpr = st.element.get_or_add_rPr()
            rfonts = rpr.find(qn("w:rFonts"))
            if rfonts is None:
                rfonts = OxmlElement("w:rFonts")
                rpr.insert(0, rfonts)
            rfonts.set(qn("w:ascii"), CN_FONT)
            rfonts.set(qn("w:hAnsi"), CN_FONT)
            rfonts.set(qn("w:eastAsia"), CN_FONT)
            pf = st.paragraph_format
            pf.space_before = Pt(before)
            pf.space_after = Pt(after)
            pf.line_spacing = 1.25
            pf.keep_with_next = True

    def _setup_footer(self, sec):
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style_run(fp.add_run("SK3017 Python Web 企业级项目开发 · 课程设计报告 · 个人记账本　　"), size=8.5, color="#7C8594")
        style_run(fp.add_run("第 "), size=8.5, color="#7C8594")
        run = fp.add_run()
        style_run(run, size=8.5, color="#7C8594")
        for tag, attr, val in (("w:fldChar", "w:fldCharType", "begin"), ("w:instrText", None, " PAGE "), ("w:fldChar", "w:fldCharType", "end")):
            el = OxmlElement(tag)
            if attr:
                el.set(qn(attr), val)
            else:
                el.set(qn("xml:space"), "preserve")
                el.text = val
            run._r.append(el)
        style_run(fp.add_run(" 页"), size=8.5, color="#7C8594")

    def h(self, text, level=1):
        p = self.doc.add_paragraph(style=f"Heading {level}")
        run = p.add_run(text)
        size = {1: 16, 2: 12.5, 3: 11}[level]
        color = {1: TEAL, 2: "#B45309", 3: INK}[level]
        style_run(run, size=size, bold=True, color=color)
        if level == 1:
            ppr = p._p.get_or_add_pPr()
            pbdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "10")
            bottom.set(qn("w:space"), "3")
            bottom.set(qn("w:color"), "E8742A")
            pbdr.append(bottom)
            ppr.append(pbdr)
        return p

    def p(self, text, indent=True, size=10.5, color=INK, align=None, before=0, after=4, bold=False):
        par = self.doc.add_paragraph()
        pf = par.paragraph_format
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.line_spacing = 1.42
        if indent:
            pf.first_line_indent = Pt(size * 2)
        if align == "center":
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_inline(par, text, size=size, color=color, bold=bold)
        return par

    def bullets(self, items, size=10.5, marker="•", after=3):
        for it in items:
            par = self.doc.add_paragraph()
            pf = par.paragraph_format
            pf.left_indent = Cm(0.75)
            pf.first_line_indent = Cm(-0.45)
            pf.space_before = Pt(0)
            pf.space_after = Pt(after)
            pf.line_spacing = 1.38
            style_run(par.add_run(marker + " "), size=size, color=ORANGE, bold=True)
            add_inline(par, it, size=size)

    def table(self, headers, rows, widths, size=9, header_fill=TEAL, zebra="F4FAF8", first_col_bold=False, header_color="FFFFFF"):
        n = len(headers)
        t = self.doc.add_table(rows=1, cols=n)
        t.style = self.doc.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        set_table_borders(t)
        set_cell_margins(t)
        hdr = t.rows[0]
        set_repeat_header(hdr)
        set_row_cant_split(hdr)
        for i, text in enumerate(headers):
            c = hdr.cells[i]
            c.width = Cm(widths[i])
            shade(c, header_fill)
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.2
            add_inline(p, text, size=size + 0.2, color=header_color, bold=True)
        for ri, row in enumerate(rows):
            r = t.add_row()
            set_row_cant_split(r)
            for ci, text in enumerate(row):
                c = r.cells[ci]
                c.width = Cm(widths[ci])
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if ri % 2 == 1:
                    shade(c, zebra)
                lines = str(text).split("\n")
                for li, line in enumerate(lines):
                    p = c.paragraphs[0] if li == 0 else c.add_paragraph()
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.line_spacing = 1.22
                    add_inline(p, line, size=size, bold=(first_col_bold and ci == 0))
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(2)
        sp.paragraph_format.line_spacing = 0.6
        return t

    def code(self, lines, size=8.3, caption=None):
        if caption:
            cp = self.doc.add_paragraph()
            cp.paragraph_format.space_before = Pt(2)
            cp.paragraph_format.space_after = Pt(1)
            cp.paragraph_format.keep_with_next = True
            style_run(cp.add_run(caption), size=9, bold=True, color=MUTED)
        t = self.doc.add_table(rows=1, cols=1)
        t.style = self.doc.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        set_table_borders(t, color="D7E1E8", sz=4)
        set_cell_margins(t, top=90, bottom=90, left=140, right=140)
        cell = t.cell(0, 0)
        cell.width = Cm(16.4)
        shade(cell, "F5F8FA")
        for i, line in enumerate(lines):
            p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            run = p.add_run(line if line else " ")
            style_run(run, size=size, color="#1F2937", font=MONO)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_before = Pt(0)
        sp.paragraph_format.space_after = Pt(3)
        sp.paragraph_format.line_spacing = 0.6

    def figure(self, path, width_cm, caption):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        cp = self.doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(8)
        style_run(cp.add_run(caption), size=9, color="#6B7280")

    def page_break(self):
        self.doc.add_page_break()


def build_cover(r):
    doc = r.doc
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(42); p.paragraph_format.space_after = Pt(4)
    style_run(p.add_run("SK3017  ·  PYTHON WEB 企业级项目开发"), size=13, bold=True, color=TEAL)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(26); p.paragraph_format.space_after = Pt(2)
    style_run(p.add_run("课程设计报告"), size=36, bold=True, color=INK)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(4)
    style_run(p.add_run("个人记账本（收支管理 + 图表统计）"), size=21, bold=True, color=ORANGE)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(18)
    style_run(p.add_run("路线 B  ·  题目三  ·  小橘记账本"), size=12, color=MUTED)
    # 分隔装饰
    t = doc.add_table(rows=1, cols=3); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    for i, (w, color) in enumerate(((5.0, "E8742A"), (4.0, "0F6B63"), (4.0, "F4B183"))):
        c = t.cell(0, i); c.width = Cm(w); shade(c, color)
        p = c.paragraphs[0]; p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 0.35
        p.add_run(" ")
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(10); sp.paragraph_format.line_spacing = 1.0
    # 信息表
    rows = [("课程名称", "Python Web 企业级项目开发"), ("课程代码", "SK3017"), ("实验报告名称", "课程设计"),
            ("设计题目", "路线 B 题目三：个人记账本（收支管理 + 图表统计）"), ("学生姓名", "待填写"), ("学　　号", "待填写"),
            ("教学班", "待填写"), ("递交日期", "待填写")]
    info = doc.add_table(rows=0, cols=2)
    info.alignment = WD_TABLE_ALIGNMENT.CENTER; info.autofit = False
    set_cell_margins(info, top=95, bottom=95, left=180, right=140)
    for label, value in rows:
        row = info.add_row()
        set_row_cant_split(row)
        c0, c1 = row.cells
        c0.width, c1.width = Cm(3.8), Cm(11.2)
        shade(c0, "FFF1E4"); c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER; c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p0 = c0.paragraphs[0]; p0.paragraph_format.space_after = Pt(0); p0.paragraph_format.line_spacing = 1.15
        add_inline(p0, label, size=11, color="#8A3C10", bold=True)
        p1 = c1.paragraphs[0]; p1.paragraph_format.space_after = Pt(0); p1.paragraph_format.line_spacing = 1.15
        add_inline(p1, value, size=11 if value != "待填写" else 11, color=INK if value != "待填写" else "9CA3AF", bold=(value != "待填写"))
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(34)
    style_run(p.add_run("Flask REST API  ·  JWT  ·  MySQL 8  ·  Vue 3  ·  Vite  ·  ECharts 5"), size=10.5, bold=True, color=TEAL)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before = Pt(8)
    style_run(p.add_run("说明：学生姓名、学号、教学班、递交日期由学生本人补填；本报告数据来自 2026-12-26 最终代码与真实运行结果。"), size=9, color=MUTED)
    r.page_break()


def build_report(diag_arch, diag_er, out_docx):
    r = Report()
    build_cover(r)

    # 一、项目背景与选题
    r.h("一、项目背景与选题")
    r.h("1.1 课程要求与选题", 2)
    r.p("本课程设计依据《Python Web 企业级项目开发》（SK3017）课程要求完成。课程设计选题为路线 B 题目三《个人记账本（收支管理 + 图表统计）》，应用命名为“小橘记账本”。选题覆盖了用户认证与权限、数据库设计、REST API、数据聚合统计、前端可视化与工程化测试等知识点，适合作为一门全栈 Web 课程的综合性实践。")
    r.p("本项目于 2026-12-26 在用户全权委托下由 AI 编程助手集中完成分析、设计、编码、测试、截图与文档；用户负责提出需求、做出选题与架构决策、提供本机 MySQL 环境并监督验收。项目始于读取课程设计资料后的方向讨论，最初以 Flask + MySQL + ECharts 的 Jinja2 混合渲染框架起步；当用户询问“前后端能分离吗”并在了解改造成本后明确表示“前后端分离吧”时，项目重构为 Flask REST API + JWT 与 Vue 3 SPA 的完全分离架构，并以此作为最终交付形态。")
    r.h("1.2 项目简介与建设目标", 2)
    r.p("小橘记账本面向个人用户，提供“注册登录 → 分类与预算设置 → 日常收支记账 → 筛选查询 → 图表统计 → 预算预警”的完整闭环。系统支持多用户，每个用户只能访问自己的分类、账单与预算；金额以 DECIMAL(10,2) 存储，后端以 Decimal 计算，避免浮点误差；统计由 MySQL 的 SUM 与 GROUP BY 完成；前端用 ECharts 5 渲染三张可联动的图表。")
    r.p("建设目标包括：① 实现完整、可用的记账业务；② 采用企业级常见的前后端分离 + Token 认证架构；③ 保证数据隔离、输入校验与异常处理；④ 通过自动化测试、真实 MySQL 核对与真实浏览器截图验证结果；⑤ 形成规范的设计文档、开发日志、调试记录、AI 协作记录与课程设计报告。")
    r.h("1.3 功能清单", 2)
    r.table(["模块", "基础必做", "加分扩展与实现情况"], [
        ["用户与认证", "注册、登录、退出；密码哈希存储", "JWT 无状态认证（HS256，24 小时）、Axios 拦截器自动附带 token、401 自动跳登录、路由守卫"],
        ["分类管理", "默认 13 个分类（8 支出 + 5 收入）；自定义分类新增", "默认分类受保护不可删除；被账单引用的分类禁止删除（409）；同类型重名拦截（409）"],
        ["账单管理", "新增、查看、编辑、删除；按月份/类型/分类筛选", "分页（每页 10 条）；日期与金额严格校验；分类与类型一致性校验；本人数据隔离"],
        ["统计图表", "收入/支出/结余汇总；分类占比、月度对比、每日趋势", "ECharts 5 环图 + 柱图 + 折线图三图联动；类型切换、分类下钻；服务端 SQL 聚合；近 6 个月与每日补零；空数据兜底"],
        ["预算预警", "月度预算设置与使用率", "normal / warning / over / unset 四态；已超预算进度条封顶；预算为 0 或未设置时不除零；剩余额度"],
        ["架构与交付", "可运行的 Web 应用与数据库", "完全前后端分离；Flask 托管构建后的 SPA（正确 MIME + 历史路由回退）；26 个自动化测试；5 张真实截图；一键报告脚本"],
        ["未实现项", "—", "账单/预算导出、修改密码、刷新令牌、用户注销接口（如实列为后续改进）"],
    ], [2.6, 5.2, 8.6], size=9, first_col_bold=True)

    # 二、系统架构
    r.h("二、系统架构与关键技术", 1)
    r.h("2.1 总体架构：前后端完全分离", 2)
    r.p("最终系统分为表现层、接口与业务层、数据层三部分。表现层为浏览器中的 Vue 3 单页应用，包含 7 个页面组件，由 vue-router 的 history 模式管理路由，路由守卫检查 localStorage 中的 token；Axios 实例以 /api 为基础路径，在请求拦截器中自动添加 Authorization: Bearer 头，在响应拦截器中解包数据并在 401 时清理 token 跳转登录页。ECharts 5 负责三张统计图。")
    r.p("接口与业务层为 Flask 应用：/api 蓝图提供 REST 接口，@jwt_required 校验令牌并取得用户 ID，所有查询附加 user_id 条件实现数据隔离；预算预警由 budget_info() 计算；统计由原生 SQL 在 MySQL 中完成。非 /api 请求由 Flask 托管 frontend/dist 的静态资源（/assets/* 按扩展名显式指定 MIME，避免模块脚本被浏览器拒绝），未知前端路由回退 index.html。数据层为 MySQL 8.0 的 sk3017_ledger 库，包含 4 张表。")
    r.figure(diag_arch, 16.4, "图 2-1  小橘记账本系统架构图（表现层 — 接口与业务层 — 数据层）")
    r.h("2.2 模块职责划分", 2)
    r.table(["模块 / 文件", "主要职责"], [
        ["run.py、app/__init__.py", "应用入口与工厂；加载 .env、初始化 db/JWT/CORS、注册蓝图；统一 400/401/404/405/500 JSON 错误；JWT 三种 401 文案；静态资源 MIME 与路径边界校验；SPA 路由回退"],
        ["app/api.py", "全部 REST 接口（认证、分类、账单、统计、预算）；统一响应 {code,msg,data}；uid() 取当前用户；validate_tx() 校验；summary() 月度汇总；统计三条 SQL"],
        ["app/models.py、app/utils.py", "4 个 ORM 模型（唯一约束、CHECK、组合索引、级联外键、scrypt 密码哈希）；月份/金额/日期解析、近 6 月序列、默认分类、预算预警算法"],
        ["database/schema.sql、seed.py", "纯 DDL（两库、四表、索引、约束）；seed 以固定随机种子 3017 生成 demo 用户、13 默认分类、近 6 月 72 笔账单、6 条预算"],
        ["frontend/src/", "http.js（Axios 拦截器）、router/index.js（8 条路由记录与守卫）、7 个视图组件（登录、注册、账单、账单表单、统计、预算、分类）、main.css 暖色扁平样式"],
        ["tests/、tools/", "tests：26 个 pytest 用例，每用例独立 SQLite 临时库；tools/generate_report.py：用 Pillow 绘制架构图/ER 图，用 python-docx 生成本报告并由 Word 导出 PDF"],
    ], [4.4, 12.0], size=9, first_col_bold=True)
    r.h("2.3 关键技术选型", 2)
    r.table(["层次", "技术及版本", "选用理由"], [
        ["后端", "Python 3.13.2、Flask 3.1.2、Flask-SQLAlchemy 3.1.1、SQLAlchemy 2.0.43、PyMySQL 1.1.1", "轻量、易于分层；ORM 处理常规 CRUD，原生 text() SQL 处理聚合；PyMySQL + cryptography 支持 MySQL 8 的 caching_sha2_password"],
        ["认证与安全", "Flask-JWT-Extended 4.7.1、Flask-Cors 6.0.1、Werkzeug scrypt、python-dotenv 1.1.1", "无状态 Token 适合前后端分离与跨端复用；CORS 仅放行本地开发端口；密码加盐哈希；环境变量与代码分离"],
        ["数据库", "MySQL 8.0.42（InnoDB、utf8mb4、utf8mb4_unicode_ci）", "事务与约束完善；支持 CHECK、组合索引、DECIMAL 精确金额；utf8mb4 完整支持中文"],
        ["前端", "Vue ^3.5.13、vue-router ^4.5.0、axios ^1.8.4、ECharts ^5.6.0", "组合式 API 局部状态足够本规模使用，无需额外状态库；ECharts 图表类型丰富、文档完善；手写 CSS 控制主题与响应式"],
        ["构建与测试", "Vite ^6.2.0、@vitejs/plugin-vue ^5.2.1、Node v26.12.1、pytest 8.4.2", "Vite 冷启动与构建快，支持 /api 代理；pytest 夹具为每个用例隔离 SQLite 临时库，运行约 6～7 秒"],
        ["文档与报告", "python-docx 1.2.0、Pillow 13.0.0、reportlab 4.4.3、本机 Microsoft Word、python-dateutil 2.9.0.post0", "图表绘制、DOCX 排版与 Word 原生 PDF 导出保证中文嵌入与可编辑性；dateutil 计算月份窗口"],
    ], [2.3, 6.2, 7.9], size=8.8, first_col_bold=True)

    # 三、数据库
    r.h("三、数据库设计", 1)
    r.h("3.1 概念结构与 ER 关系", 2)
    r.p("系统共 4 张表：users（用户）、categories（分类）、transactions（账单）、budgets（预算）。一个用户可以拥有多个分类、多笔账单和多条预算（每个自然月至多一条）；一个分类可以归类多笔账单；账单的 category_id 引用 categories.id，且账单 type 必须与分类 type 一致。ORM 未声明 relationship()，关联通过外键与显式过滤/JOIN 完成。删除用户时其分类、账单、预算级联删除；分类被账单引用时接口禁止删除，默认分类不可删除。")
    r.figure(diag_er, 16.4, "图 3-1  数据库 ER 关系图（4 张表、主外键与基数）")
    r.h("3.2 四张表的字段与约束", 2)
    r.table(["表名", "字段（类型 / 约束 / 说明）"], [
        ["users\n（用户表）", "id INT PK AUTO_INCREMENT；username VARCHAR(80) NOT NULL UNIQUE；password_hash VARCHAR(255) NOT NULL（Werkzeug scrypt 哈希，形如 scrypt:...，不存明文）；created_at DATETIME NOT NULL"],
        ["categories\n（分类表）", "id INT PK AUTO_INCREMENT；user_id INT NOT NULL，FK → users.id ON DELETE CASCADE；name VARCHAR(80) NOT NULL；type ENUM('income','expense') NOT NULL；is_default TINYINT(1) NOT NULL DEFAULT 0；created_at DATETIME NOT NULL；唯一约束 uq_category_user_type_name(user_id, type, name)"],
        ["transactions\n（账单表）", "id INT PK AUTO_INCREMENT；user_id INT NOT NULL，FK → users.id ON DELETE CASCADE；category_id INT NOT NULL，FK → categories.id（不级联）；type ENUM('income','expense') NOT NULL；amount DECIMAL(10,2) NOT NULL，CONSTRAINT chk_tx_amount CHECK(amount >= 0)；txn_date DATE NOT NULL；note VARCHAR(255) NOT NULL DEFAULT ''；created_at、updated_at DATETIME NOT NULL"],
        ["budgets\n（预算表）", "id INT PK AUTO_INCREMENT；user_id INT NOT NULL，FK → users.id ON DELETE CASCADE；year_month CHAR(7) NOT NULL（格式 YYYY-MM，YEAR_MONTH 为 MySQL 保留字，SQL 中须加反引号）；amount DECIMAL(10,2) NOT NULL，CONSTRAINT chk_budget_amount CHECK(amount >= 0)；created_at、updated_at DATETIME NOT NULL；唯一约束 uq_budget_user_month(user_id, year_month)"],
    ], [3.1, 13.3], size=8.9, first_col_bold=True)
    r.p("**索引说明**：users 主键与唯一索引 username；categories 主键、唯一约束 (user_id,type,name) 与外键 user_id；transactions 除主键与两个外键索引外，另有组合索引 ix_user_date(user_id, txn_date)、ix_user_type_date(user_id, type, txn_date)、ix_user_cat(user_id, category_id)，分别服务于“某用户某月账单列表”“某用户某类型在日期窗口内的统计聚合”“按分类筛选”；budgets 主键、唯一约束 (user_id, year_month) 与外键 user_id。上述约束与索引在 schema.sql 与 ORM 模型中同步声明，收尾时在 sk3017_ledger_test 实际执行 schema.sql 验证通过。")
    r.p("**演示数据**：seed.py 以 random.seed(3017) 生成最近 6 个自然月的数据，每月 9 笔支出与 3 笔收入，共 72 笔；每月一条预算，使使用率落入不同预警区间；另创建演示用户 demo（密码 demo123456，仅存 scrypt 哈希）与 13 个默认分类。实测库中 users=1、categories=13、transactions=72、budgets=6。")

    # 四、核心功能实现
    r.h("四、核心功能实现", 1)
    r.h("4.1 JWT 登录、鉴权与数据隔离", 2)
    r.p("注册时密码经 Werkzeug 的 generate_password_hash（默认 scrypt）哈希后存入 password_hash；登录时用 check_password_hash 校验，成功后签发 HS256 访问令牌，sub 为用户 ID 的字符串形式，有效期 86,400 秒（24 小时）。受保护接口统一使用 @jwt_required()，通过 get_jwt_identity() 取得用户 ID，所有业务查询都附加 user_id 等于当前用户的条件；按主键访问时使用 filter_by(id=..., user_id=uid())，他人资源统一返回 404。")
    r.code([
        "# app/api.py（节选）",
        "@bp.post('/auth/login')",
        "def login():",
        "    d = request.get_json(silent=True) or {}",
        "    u = User.query.filter_by(username=d.get('username')).first()",
        "    if not u or not u.check_password(d.get('password', '')):",
        "        return err('用户名或密码错误', 401)",
        "    return ok({'access_token': create_access_token(identity=str(u.id)),",
        "               'user': {'id': u.id, 'username': u.username}})",
        "",
        "def uid(): return int(get_jwt_identity())",
        "@bp.get('/records/<int:rid>')",
        "@jwt_required()",
        "def record_get(rid):",
        "    t = Transaction.query.filter_by(id=rid, user_id=uid()).first()",
        "    return ok(tx_json(t)) if t else err('账单不存在', 404)",
    ], caption="代码 4-1  JWT 登录签发与按用户隔离的资源查询")
    r.p("前端在 http.js 中统一处理令牌：请求拦截器从 localStorage 读取 token 并写入 Authorization 头；响应拦截器在 401 时清除本地 token 与用户信息并跳转 /login，避免每个页面重复处理；路由守卫则阻止未登录用户进入业务页面。")

    r.h("4.2 金额、日期与分类一致性校验", 2)
    r.p("输入校验集中在 utils.py 的纯函数与 api.py 的 validate_tx() 中。金额先用正则限定“非负整数或最多两位小数”，再转 Decimal 并检查范围不超过 99,999,999.99，避免负值、三位小数、科学计数法或非数字输入；日期拆分年月日后交给 datetime.date 构造，像 2026-02-30 这样的不存在日期会自然抛错并被拒绝；月份用四位年与 01～12 的正则校验。账单的分类必须存在、属于当前用户且类型与账单类型一致。数据库层另有 CHECK(amount >= 0) 兜底。")
    r.code([
        "# app/utils.py（节选）",
        "MONTH_RE = re.compile(r'^\\d{4}-(0[1-9]|1[0-2])$')",
        "def parse_amount(v):",
        "    try:",
        "        s = str(v).strip()",
        "        if not re.fullmatch(r'\\d+(\\.\\d{1,2})?', s): return None",
        "        d = Decimal(s)",
        "        return d.quantize(Decimal('0.01')) if d >= 0 and d.is_finite() and d <= Decimal('99999999.99') else None",
        "    except (InvalidOperation, ValueError, TypeError): return None",
        "def date_value(v):",
        "    try:",
        "        y, m, d = map(int, str(v).split('-')); return date(y, m, d)",
        "    except Exception: return None",
        "# app/api.py（节选）",
        "def validate_tx(d):",
        "    typ = d.get('type'); cat = d.get('category_id'); amount = parse_amount(d.get('amount'))",
        "    dt = date_value(d.get('txn_date')); note = str(d.get('note', ''))",
        "    if typ not in ('income', 'expense') or amount is None or dt is None or len(note) > 255:",
        "        return None, '账单参数不合法'",
        "    c = Category.query.filter_by(id=int(cat), user_id=uid()).first()",
        "    if not c or c.type != typ: return None, '分类不存在或类型不匹配'",
        "    return (typ, int(cat), amount, dt, note), None",
    ], caption="代码 4-2  金额、日期与分类类型一致性校验")

    r.h("4.3 统计口径与服务端 SQL 聚合", 2)
    r.p("统计接口 /api/stats 接收 month（默认当前月）、type（all/income/expense，默认 all）与可选 category_id。内部以 focus = 'income' if type == 'income' else 'expense' 决定饼图与折线图的统计对象：查看“全部”或“支出”时饼图与折线统计支出，“收入”时统计收入；柱状图固定计算近 6 个月收入与支出两组数据，由 visible_types 决定绘制系列。分类条件会同时追加到三条 SQL 上。所有聚合均在 MySQL 中通过 SUM + GROUP BY 完成，Python 只负责把结果整理为前端所需结构，并对近 6 个月与当月每日补零。")
    r.code([
        "-- ① 月度汇总：一条 SQL 同时得到收入与支出（COALESCE 兜底空集）",
        "SELECT COALESCE(SUM(CASE WHEN t.type='income'  THEN t.amount ELSE 0 END),0) AS income,",
        "       COALESCE(SUM(CASE WHEN t.type='expense' THEN t.amount ELSE 0 END),0) AS expense",
        "FROM transactions t WHERE t.user_id=:uid [AND t.txn_date BETWEEN :start AND :end];",
        "",
        "-- ② 饼图：按分类分组（:focus 为 income 或 expense）",
        "SELECT c.id AS category_id, c.name AS name, COALESCE(SUM(t.amount),0) AS value",
        "FROM transactions t JOIN categories c ON c.id=t.category_id",
        "WHERE t.user_id=:uid AND t.type=:focus AND t.txn_date BETWEEN :start AND :end [AND t.category_id=:category_id]",
        "GROUP BY c.id, c.name ORDER BY value DESC;",
        "",
        "-- ③ 柱状图：按月份与类型分组，别名 ym_label 避开 MySQL 保留字 year_month",
        "SELECT DATE_FORMAT(t.txn_date, :month_fmt) AS ym_label, t.type, COALESCE(SUM(t.amount),0) AS total",
        "FROM transactions t WHERE t.user_id=:uid AND t.txn_date BETWEEN :window_start AND :end [AND t.category_id=:category_id]",
        "GROUP BY DATE_FORMAT(t.txn_date, :month_fmt), t.type;",
        "",
        "-- ④ 折线图：按日分组（SQLite 测试库改用 strftime 分支）",
        "SELECT DAY(t.txn_date) AS day, COALESCE(SUM(t.amount),0) AS total",
        "FROM transactions t WHERE t.user_id=:uid AND t.type=:focus AND t.txn_date BETWEEN :start AND :end [AND t.category_id=:category_id]",
        "GROUP BY DAY(t.txn_date) ORDER BY day;",
    ], caption="代码 4-3  统计接口使用的四类服务端 SQL 聚合（与 app/api.py 一致）")
    r.p("**补零与兜底**：months6(month) 用 relativedelta 生成以所选月结尾的 6 个 YYYY-MM，SQL 只返回有数据的组合，Python 映射后缺失的月份或类型取 0.0；折线按当月实际天数（28/29/30/31）生成 days 数组，缺失日期取 0.0；空月份返回 200，饼图 items 为空数组、柱图与折线全为 0，前端饼图显示占位项“当月暂无数据”。实测 2026-12：饼图合计 870.05 与 summary.expense 相等，柱图 6 个月，折线 28 天外的 31 天合计同为 870.05。")

    r.h("4.4 预算预警算法", 2)
    r.p("预算接口对所选月份读取 budgets 表中 (user_id, year_month) 对应记录，并以当月支出计算预算使用率。budget_info() 使用 Decimal 计算并 quantize 到两位小数：预算缺失或金额为 0 时直接返回 unset、使用率 0.0、剩余额度为负支出（不执行除法，避免除零）；预算大于 0 时，使用率小于 80% 为 normal，大于等于 80% 且小于 100% 为 warning，大于等于 100% 为 over，剩余额度等于预算减支出（可为负）。保存预算时金额 0 表示删除当月预算，金额大于 0 时存在则更新、不存在则新增。")
    r.code([
        "# app/utils.py（节选）",
        "def budget_info(exp, budget):",
        "    exp = Decimal(str(exp or 0)); b = Decimal(str(budget or 0))",
        "    if b <= 0: return 'unset', 0.0, float(-exp)",
        "    usage = (exp / b * 100).quantize(Decimal('0.01'))",
        "    status = 'normal' if usage < 80 else ('warning' if usage < 100 else 'over')",
        "    return status, float(usage), float(b - exp)",
    ], caption="代码 4-4  预算使用率与三态预警（含 unset 的除零保护）")
    r.p("统计页顶部以“预算 {status} {usage}%”与进度条展示，进度条宽度取 min(usage, 100)% 以防超支时溢出；预算管理页显示当月支出、使用率、状态并支持修改后即时重新加载。演示库 6 个月的状态依次为 normal、normal、normal、warning、over、warning，验证了四个分支与边界。")

    r.h("4.5 ECharts 三图联动与生命周期管理", 2)
    r.p("StatsView.vue 使用三个具名容器（pieEl、barEl、lineEl）分别挂载环图、柱状图与折线图。月份、类型、分类控件变化时调用 load() 重新请求 /api/stats，数据返回后在 nextTick 中初始化或更新图表；同一实例通过 ||= 复用，仅调用 setOption 更新，不重复创建；监听 window.resize 调用 resize()，在 onBeforeUnmount 中 dispose() 并移除监听，避免内存泄漏。三图数据全部来自同一统计响应，确保汇总、图表与联动条件一致。")
    r.code([
        "# frontend/src/views/StatsView.vue（draw() 节选，为排版做了换行整理）",
        "const draw = () => {",
        "  if (!data.value) return; const d = data.value;",
        "  pie ||= echarts.init(pieEl.value); bar ||= echarts.init(barEl.value); line ||= echarts.init(lineEl.value);",
        "  const label = d.focus_type === 'income' ? '收入' : '支出';",
        "  pie.setOption({ title: { text: `${label}分类占比`, left: 'center' },",
        "    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },",
        "    series: [{ type: 'pie', radius: ['35%', '65%'],",
        "      data: d.pie.items.length ? d.pie.items : [{ name: '当月暂无数据', value: 0 }] }] });",
        "  const series = [];",
        "  if (d.bar.visible_types.includes('income')) series.push({ name: '收入', type: 'bar', data: d.bar.income });",
        "  if (d.bar.visible_types.includes('expense')) series.push({ name: '支出', type: 'bar', data: d.bar.expense });",
        "  bar.setOption({ title: { text: '近6个月收支对比' }, tooltip: { trigger: 'axis' }, legend: { top: 24 },",
        "    xAxis: { type: 'category', data: d.bar.months }, yAxis: { type: 'value' }, series });",
        "  line.setOption({ title: { text: `${label}每日趋势` }, tooltip: { trigger: 'axis' },",
        "    xAxis: { type: 'category', data: d.line.days }, yAxis: { type: 'value' },",
        "    series: [{ name: label, type: 'line', smooth: true, areaStyle: {}, data: d.line.values }] });",
        "};",
    ], size=8.0, caption="代码 4-5  StatsView 中 ECharts 三图初始化、占位兜底与按 visible_types 显示系列")

    # 五、截图
    r.h("五、系统实现效果（真实截图）", 1)
    r.p("以下截图均由本机 Microsoft Edge 无头浏览器在 2026-12-26 收尾阶段真实访问 Flask 托管的 SPA 生成：视口宽 1440px，先打开登录页截图，再输入演示账号 demo / demo123456 登录，依次访问 /records、/stats、/budget、/categories 并截取整页；收尾阶段已用图像查看工具逐张人工查看，确认非白屏或占位图、中文与布局正常。", indent=True)
    r.figure(SHOTS / "login.png", 14.2, "图 5-1  登录页（screenshots/login.png，1440×1000）：预填演示账号与小橘记账本暖色卡片")
    r.figure(SHOTS / "records.png", 15.6, "图 5-2  账单明细页（screenshots/records.png，1440×1231）：汇总卡片、筛选、10 行账单与第 1/8 页分页")
    r.figure(SHOTS / "stats.png", 16.2, "图 5-3  统计图表页（screenshots/stats.png，1440×1131）：真实渲染的三张 ECharts 图与 84% 预算预警条")
    r.figure(SHOTS / "budget.png", 14.4, "图 5-4  预算管理页（screenshots/budget.png，1440×1000）：2026 年 12 月预算 1035.77、支出 870.05、使用率 84%、状态 warning")
    r.figure(SHOTS / "categories.png", 14.6, "图 5-5  分类管理页（screenshots/categories.png，1440×1000）：8 个支出默认分类与 5 个收入默认分类，支持新增自定义分类")
    r.p("从截图可见：登录页中文标题、预填账号与提示正常；账单页汇总卡片与表格列对齐，操作按钮可用，分页显示“第 1 / 8 页（共 72 条）”；统计页顶部为收入 1530.60、支出 870.05、结余 660.55、预算 warning 84% 的汇总卡片，下方橙色进度条显示“预算预警”，再往下依次是“支出分类占比”环图（其他、学习、居住、娱乐、医疗五类）、“近6个月收支对比”柱图（2026-07 至 2026-12 的蓝绿双系列）与“支出每日趋势”折线面积图（01 至 31 日），三张图均为 ECharts 真实绘制；预算页与分类页的中文、输入控件与列表清晰。观感小瑕疵：“新增记账”为橙色下划线文字链接样式，“注册”为浏览器默认蓝色链接，预算状态枚举以英文显示，均不影响功能。")

    # 六、测试与结果
    r.h("六、测试与结果分析", 1)
    r.h("6.1 自动化测试", 2)
    r.p("自动化测试位于 tests/test_api.py，共 26 个用例，通过 Flask test_client 驱动真实接口。conftest.py 为每个用例在 pytest 的临时目录中新建一个 SQLite 文件库并执行 create_all()，关闭 TESTING 之外的其他干扰，JWT 密钥使用测试值，因此用例之间完全隔离。覆盖范围包括：健康检查；注册、登录、重复注册、非法注册；未携带 token 访问受保护接口返回 401；注册自动生成 13 个默认分类；分类新增、重名 409、默认分类删除被拦截；账单新增、非法金额（三位小数）、非法日期（2026-02-30）、类型与分类不匹配、列表、查询不存在账单 404、更新与删除、带非法 page 的筛选；统计默认返回 6 个月与 31 天、收入视图、非法月份 400、空月份 200；预算查询、设置、清零、非法参数 400；/api/auth/me。")
    r.p("2026-12-26 收尾实测命令与结果（模型补强后复跑）：.venv\\Scripts\\python.exe -m pytest -q → **26 passed, 409 warnings in 6.89s**（首次收尾基线 6.31s，退出码 0）。409 条警告均为 SQLAlchemy 对 Category.query.get 旧接口的 LegacyAPIWarning 与 Python 3.12+ 对 sqlite3 默认日期适配器的 DeprecationWarning，不影响测试结论。需要如实说明：自动化测试使用的是 SQLite，不覆盖 MySQL 方言的 DATE_FORMAT/DAY、统计分类联动与预算阈值边界，这些由下节的真实 MySQL/HTTP 核对与截图验收补充。")
    r.h("6.2 真实 MySQL 与 HTTP 核对", 2)
    r.p("测试使用独立临时库，不污染演示库。收尾时在临时端口 5056 以非 reloader 模式启动 Flask 并连接本机 MySQL 8.0.42 的 sk3017_ledger（库内为 seed 生成的演示数据：1 个用户、13 个分类、72 笔账单、6 条预算），使用演示账号 demo / demo123456 登录取得真实 JWT 后核对接口；测试完毕已停止临时服务并确认无残留进程。主要实测结果如下表。")
    r.table(["检查项", "实测结果（真实响应摘要）"], [
        ["健康检查 / 未登录拦截", "GET /api/health → 200 {status:\"ok\"}；无 token GET /api/stats → 401 application/json，{code:401,msg:\"未登录或缺少令牌\",data:null}；无效/错误密码 → 401 JSON"],
        ["登录与身份", "POST /api/auth/login（demo/demo123456）→ 200，JWT 三段式 HS256、长度 325；GET /api/auth/me → 200 {id:1,username:\"demo\"}"],
        ["账单列表与分页", "GET /api/records → 200；items=10、per_page=10、total=72、pages=8；全量 summary：income=8238.75、expense=5833.97、balance=2404.78；首条 2026-12-26 支出 其他 23.58"],
        ["账单筛选", "GET /api/records?month=2026-12&type=expense → 200，total=9；按月的 summary：income=1530.60、expense=870.05、balance=660.55（汇总按月份，不受 type 筛选影响）"],
        ["统计 2026-12（all）", "GET /api/stats?month=2026-12 → 200；summary：income=1530.60、expense=870.05、balance=660.55、budget=1035.77、usage=84.0、status=warning、remaining=165.72"],
        ["饼图对账", "pie 5 项：其他 264.07、学习 261.50、居住 159.03、娱乐 95.34、医疗 90.11；合计 870.05，与 summary.expense 差 0"],
        ["柱图 / 折线", "bar.months=6：2026-07…2026-12；income=[1426.79,1423.42,1092.65,1049.68,1715.61,1530.60]；expense=[858.16,1133.73,712.57,1175.75,1083.71,870.05]。line.days=31（01…31），合计 870.05；有支出日期 03/08/09/11/16/18/19/24/25，其余为 0"],
        ["收入视图与分类联动", "type=income → focus_type=income，饼图：奖学金 579.67、生活费 482.90、理财 468.03，合计 1530.60 = summary.income，visible_types=[income]。type=expense&category_id=3（学习）→ 饼图仅学习 261.50，折线合计 261.50，柱图支出 [96.9,324.06,71.85,0,294.12,261.5]"],
        ["空月份兜底", "GET /api/stats?month=2000-01 → 200；pie.items=[]；柱图 6 个月 12 个值全为 0；折线 31 天全 0；expense=0、budget_status=unset、usage=0.0；GET /api/stats?month=2026-02 → line.days=28"],
        ["预算状态（6 个月）", "2026-07：预算 1430.27、支出 858.16、60.0%、normal、剩余 572.11；08：1667.25 / 1133.73、68.0%、normal；09：937.59 / 712.57、76.0%、normal；10：1399.70 / 1175.75、84.0%、warning；11：1032.10 / 1083.71、105.0%、over、剩余 −51.61；12：1035.77 / 870.05、84.0%、warning、剩余 165.72"],
        ["静态资源与 SPA 回退", "GET / → 200 text/html；/assets/index-BYoq2sib.js → 200 application/javascript; charset=utf-8（1,216,398 字节）；index-LZ_notmj.css → 200 text/css; charset=utf-8（1,950 字节）；/stats、/records、/budget、/categories、/login → 200 且内容与 index.html 一致"],
        ["异常与边界", "GET /api/records?month=bad → 400 JSON；GET /api/records/999999 → 404 JSON；GET /assets/nope.js → 404 JSON（修复后）；GET /api/nope → 404 JSON；POST /api/health → 405 JSON；GET /api/budget?month=2000-01 → 200 amount=null、status=unset、usage=0.0"],
    ], [3.4, 13.0], size=8.6, first_col_bold=True)
    r.h("6.3 结果分析", 2)
    r.p("从核对结果看，三类统计图与月度汇总之间满足可验证的会计恒等关系：当统计对象为支出时，分类饼图各项之和、每日支出折线之和均等于当月支出总额 870.05；当类型切换为收入时，收入饼图三项之和等于当月收入 1530.60。柱状图的 6 个月数据与数据库按月分组的真实结果逐一吻合，且通过缺失补零保证每个系列长度固定为 6。预算使用率与状态在 6 个演示月中覆盖了 normal、warning、over 三种已设预算状态，另有空月份覆盖 unset；使用率 84.0% 的 2026-12 与截图中“预算 warning 84%”一致。静态资源 MIME、SPA 回退与统一 JSON 错误格式均符合设计。")
    r.p("同时应当客观看待不足：pytest 未连接 MySQL，自动化测试不能替代真实数据库核对；界面存在状态枚举英文显示、统计页分类下拉未随类型过滤等观感或易用性瑕疵；JWT 无刷新令牌与吊销机制，localStorage 存储存在 XSS 风险；项目未配置生产级 WSGI 服务器、HTTPS 与日志。以上均已在设计文档第 12 节与本文第八节如实列出。")

    # 七、问题与解决
    r.h("七、遇到的问题与解决", 1)
    r.p("项目在同一天内从框架推进到交付，过程中真实发生了多类问题，全部记录于 docs/DEBUG_LOG.md（BUG-001～BUG-009，每条含现象、根因、解决、预防）。下表为摘要，其中 BUG-008、BUG-009 是收尾复核时新发现并修复的问题。")
    r.table(["编号", "问题现象", "根因与解决办法", "结果"], [
        ["BUG-001", "子代理把 app/ 写到工作区根目录，越出项目目录", "根因：委派未写死可写边界；解决：代码移回 课设/app/，确认 Git 状态后删除根目录误建目录", "已关闭"],
        ["BUG-002", "database/seed.py 含字面量 \\n，报 SyntaxError", "根因：PowerShell 字符串拼接转义污染；解决：用文件写入工具重写，先 py_compile 再运行", "已关闭"],
        ["BUG-003", "Vite 首次构建时 esbuild 在系统 TEMP 报 Access denied", "根因：系统临时目录权限/占用；解决：TEMP/TMP 指向项目内 frontend/tmp 后构建成功", "已关闭"],
        ["BUG-004", "统计 SQL 的 DATE_FORMAT(...) AS year_month 报 MySQL 1064", "根因：YEAR_MONTH 是 MySQL 保留字；解决：别名改 ym_label，表列 year_month 加反引号", "已关闭"],
        ["BUG-005", "Flask 托管 SPA 时模块 JS MIME 为 text/plain，页面空白", "根因：静态资源未显式设 MIME，且漏导入 request；解决：/assets 按扩展名 send_file(mimetype=...)，补 request 引用", "已关闭"],
        ["BUG-006", "pip 安装长时间卡住，工作区根目录遗留 20 个 pip-* 目录（8.37 MB）", "根因：环境临时目录权限与 pip 未正常收尾，实际依赖已装入 .venv；解决：pip list 核对版本后直接用 venv 验证，收尾删除 20 个目录", "已关闭"],
        ["BUG-007", "统计接口初版用 ORM 取数在 Python 聚合并返回", "根因：未按服务端聚合规范实现；解决：改为原生 SQL SUM + GROUP BY，Python 仅补零，真实 MySQL 对账", "已关闭"],
        ["BUG-008", "schema.sql 建 budgets 失败；ORM 模型缺索引/CHECK/级联", "根因：year_month 未加反引号，DDL 与模型未同步维护；解决：schema 加反引号并命名 CHECK，模型补 CheckConstraint、3 个索引与 ondelete=CASCADE，重建演示库并在测试库执行 schema.sql 验证", "已关闭"],
        ["BUG-009", "GET /assets/nope.js 返回 500，自定义静态路由缺路径边界校验", "根因：直接 send_file 未检查存在性与目录越界；解决：realpath + commonpath + isfile 校验，返回 404 JSON", "已关闭"],
    ], [1.55, 4.4, 8.45, 1.8], size=8.3, first_col_bold=True)
    r.p("**经验总结**：① 先约定目录与数据边界，再委派实现，避免越界返工；② 写过但没执行过的脚本（如 schema.sql）必须实际运行，DDL 与 ORM 模型要同步核对；③ ORM 自动转义会掩盖保留字问题，原生 SQL 必须在真实 MySQL 上测试；④ 平台差异（Windows 临时目录、文件 MIME 猜测）要在目标环境验证；⑤ 以真实 HTTP 核对与截图作为最终证据，而不是只看代码或安装日志。")

    # 八、总结与展望
    r.h("八、总结与展望", 1)
    r.h("8.1 完成情况与收获", 2)
    r.p("本项目完成了路线 B 题目三要求的全部基础功能，并实现了预算预警、完全前后端分离、三图联动、空数据兜底、自动化测试、真实截图与报告生成等加分内容。最终交付包括：约 900 行（以实际文件为准）Flask 后端与数据库脚本、Vue 3 单页应用及其构建产物、26 个通过的自动化测试、5 张真实截图、四份过程文档与最终版课程设计报告。通过本次实践，掌握并验证了 Flask 应用工厂、JWT 无状态认证、SQLAlchemy 模型与原生 SQL 聚合、MySQL 约束与索引、Vue 3 路由与拦截器、ECharts 实例生命周期管理、前后端分离部署与 MIME/历史路由回退等知识，也体会了“实测对账”和“文档与代码一致”在工程交付中的重要性。")
    r.p("主要不足包括：界面细节与本地化仍可打磨；测试仅覆盖 SQLite 下的接口逻辑，缺少 MySQL 集成测试；认证体系缺少刷新令牌、吊销与更细粒度的会话管理；尚未配置生产部署所需的 WSGI 服务、HTTPS 与监控日志；报告与仓库个人信息、远端地址待用户本人补充和推送。")
    r.h("8.2 下一步改进方向", 2)
    r.bullets([
        "**界面与体验**：将 normal/warning/over/unset 映射为中文状态与语义色；统计页分类下拉随类型联动过滤；统一链接与按钮样式并增加当前导航高亮；补充全局 404 页面与加载骨架。",
        "**功能扩展**：支持账单/预算导出（CSV、Excel）、修改密码、刷新令牌与令牌吊销、账户注销；增加月度预算历史对比、超支原因分析、周期账单与多币种。",
        "**工程与质量**：增加基于 MySQL 测试库的集成测试与 CI；将 Category.query.get 迁移到 db.session.get；移除未使用的 requests 依赖；使用 Gunicorn/Waitress 等生产 WSGI 服务器并配置 HTTPS、日志与备份。",
        "**交付完善**：由用户补填封面个人信息与远端仓库链接，推送至 GitHub/Gitee 后补充 README 徽章与演示说明，并可根据需要录制演示视频或部署在线体验地址。",
    ])

    # 九、AI 协作与仓库
    r.h("九、AI 协作说明与仓库信息", 1)
    r.h("9.1 AI 工具与使用范围", 2)
    r.p("本项目由用户在 2026-12-26 全权委托 AI 编程助手（DeepSeek Harness）完成，使用了其多轮对话、子代理并行开发、终端命令执行与文件编辑能力。AI 工具被如实地用于：① 课程设计资料分析与选题建议；② 系统架构、数据库与接口设计；③ 前后端代码编写与重构（包括由 Jinja2 混合架构改为 Vue 3 SPA + Flask REST API + JWT）；④ 依赖安装、构建、测试与调试；⑤ 使用本机 Edge 无头浏览器截取真实页面截图；⑥ 编写四份过程文档、README 与本报告，并调用 python-docx、Pillow 与本机 Word 生成最终 DOCX/PDF。用户负责提出需求、确认选题与架构决策、提供本机 MySQL 环境与数据库使用边界、监督整改并验收结果，未手工改写源代码。")
    r.p("AI 协作过程的关键事实：用户先提供课程设计压缩包要求提炼要点与方向，询问选题建议后确定题目三；随后让 AI 给出框架，初版为 Flask + MySQL + ECharts 的 Jinja2 混合方案；用户全权委托在 课设 目录创建 Git 仓库并完成测试，本机 root 密码仅用于指定的两个数据库；当用户询问“前后端能分离吗”并明确“前后端分离吧”后，项目重构为完全分离架构；之后用户监督修复统计 SQL 聚合、补全测试与截图、纠正残留问题；收尾阶段完成文档补强、报告重生成与清理。详细逐条记录见 docs/AI协作记录.md（7 条，每条含意图、提示词、AI 回复摘要、我的修改或采纳）与 docs/DEVELOPMENT_LOG.md、docs/DEBUG_LOG.md。")
    r.h("9.2 代码仓库与待填写信息", 2)
    r.table(["项目", "当前状态 / 填写说明"], [
        ["代码仓库", "本地 Git 仓库已完成，待推送至 GitHub/Gitee 后填写远端链接"],
        ["本地仓库位置", "工作区下的 课设/ 目录（Git 仓库，最终提交历史见 docs/DEVELOPMENT_LOG.md 与 git log；未配置远端、未 push）"],
        ["学生姓名 / 学号 / 教学班 / 递交日期", "待填写（由学生本人根据实际情况补填）"],
        ["复现说明", "本机已保留 .venv、frontend/dist 与演示库；按 README 启动 run.py 后访问 http://127.0.0.1:5000，使用 demo / demo123456 即可复现截图与实测结果；报告与文档中的实测数值对应 2026-12-26 的最终代码与演示数据。"],
    ], [4.6, 11.8], size=9, first_col_bold=True)
    r.p("**声明**：本报告中的截图均来自真实浏览器对真实运行系统的访问，实测数据均来自真实 MySQL 8.0.42 与 Flask 接口响应；自动测试使用 SQLite 临时库，其范围与局限已在第六节如实说明。报告由 AI 辅助生成，内容与最终代码、数据库和截图一致；如后续修改代码或演示数据，应同步更新本报告。")

    doc = r.doc
    # 文档属性
    cp = doc.core_properties
    cp.title = "课程设计报告：个人记账本（收支管理 + 图表统计）"
    cp.subject = "SK3017 Python Web 企业级项目开发 课程设计"
    cp.author = "待填写"
    cp.keywords = "SK3017; Flask; JWT; MySQL; Vue 3; ECharts; 课程设计"
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_docx))


def export_pdf_with_word(docx_path, pdf_path):
    ps = f"""
$ErrorActionPreference = 'Stop'
$docx = '{str(docx_path).replace("'", "''")}'
$pdf = '{str(pdf_path).replace("'", "''")}'
$word = $null; $doc = $null
try {{
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $doc = $word.Documents.Open($docx, $false, $true)
    $doc.ExportAsFixedFormat($pdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    $doc.Close($false)
    $word.Quit()
    Write-Output 'PDF_EXPORT_OK'
}} catch {{
    if ($doc) {{ try {{ $doc.Close($false) }} catch {{}} }}
    if ($word) {{ try {{ $word.Quit() }} catch {{}} }}
    Write-Output ('PDF_EXPORT_FAIL: ' + $_.Exception.Message)
    exit 1
}} finally {{
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc) | Out-Null
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}}
"""
    res = subprocess.run(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", ps],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    print(res.stdout.strip())
    if res.returncode != 0 or "PDF_EXPORT_OK" not in res.stdout:
        print(res.stderr.strip())
        raise RuntimeError("Word PDF 导出失败")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-pdf", action="store_true", help="只生成图表与 DOCX，不导出 PDF")
    ap.add_argument("--diagrams-only", action="store_true", help="只重绘架构图与 ER 图")
    ap.add_argument("--word-pdf", action="store_true", help="改用本机 Word COM 导出 PDF（默认用 reportlab 直接渲染）")
    args = ap.parse_args()
    DIAG.mkdir(parents=True, exist_ok=True)
    arch = draw_architecture(DIAG / "architecture.png")
    er = draw_er(DIAG / "er.png")
    print("diagrams:", arch, er)
    if args.diagrams_only:
        return
    out_docx = DOCS / "课程设计报告.docx"
    out_pdf = DOCS / "课程设计报告.pdf"
    build_report(arch, er, out_docx)
    print("docx:", out_docx, out_docx.stat().st_size, "bytes")
    if not args.no_pdf:
        if args.word_pdf:
            export_pdf_with_word(out_docx, out_pdf)
            print("pdf:", out_pdf, out_pdf.stat().st_size, "bytes")
        else:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from docx_pdf_reportlab import export_pdf_with_reportlab

            pages = export_pdf_with_reportlab(out_docx, out_pdf)
            print("pdf:", out_pdf, out_pdf.stat().st_size, "bytes,", pages, "pages")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
