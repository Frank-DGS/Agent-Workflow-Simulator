"""Create an editable DOCX and its Word 97–2003 counterpart from report.md."""
from io import BytesIO
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import typst
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.text import WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
SERIF, SANS = "Noto Serif CJK SC", "Noto Sans CJK SC"


def tag(name, **attrs):
    element = OxmlElement("w:" + name)
    for key, value in attrs.items():
        element.set(qn("w:" + key), str(value))
    return element


def font(obj, size, heading=False):
    obj.font.name = "Liberation Serif"
    obj.font.size = Pt(size)
    obj.font.color.rgb = RGBColor(0, 0, 0)
    obj.font.italic = False
    if heading:
        obj.font.bold = True
    fonts = obj._element.get_or_add_rPr().rFonts
    for key in list(fonts.attrib):
        if "theme" in key.lower():
            del fonts.attrib[key]
    fonts.set(qn("w:eastAsia"), SANS if heading else SERIF)


def paragraph(p, size=12, line=20, align=Align.JUSTIFY, indent=0, before=0, after=0,
              heading=False, auto=False):
    pf = p.paragraph_format
    pf.alignment = align
    pf.space_before, pf.space_after = Pt(before), Pt(after)
    pf.first_line_indent = Pt(indent)
    pf.line_spacing = Pt(line)
    if auto:
        pf.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
    props = p._p.get_or_add_pPr()
    for attr in ("snapToGrid", "autoSpaceDE", "autoSpaceDN"):
        props.append(tag(attr, val=0))
    for run in p.runs:
        font(run, size, heading)


def setup(doc):
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Mm(25)
    sec.header_distance = sec.footer_distance = Mm(13)
    for style in doc.styles:
        for color in style.element.findall(".//" + qn("w:color")):
            color.attrib.clear()
            color.set(qn("w:val"), "000000")
        if style.style_id in ("Normal", "BodyText", "FirstParagraph"):
            font(style, 12)
        elif style.style_id in ("Heading1", "Heading2", "Heading3"):
            font(style, (22, 16, 14)[int(style.style_id[-1])-1], True)
        elif style.style_id == "Hyperlink":
            style.font.underline = False
    header = sec.header.paragraphs[0]
    header.add_run("通信网理论基础（研）课程研究报告")
    paragraph(header, 9, 15, Align.CENTER)
    border = tag("pBdr")
    border.append(tag("bottom", val="single", sz=4, space=3, color="000000"))
    header._p.get_or_add_pPr().append(border)
    footer = sec.footer.paragraphs[0]
    footer.add_run()._r.append(tag("fldChar", fldCharType="begin"))
    field = tag("instrText")
    field.text = " PAGE "
    footer.add_run()._r.append(field)
    footer.add_run()._r.append(tag("fldChar", fldCharType="end"))
    paragraph(footer, 10.5, 16, Align.CENTER)


def three_line(table, widths):
    table.style = None
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    props = table._tbl.tblPr
    borders = tag("tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        line = "single" if side in ("top", "bottom") else "nil"
        borders.append(tag(side, val=line, sz=8, color="000000"))
    props.append(borders)
    for col, width in zip(table.columns, widths, strict=True):
        col.width = Mm(width)
    for i, row in enumerate(table.rows):
        row._tr.get_or_add_trPr().append(tag("cantSplit"))
        for j, cell in enumerate(row.cells):
            cell.width = Mm(widths[j])
            if i == 0:
                edges = tag("tcBorders")
                edges.append(tag("bottom", val="single", sz=4, color="000000"))
                cell._tc.get_or_add_tcPr().append(edges)
            for p in cell.paragraphs:
                align = Align.CENTER if len(widths) > 2 and j else Align.LEFT
                paragraph(p, 10.5, 15, align, before=2, after=2)
                for run in p.runs:
                    run.bold = i == 0


def format_document(doc, source):
    setup(doc)
    breaks = {part.strip().splitlines()[0].lstrip("# ") for part in source.split("<!-- page -->")[1:]}
    for p in doc.paragraphs:
        style = p.style.style_id
        text = p.text
        if style == "Heading1":
            doc.core_properties.title = text
            p.text = text.replace("工作流的排队", "工作流的\n排队")
            paragraph(p, 22, 30, Align.CENTER, after=12, heading=True)
        elif style in ("Heading2", "Heading3"):
            top = style == "Heading2"
            paragraph(p, 16 if top else 14, 23 if top else 21, Align.LEFT,
                      before=0 if text in breaks else 5, after=3, heading=True)
            p.paragraph_format.page_break_before = text in breaks
        elif style in ("TableCaption", "ImageCaption"):
            paragraph(p, 10.5, 15, Align.CENTER, before=3, after=4)
            p.paragraph_format.keep_with_next = style == "TableCaption"
        elif style == "CaptionedFigure":
            paragraph(p, line=1, align=Align.CENTER, before=4, auto=True)
            p.paragraph_format.keep_with_next = True
        elif text.startswith(("摘要", "关键词")):
            paragraph(p)
            font(p.runs[0], 12, True)
        elif re.match(r"^\[\d+\]", text):
            paragraph(p, 10.5, 15, Align.LEFT, indent=-16, after=4)
            p.paragraph_format.left_indent = Pt(16)
        elif p._p.xpath("./m:oMathPara"):
            paragraph(p, align=Align.CENTER, before=2, after=2, auto=True)
        else:
            tall = p._p.xpath(".//m:nary|.//m:f")
            paragraph(p, indent=24, auto=bool(tall))
            # Keep punctuation with adjacent inline formulas on dense lines.
            for prefix, twips in (("当  且各边", 5), ("大规模枚举", -3), ("均分法", -5)):
                if text.startswith(prefix):
                    for r in p.runs:
                        r._r.get_or_add_rPr().append(tag("spacing", val=twips))
    for figure, width in zip(doc.inline_shapes, [91, 158, 158, 158, 141], strict=True):
        ratio = figure.height / figure.width
        figure.width = Mm(width)
        figure.height = Mm(width * ratio)
    three_line(doc.tables[0], [48, 22, 20, 18, 18, 24])
    three_line(doc.tables[1], [45, 115])


def legacy_equations(doc):
    """Avoid distorted math objects in the Word 97 filter. Keep DOCX native."""
    text = subprocess.check_output(
        ["pandoc", "report.md", "-t", "typst", "--wrap=none", "--fail-if-warnings"],
        cwd=HERE, text=True,
    )
    equations = re.findall(r"^\$ .*? \$$", text.replace(" sect I", " ∩ I"), re.M)
    paragraphs = [p for p in doc.paragraphs if p._p.xpath("./m:oMathPara")]
    for p, eq in zip(paragraphs, equations, strict=True):
        markup = "#set page(width: auto, height: auto, margin: 1pt)\n#set text(size: 12pt)\n"
        png = typst.compile((markup + eq).encode(), format="png", ppi=600)
        p.clear()
        width = int.from_bytes(png[16:20], "big")
        p.add_run().add_picture(BytesIO(png), width=Pt(width * 72 / 600))


def build():
    source = (HERE / "report.md").read_text(encoding="utf-8")
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        raw = base / "source.docx"
        subprocess.run(["pandoc", "report.md", "--fail-if-warnings", "-o", raw],
                       cwd=HERE, check=True)
        doc = Document(raw)
        format_document(doc, source)
        doc.save(HERE / "report.docx")
        legacy_equations(doc)
        legacy = base / "report.docx"
        doc.save(legacy)
        subprocess.run(["soffice", "-env:UserInstallation=" + (base / "profile").as_uri(),
                        "--headless", "--convert-to", "doc:MS Word 97",
                        "--outdir", base, legacy], check=True)
        (HERE / "report.doc").write_bytes((base / "report.doc").read_bytes())


if __name__ == "__main__":
    build()
