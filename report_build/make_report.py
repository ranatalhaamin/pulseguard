"""
PulseGuard Project Report Builder
Generates:
  - report_build/PulseGuard_Project_Report.docx
  - report_build/PulseGuard_Project_Report.md
  - report_build/PulseGuard_Project_Report.pdf (via Microsoft Word COM when available)
Uses ONLY verified facts documented in report_build/facts.md and project CSV/JSON outputs.
"""

import json
import os
from pathlib import Path

import fitz
import pandas as pd
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
BUILD_DIR = Path(__file__).resolve().parent
DOCX_PATH = BUILD_DIR / "PulseGuard_Project_Report.docx"
MD_PATH = BUILD_DIR / "PulseGuard_Project_Report.md"
PDF_PATH = BUILD_DIR / "PulseGuard_Project_Report.pdf"

# Colors aligned cleanly for print readability
COLOR_DARK = RGBColor(0x0F, 0x17, 0x2A)
COLOR_TEAL = RGBColor(0x0F, 0x76, 0x6E)
COLOR_MUTED = RGBColor(0x47, 0x55, 0x69)
HEX_HEADER_BG = "0F766E"
HEX_ALT_ROW = "F4F7FA"
HEX_BORDER = "CBD5E1"
HEX_BOX_BG = "F8FAFC"


# ---------- XML & Styling Helpers ----------

def setCellBackground(cell, hexColor):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hexColor}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def setCellMargins(cell, top=80, bottom=80, left=110, right=110):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def setTableBorders(table, color=HEX_BORDER, sz="4"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


def preventRowSplit(row, isHeader=False):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))
    if isHeader:
        trPr.append(OxmlElement("w:tblHeader"))


def addField(run, fieldName):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), fieldName))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def formatRun(run, size=12, bold=False, italic=False, color=COLOR_DARK, font="Times New Roman"):
    run.font.name = font
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), font)
    rFonts.set(qn("w:hAnsi"), font)
    rFonts.set(qn("w:cs"), font)


# ---------- Report State Builder ----------

class ReportBuilder:
    def __init__(self, tocPages=None, figPages=None):
        self.tocPages = tocPages or {}
        self.figPages = figPages or {}
        self.mdLines = []
        self.figCounter = 0
        self.tblCounter = 0
        self.tocEntries = []   # list of (level, label)
        self.figEntries = []   # list of (figNum, title)

        self.doc = Document()
        self._configureDocument()

    def _configureDocument(self):
        section = self.doc.sections[0]
        # Exact A4 page with 2.3 cm margins on all four sides
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.3)
        section.bottom_margin = Cm(2.3)
        section.left_margin = Cm(2.3)
        section.right_margin = Cm(2.3)
        section.different_first_page_header_footer = True

        # Default Normal style = Times New Roman 12 pt, justified
        normal = self.doc.styles["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(12)
        normal.font.color.rgb = COLOR_DARK
        rPr = normal.element.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.insert(0, rFonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs"):
            rFonts.set(qn(attr), "Times New Roman")
        pPr = normal.element.get_or_add_pPr()
        pBdr = OxmlElement("w:spacing")
        pBdr.set(qn("w:line"), "264")  # ~1.10x spacing
        pBdr.set(qn("w:lineRule"), "auto")
        pPr.append(pBdr)

        # Running Header (page 2+): left "PulseGuard: Project Report", right "Artificial Intelligence"
        header = section.header
        hp = header.paragraphs[0]
        hp.paragraph_format.space_before = Pt(0)
        hp.paragraph_format.space_after = Pt(4)
        htab = header.add_table(rows=1, cols=2, width=Cm(16.4))
        htab.alignment = WD_TABLE_ALIGNMENT.CENTER
        htab.autofit = False
        # Remove unused default empty paragraph above table
        hp._element.getparent().remove(hp._element)
        c0, c1 = htab.rows[0].cells[0], htab.rows[0].cells[1]
        c0.width = Cm(8.2)
        c1.width = Cm(8.2)
        for c in (c0, c1):
            tcPr = c._tc.get_or_add_tcPr()
            tcBorders = parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:top w:val="none"/><w:left w:val="none"/><w:right w:val="none"/>'
                f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
                f"</w:tcBorders>"
            )
            tcPr.append(tcBorders)
            setCellMargins(c, top=0, bottom=50, left=0, right=0)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p0.paragraph_format.space_after = Pt(2)
        formatRun(p0.add_run("PulseGuard: Project Report"), size=10, italic=True, color=COLOR_MUTED)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p1.paragraph_format.space_after = Pt(2)
        formatRun(p1.add_run("Artificial Intelligence"), size=10, italic=True, color=COLOR_MUTED)

        # Running Footer (page 2+): centered page numbers
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fp.paragraph_format.space_before = Pt(4)
        fp.paragraph_format.space_after = Pt(0)
        formatRun(fp.add_run("Page "), size=10, color=COLOR_MUTED)
        rPg = fp.add_run()
        formatRun(rPg, size=10, color=COLOR_MUTED)
        addField(rPg, "PAGE")
        formatRun(fp.add_run(" of "), size=10, color=COLOR_MUTED)
        rTot = fp.add_run()
        formatRun(rTot, size=10, color=COLOR_MUTED)
        addField(rTot, "NUMPAGES")

    def addPageBreak(self):
        self.doc.add_page_break()
        self.mdLines.append("\n---\n")

    def addHeading(self, text, level=1, trackToc=True):
        p = self.doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if level == 1:
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            formatRun(p.add_run(text), size=16, bold=True, color=COLOR_TEAL)
            # subtle bottom rule on level 1 headings
            pPr = p._p.get_or_add_pPr()
            pPr.append(
                parse_xml(
                    f'<w:pBdr {nsdecls("w")}>'
                    f'<w:bottom w:val="single" w:sz="6" w:space="3" w:color="0F766E"/>'
                    f"</w:pBdr>"
                )
            )
            self.mdLines.append(f"\n# {text}\n")
        elif level == 2:
            p.paragraph_format.space_before = Pt(11)
            p.paragraph_format.space_after = Pt(4)
            formatRun(p.add_run(text), size=13.5, bold=True, color=COLOR_DARK)
            self.mdLines.append(f"\n## {text}\n")
        else:
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            formatRun(p.add_run(text), size=12, bold=True, color=COLOR_TEAL)
            self.mdLines.append(f"\n### {text}\n")

        if trackToc and level in (1, 2):
            self.tocEntries.append((level, text))
        return p

    def addBody(self, text, spaceAfter=5, boldPrefix=None, italic=False):
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(spaceAfter)
        if boldPrefix:
            formatRun(p.add_run(boldPrefix), size=12, bold=True, italic=italic)
            formatRun(p.add_run(text), size=12, bold=False, italic=italic)
            self.mdLines.append(f"**{boldPrefix}**{text}\n")
        else:
            formatRun(p.add_run(text), size=12, italic=italic)
            self.mdLines.append(f"{text}\n")
        return p

    def addBullet(self, boldLead, text):
        p = self.doc.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        if boldLead:
            formatRun(p.add_run(boldLead), size=12, bold=True)
            formatRun(p.add_run(text), size=12)
            self.mdLines.append(f"- **{boldLead}**{text}")
        else:
            formatRun(p.add_run(text), size=12)
            self.mdLines.append(f"- {text}")
        return p

    def addPseudoBlock(self, lines):
        # Bordered clean plain-English pseudocode card kept intact on one page
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        preventRowSplit(table.rows[0], isHeader=False)
        cell = table.rows[0].cells[0]
        cell.width = Cm(16.4)
        setCellBackground(cell, HEX_BOX_BG)
        setTableBorders(table, color="CBD5E1", sz="6")
        setCellMargins(cell, top=110, bottom=110, left=160, right=140)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.12
        for idx, line in enumerate(lines):
            if idx > 0:
                p.add_run("\n")
            isSection = line.strip().endswith(":") and not line.startswith(" ")
            formatRun(p.add_run(line), size=10.5, bold=isSection, color=COLOR_DARK, font="Times New Roman")
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)
        self.mdLines.append("```text\n" + "\n".join(lines) + "\n```\n")

    def addTable(self, caption, headers, rows, colWidthsCm=None, rightAlignCols=None, fontSize=9.5):
        rightAlignCols = set(rightAlignCols or [])
        self.tblCounter += 1
        capText = f"Table {self.tblCounter}: {caption}"
        capP = self.doc.add_paragraph()
        capP.alignment = WD_ALIGN_PARAGRAPH.LEFT
        capP.paragraph_format.keep_with_next = True
        capP.paragraph_format.space_before = Pt(6)
        capP.paragraph_format.space_after = Pt(3)
        formatRun(capP.add_run(capText), size=10.5, bold=True, color=COLOR_DARK)

        table = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        setTableBorders(table)

        totalWidth = 16.4
        if colWidthsCm is None:
            colWidthsCm = [totalWidth / len(headers)] * len(headers)

        # Header row
        hdrRow = table.rows[0]
        preventRowSplit(hdrRow, isHeader=True)
        for j, h in enumerate(headers):
            cell = hdrRow.cells[j]
            cell.width = Cm(colWidthsCm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            setCellBackground(cell, HEX_HEADER_BG)
            setCellMargins(cell, top=65, bottom=65, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j in rightAlignCols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            formatRun(p.add_run(str(h)), size=fontSize, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))

        # Body rows
        for i, rowVals in enumerate(rows):
            row = table.rows[i + 1]
            preventRowSplit(row, isHeader=False)
            for j, val in enumerate(rowVals):
                cell = row.cells[j]
                cell.width = Cm(colWidthsCm[j])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                if i % 2 == 1:
                    setCellBackground(cell, HEX_ALT_ROW)
                setCellMargins(cell, top=55, bottom=55, left=80, right=80)
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j in rightAlignCols else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                formatRun(p.add_run(str(val)), size=fontSize, bold=False, color=COLOR_DARK)

        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)

        self.mdLines.append(f"\n**{capText}**\n")
        self.mdLines.append("| " + " | ".join(str(h) for h in headers) + " |")
        self.mdLines.append("| " + " | ".join("---:" if idx in rightAlignCols else "---" for idx in range(len(headers))) + " |")
        for r in rows:
            self.mdLines.append("| " + " | ".join(str(v) for v in r) + " |")
        self.mdLines.append("")

    def addFigure(self, relPath, title, maxWidthCm=15.0, maxHeightCm=10.5):
        imgPath = ROOT / relPath
        assert imgPath.exists(), f"Missing image: {imgPath}"
        with Image.open(imgPath) as im:
            pxW, pxH = im.size
        aspect = pxH / pxW
        wCm = min(maxWidthCm, maxHeightCm / aspect)
        hCm = wCm * aspect

        self.figCounter += 1
        figLabel = f"Figure {self.figCounter}: {title}"
        self.figEntries.append((self.figCounter, title))

        imgP = self.doc.add_paragraph()
        imgP.alignment = WD_ALIGN_PARAGRAPH.CENTER
        imgP.paragraph_format.keep_with_next = True
        imgP.paragraph_format.space_before = Pt(6)
        imgP.paragraph_format.space_after = Pt(3)
        imgP.add_run().add_picture(str(imgPath), width=Cm(wCm), height=Cm(hCm))

        capP = self.doc.add_paragraph()
        capP.alignment = WD_ALIGN_PARAGRAPH.CENTER
        capP.paragraph_format.space_before = Pt(0)
        capP.paragraph_format.space_after = Pt(8)
        formatRun(capP.add_run(figLabel), size=10.5, italic=True, color=COLOR_MUTED)

        self.mdLines.append(f"\n![{figLabel}](../{relPath.replace(os.sep, '/')})\n*{figLabel}*\n")

    # ---------- Sections ----------

    def buildCoverPage(self):
        # Bahria University Logo Placeholder (NOT FOUND in repository)
        logoTbl = self.doc.add_table(rows=1, cols=1)
        logoTbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        logoTbl.autofit = False
        logoCell = logoTbl.rows[0].cells[0]
        logoCell.width = Cm(5.5)
        setCellBackground(logoCell, HEX_BOX_BG)
        setTableBorders(logoTbl, color="94A3B8", sz="6")
        setCellMargins(logoCell, top=180, bottom=180, left=120, right=120)
        lp = logoCell.paragraphs[0]
        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        formatRun(lp.add_run("[Bahria University Logo Placeholder]\nLogo image file: NOT FOUND in repository"),
                  size=10, italic=True, color=COLOR_MUTED)

        for txt, sz, bld, col, spBefore, spAfter in [
            ("B A H R I A   U N I V E R S I T Y   I S L A M A B A D", 14, True, COLOR_DARK, 16, 4),
            ("Department of Computer Science", 13, True, COLOR_MUTED, 0, 2),
            ("Artificial Intelligence", 13, True, COLOR_TEAL, 0, 10),
            ("Assignment 4: Project Report (CLO3)", 12.5, True, COLOR_DARK, 0, 2),
            ("Class / Section: BSIT-6(A)", 12, False, COLOR_MUTED, 0, 18),
            ("PulseGuard", 26, True, COLOR_TEAL, 4, 4),
            ("An Explainable Patient Deterioration Early Warning System\n"
             "(ICU Sepsis Research Prototype — PhysioNet/CinC Challenge 2019, Training Set A)",
             13, False, COLOR_MUTED, 0, 20),
        ]:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(spBefore)
            p.paragraph_format.space_after = Pt(spAfter)
            formatRun(p.add_run(txt), size=sz, bold=bld, color=col)

        subHdr = self.doc.add_paragraph()
        subHdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        subHdr.paragraph_format.space_after = Pt(6)
        formatRun(subHdr.add_run("Submitted by"), size=12, bold=True, color=COLOR_DARK)

        # Submitted-by table with Student's Name and Enroll No in CAPITAL LETTERS
        stTbl = self.doc.add_table(rows=2, cols=2)
        stTbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        stTbl.autofit = False
        setTableBorders(stTbl, color="CBD5E1", sz="6")
        data = [("STUDENT'S NAME", "MUHAMMAD TALHA AMIN"), ("ENROLL NO", "01-135241-054")]
        for rIdx, (k, v) in enumerate(data):
            row = stTbl.rows[rIdx]
            preventRowSplit(row)
            c0, c1 = row.cells[0], row.cells[1]
            c0.width, c1.width = Cm(5.0), Cm(7.5)
            setCellBackground(c0, HEX_ALT_ROW)
            setCellMargins(c0, top=80, bottom=80, left=110, right=110)
            setCellMargins(c1, top=80, bottom=80, left=110, right=110)
            p0 = c0.paragraphs[0]
            p0.paragraph_format.space_after = Pt(0)
            formatRun(p0.add_run(k), size=11, bold=True, color=COLOR_DARK)
            p1 = c1.paragraphs[0]
            p1.paragraph_format.space_after = Pt(0)
            formatRun(p1.add_run(v), size=11.5, bold=True, color=COLOR_DARK)

        for txt, sz, bld, col, spBefore, spAfter in [
            ("Submitted to: Ma'am Farwa Kazmi", 12, True, COLOR_DARK, 18, 4),
            ("Fall 2026", 12, False, COLOR_MUTED, 0, 14),
            ("GitHub Repository: https://github.com/ranatalhaamin/pulseguard", 10.5, False, COLOR_TEAL, 0, 2),
            ("Live Dashboard: https://pulseguardbahria.streamlit.app", 10.5, False, COLOR_TEAL, 0, 4),
            ("Disclaimer: Academic research prototype only. Not for clinical diagnosis, triage, or treatment.",
             9.5, False, COLOR_MUTED, 8, 0),
        ]:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(spBefore)
            p.paragraph_format.space_after = Pt(spAfter)
            formatRun(p.add_run(txt), size=sz, bold=bld, color=col)

        self.mdLines.append("# PulseGuard — Project Report (Cover Page)\n"
                            "- **University:** Bahria University Islamabad, Department of Computer Science\n"
                            "- **Course:** Artificial Intelligence — Assignment 4, Question 1 (CLO3) | BSIT-6(A) | Fall 2026\n"
                            "- **Student:** MUHAMMAD TALHA AMIN (`01-135241-054`)\n"
                            "- **Submitted to:** Ma'am Farwa Kazmi\n"
                            "- **GitHub:** https://github.com/ranatalhaamin/pulseguard\n"
                            "- **Live App:** https://pulseguardbahria.streamlit.app\n"
                            "- **Bahria University Logo:** NOT FOUND in repository\n")
        self.addPageBreak()

    def buildFrontMatter(self, plannedToc, plannedFigs):
        self.addHeading("Contents", level=1, trackToc=False)
        tocRows = []
        for lvl, label in plannedToc:
            pg = self.tocPages.get(label, "—")
            prefix = "    " if lvl == 2 else ""
            tocRows.append([prefix + label, str(pg)])
        self._addSimpleTwoColList(tocRows, ["Section", "Page"], [14.2, 2.2])

        self.addHeading("List of Figures", level=1, trackToc=False)
        figRows = []
        for fNum, fTitle in plannedFigs:
            key = f"Figure {fNum}: {fTitle}"
            pg = self.figPages.get(key, "—")
            figRows.append([key, str(pg)])
        self._addSimpleTwoColList(figRows, ["Figure", "Page"], [14.2, 2.2])

        mappingRows = [
            ["1. Introduction", "Section 1", "Overview, sepsis clinical context, machine learning and explainable AI framing"],
            ["2. Problem Statement", "Section 2", "Class imbalance, sparse charting/missingness, leakage risk, and black-box barriers"],
            ["3. Scope of the Project", "Section 3", "Implemented capabilities, Set A/vital boundaries, and explicit clinical disclaimers"],
            ["4. Objectives", "Section 4", "Numbered measurable project goals (O1-O7) and expected deliverables"],
            ["5. Methodology", "Section 5", "Tools/versions, dataset/splits, preprocessing, 38 features, models, thresholds, SHAP, UI, tests"],
            ["6. Flowchart", "Section 6", "End-to-end visual workflow diagram including validation and custom-input decision loops"],
            ["7. Pseudocode", "Section 7", "Language-neutral three-part algorithm (data/features, train/eval/tiers, dashboard/SHAP)"],
            ["8. Conclusion", "Section 8", "Summary, objective status, validation/test/tier/lead-time/SHAP/timecheck/survey/test tables, bugs & limits"],
            ["9. Future Work", "Section 9", "Set B validation, lab features, reducing ICULOS dependence, calibration, clinician evaluation"],
            ["10. References & Appendices", "Sec. 10, App. A-C", "APA references with [n] citations, survey questions, file inventory, full git commit log"],
        ]
        self.addTable("Mapping of Assignment 4 Requirements",
                      ["Assignment Requirement", "Report Location", "Topics Covered"],
                      mappingRows, colWidthsCm=[4.5, 3.0, 8.9], fontSize=9.0)
        self.addPageBreak()

    def _addSimpleTwoColList(self, rows, headers, widths):
        table = self.doc.add_table(rows=len(rows) + 1, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        setTableBorders(table, color="E2E8F0", sz="4")
        hdr = table.rows[0]
        preventRowSplit(hdr, isHeader=True)
        for j, h in enumerate(headers):
            c = hdr.cells[j]
            c.width = Cm(widths[j])
            setCellBackground(c, HEX_HEADER_BG)
            setCellMargins(c, top=45, bottom=45, left=80, right=80)
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j == 1 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            formatRun(p.add_run(h), size=9.5, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        for i, (left, right) in enumerate(rows):
            row = table.rows[i + 1]
            preventRowSplit(row)
            for j, txt in enumerate((left, right)):
                c = row.cells[j]
                c.width = Cm(widths[j])
                if i % 2 == 1:
                    setCellBackground(c, HEX_ALT_ROW)
                setCellMargins(c, top=35, bottom=35, left=80, right=80)
                p = c.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j == 1 else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(0)
                isTop = (headers[0] == "Section" and not left.startswith("    "))
                formatRun(p.add_run(txt), size=9.5, bold=isTop, color=COLOR_DARK)
        sp = self.doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(4)

    def buildBodySections(self):
        # ======================== 1. INTRODUCTION ========================
        self.addHeading("1. Introduction")
        self.addBody(
            "Sepsis is a life-threatening medical condition triggered when the body's immune response to an infection "
            "begins to injure its own tissues and organs. In an Intensive Care Unit (ICU), a patient's condition can "
            "deteriorate rapidly over only a few hours, so earlier recognition is strongly linked to timely antibiotic "
            "and fluid treatment. However, early deterioration signals are spread across noisy hourly vital-sign charts "
            "and are frequently subtle before obvious clinical shock appears [1]."
        )
        self.addBody(
            "PulseGuard is an academic research prototype designed for the Artificial Intelligence course at Bahria "
            "University Islamabad. It belongs to two closely connected areas of artificial intelligence: supervised "
            "machine learning (ML) for imbalanced time-series classification and Explainable AI (XAI). In supervised ML, "
            "an algorithm learns statistical patterns from historical labeled examples; in XAI, attribution methods break "
            "each model score down into individual input contributions so a human reviewer can inspect why an alert "
            "occurred rather than trusting a black-box score [3, 4]."
        )
        self.addBody(
            "The system uses publicly archived ICU stays from the PhysioNet/Computing in Cardiology Challenge 2019 "
            "(Training Set A) [1, 2]. In that benchmark, the target label SepsisLabel turns from 0 to 1 six hours prior "
            "to documented clinical onset. PulseGuard computes causal (backward-looking only) 6-hour rolling vital-sign "
            "features, compares Logistic Regression, Random Forest, and XGBoost on strictly patient-separated splits, "
            "assigns Low, Medium, and High risk levels, calculates per-hour TreeSHAP attributions [4], and presents all "
            "outputs in a dual-theme interactive Streamlit dashboard [6, 13]."
        )

        # ======================== 2. PROBLEM STATEMENT ========================
        self.addHeading("2. Problem Statement")
        self.addBody(
            "Building a transparent early-warning prototype for ICU sepsis deterioration from routine bedside records "
            "presents four concrete engineering and modeling problems:"
        )
        self.addBullet("Extreme class imbalance (the accuracy trap): ",
                       "Across all 790,215 hourly records in Training Set A, only 17,136 hours (2.17%) carry SepsisLabel = 1 "
                       "and 1,790 of 20,336 patients (8.80%) ever develop sepsis. A trivial model predicting 'no sepsis' at "
                       "every hour achieves 97.63% accuracy on the sealed test split while catching zero cases, making precision, "
                       "recall, F1 score, and precision-recall AUC (PR-AUC) essential.")
        self.addBullet("Heavy and irregular missing data: ",
                       "Bedside vitals are not charted every hour. Before cleaning, Temperature is missing in 66.22% of hours "
                       "and Diastolic Blood Pressure (DBP) in 48.13%, whereas Blood Pressure (SBP) and O2Sat are missing in "
                       "15.21% and 12.03%. Naive global imputation across patient stays would leak future values.")
        self.addBullet("Strict temporal causality: ",
                       "Using any vital sign recorded after the current hour, or splitting rows from the same patient across "
                       "training and test sets, inflates offline metrics while failing completely in real-time replay.")
        self.addBullet("Lack of model interpretability and calibration awareness: ",
                       "Clinicians and reviewers hesitate to act on an unexplained alarm, yet high false-alarm rates "
                       "(roughly 84% of High-tier hours in PulseGuard are non-sepsis) and strong dependence on hours in the ICU "
                       "(ICULOS) must be surfaced honestly rather than hidden behind misleading probabilities.")

        # ======================== 3. SCOPE OF THE PROJECT ========================
        self.addHeading("3. Scope of the Project")
        self.addBody(
            "PulseGuard covers the complete software lifecycle from raw .psv ingestion to an interactive web application "
            "deployed via GitHub and Streamlit Community Cloud [12, 13]. Core functional capabilities include:"
        )
        self.addBullet("Reproducible ML pipeline: ",
                       "Six-phase offline pipeline plus validation, ICULOS ablation, and alarm lead-time audit scripts "
                       "(seed = 42, patient-level 70/15/15 split).")
        self.addBullet("Three-mode interactive dashboard: ",
                       "Test patient mode (searching and replaying any of 3,051 sealed test patients hour by hour, plus live "
                       "'What if?' vital-sign editing), Upload CSV mode (strict in-memory validation up to 2 MB and 1-336 rows "
                       "with a downloadable 12-hour template), and Manual entry mode (editable hourly vital table).")
        self.addBullet("Explainability and reliability views: ",
                       "Per-hour top-8 TreeSHAP horizontal driver plot with plain-English bullets, dual Plotly stay charts "
                       "(risk score trajectory with tier lines and vital sign vs. 6-hour average), and sealed test reliability tables.")

        self.addHeading("Project Limitations and Non-Clinical Boundary", level=2)
        self.addBody(
            "By design, the project enforces strict boundaries so outputs are never over-interpreted:"
        )
        self.addBullet("Research use only: ",
                       "PulseGuard is an academic student prototype and must NOT be used for clinical diagnosis, triage, or treatment.")
        self.addBullet("Training Set A and 7 vitals only: ",
                       "PhysioNet Set B (20,000 hospital B patients) and all 31 laboratory/unit columns were excluded; only "
                       "7 vitals (HR, O2Sat, Temp, SBP, MAP, DBP, Resp) plus Age, Gender, and ICULOS are modeled.")
        self.addBullet("Modest discrimination and false alarms: ",
                       "On the sealed test split, XGBoost achieves ROC-AUC 0.7501 and PR-AUC 0.1177; at the High threshold "
                       "(0.7601), precision is 0.1570 (84.3% of High-tier hours are non-sepsis hours).")
        self.addBullet("Ranking score and ICULOS dependence: ",
                       "Because models train with inverse class weighting (45.91:1), the 0-1 output is a ranking score rather "
                       "than a calibrated probability, and ICULOS is the dominant predictor (mean |SHAP| = 0.4891).")

        # ======================== 4. OBJECTIVES ========================
        self.addHeading("4. Objectives")
        objectives = [
            ("O1. Causal Data Pipeline: ",
             "Ingest all 20,336 PhysioNet Set A patient records, filter physiological outliers using explicit limits, and "
             "execute a zero-overlap 70/15/15 patient split with causal forward-fill and train-only median imputation."),
            ("O2. Temporal Feature Engineering: ",
             "Construct 38 strictly causal features combining 10 base variables with 28 backward 6-hour rolling mean, "
             "minimum, maximum, and 6-hour change features across all 7 vital signs."),
            ("O3. Multi-Model Training & Comparison: ",
             "Train and compare three class-balanced classifiers (Logistic Regression, Random Forest, XGBoost) using "
             "validation PR-AUC for XGBoost early stopping and threshold tuning."),
            ("O4. Actionable Risk Tier Calibration: ",
             "Derive interpretable Low, Medium (60% validation recall), and High (validation F1-optimal) tiers, evaluating "
             "alarm precision, false-alarm share, and patient-level lead time on the sealed test split."),
            ("O5. Transparent SHAP & ICULOS Audits: ",
             "Provide global and per-hour TreeSHAP explanations while quantifying ICULOS length-of-stay reliance via "
             "feature ablation."),
            ("O6. Accessible Dual-Theme Dashboard: ",
             "Deliver a three-mode Stitch-styled Streamlit app supporting Test patient replay, in-memory CSV upload, "
             "and Manual entry with Live Light/Dark themes and 'What if?' analysis."),
            ("O7. Automated & User Verification: ",
             "Verify numerical parity and robustness with automated unit, AppTest, and Playwright browser suites plus a "
             "structured user feedback study."),
        ]
        for lead, desc in objectives:
            self.addBullet(lead, desc)

        # ======================== 5. METHODOLOGY ========================
        self.addHeading("5. Methodology")

        self.addHeading("5.1 Tools and Technologies", level=2)
        self.addBody(
            "PulseGuard was implemented in Python 3.14.10 using pinned libraries from requirements.txt (verified directly "
            "via pip freeze inside the project virtual environment), with Playwright added separately in "
            "requirementsdev.txt for automated browser testing."
        )
        toolsRows = [
            ["Python", "3.14.10", "Core runtime language (deployment target also tested on Python 3.12)"],
            ["streamlit", "1.67.0", "Web dashboard framework, dual-theme engine, AppTest harness [6]"],
            ["pandas / pyarrow", "3.1.2 / 26.0.1", "Tabular data wrangling, patient grouping, and Parquet storage [7]"],
            ["numpy / scipy", "2.5.5 / 1.18.1", "Numerical arrays, percentile cuts, and matrix calculations [8]"],
            ["scikit-learn", "1.9.1", "StandardScaler, Logistic Regression, Random Forest, ROC/PR metrics [5]"],
            ["xgboost", "3.4.1", "Histogram gradient-boosted trees with early stopping on PR-AUC [3]"],
            ["shap", "0.54.1", "TreeSHAP global feature importance and single-hour attributions [4]"],
            ["plotly", "7.2.0", "Interactive hoverable risk trajectory and vital-sign time-series charts [10]"],
            ["matplotlib", "3.11.2", "Static evaluation figures (ROC, PR, confusion matrices, SHAP plots) [9]"],
            ["joblib", "1.6.0", "Model artifact serialization for Logistic Regression, RF, and XGBoost"],
            ["playwright (dev)", "1.65.3", "Headless Chromium E2E testing across modes, uploads, and themes"],
        ]
        self.addTable("Software Stack and Exact Installed Versions",
                      ["Tool / Package", "Version", "Role in PulseGuard"],
                      toolsRows, colWidthsCm=[4.0, 2.8, 9.6], fontSize=9.0)

        self.addHeading("5.2 Dataset Description and Missingness Audit", level=2)
        self.addBody(
            "Training Set A of the PhysioNet/Computing in Cardiology Challenge 2019 [1] contains 20,336 de-identified "
            "ICU patient stays stored as pipe-delimited .psv files, totaling 790,215 hourly observations. Only 17,136 rows "
            "(2.1685%) have SepsisLabel = 1, and 1,790 patients (8.80%) experience at least one positive hour. Although the "
            "raw files include 40 clinical columns, 31 sparsely recorded laboratory tests and hospital-unit indicators "
            "(such as EtCO2, Lactate, Creatinine, Unit1, Unit2, HospAdmTime) were excluded so the model operates solely on "
            "the 7 routinely monitored vital signs plus Age, Gender, and ICULOS (hours since ICU admission)."
        )
        missRows = [
            ["HR (Heart Rate)", "7.74%", "Resp (Respiration Rate)", "9.78%"],
            ["O2Sat (Pulse Oximetry)", "12.03%", "Age", "0.00%"],
            ["Temp (Temperature)", "66.22%", "Gender (0=Female, 1=Male)", "0.00%"],
            ["SBP (Systolic BP)", "15.21%", "ICULOS (ICU Hours)", "0.00%"],
            ["MAP (Mean Arterial BP)", "10.23%", "DBP (Diastolic BP)", "48.13%"],
        ]
        self.addTable("Raw Missing-Value Percentage Before Cleaning Across Model Inputs (n = 790,215 rows)",
                      ["Variable", "Missing (%)", "Variable", "Missing (%)"],
                      missRows, colWidthsCm=[5.4, 2.8, 5.4, 2.8], rightAlignCols={1, 3}, fontSize=9.0)

        self.addHeading("5.3 Pipeline Overview (Phase by Phase)", level=2)
        phaseRows = [
            ["Phase 1", "src/dataloader.py", "Load 20,336 .psv files, attach patientId & hour, save rawdata.parquet"],
            ["Phase 2", "src/preprocess.py", "Clip impossible vitals, 70/15/15 patient split, ffill + train medians"],
            ["Phase 3", "src/features.py", "Compute 28 backward 6h rolling vital features (38 features total)"],
            ["Phase 4", "src/train.py", "Train Logistic Regression, Random Forest, XGBoost; save validationscores.csv"],
            ["Phase 5", "src/evaluate.py", "Pick validation F1 cuts (bestcuts.json), evaluate sealed test split"],
            ["Phase 6a", "src/risklevels.py", "Set Low/Medium/High cuts (risktiers.json), save test tier table"],
            ["Phase 6b", "src/explain.py", "Compute global (3,000 rows) and single-patient TreeSHAP explanations"],
            ["Phase 7/9", "app.py, uistyle.py, uiparts.py, uicharts.py", "Streamlit Stitch UI, dual themes, interactive SHAP & Plotly charts"],
            ["Phase 10", "validationreport.py, timecheck.py, leadtime.py", "Full validation confusion counts, ICULOS ablation, alarm lead times"],
            ["Phase 11+", "src/newrecord.py, tests/*.py", "In-memory custom CSV/manual scoring, unit, AppTest, browser suites"],
        ]
        self.addTable("Pipeline Phases and Responsible Modules",
                      ["Phase", "Script(s)", "Responsibility"],
                      phaseRows, colWidthsCm=[2.2, 5.4, 8.8], fontSize=8.8)

        self.addHeading("5.4 Preprocessing, Outlier Limits, and Patient-Level Splitting", level=2)
        self.addBody(
            "In src/preprocess.py, measurements falling outside clinically plausible bounds defined in config.py "
            "(limits dictionary) are replaced with NaN before any imputation so erroneous sensor spikes do not distort "
            "rolling statistics. Unique patient identifiers are sorted lexicographically and shuffled once using "
            "np.random.RandomState(seed=42) to divide stays cleanly: 70% Train (14,235 patients), 15% Validation "
            "(3,050 patients), and 15% Sealed Test (3,051 patients). Assertions verify zero patient overlap across splits."
        )
        self.addBody(
            "Within each split separately, missing values are filled causally forward in time per patient "
            "(groupby('patientId').ffill()). Any leading hours that remain blank at admission are imputed using the "
            "median computed exclusively from the Train split (saved in models/trainmedians.csv: HR 84.0, O2Sat 98.0, "
            "Temp 36.94, SBP 119.0, MAP 77.0, DBP 59.0, Resp 18.0, Age 65.47, Gender 1.0)."
        )
        splitRows = [
            ["Train", "14,235", "554,067", "11,811", "2.13%", "1,235 (8.68%)"],
            ["Validation", "3,050", "117,473", "2,511", "2.14%", "262 (8.59%)"],
            ["Test (sealed)", "3,051", "118,675", "2,814", "2.37%", "293 (9.60%)"],
            ["Total (Set A)", "20,336", "790,215", "17,136", "2.17%", "1,790 (8.80%)"],
        ]
        self.addTable("Patient-Level Data Splits (Zero Overlap Verified)",
                      ["Split", "Patients", "Hourly Rows", "Sepsis Hours", "Row Rate", "Sepsis Patients"],
                      splitRows, colWidthsCm=[2.8, 2.2, 2.7, 2.6, 2.3, 3.8], rightAlignCols={1, 2, 3, 4, 5}, fontSize=9.0)

        limitRows = [
            ["HR (bpm)", "20 - 250", "84.0", "MAP (mmHg)", "20 - 200", "77.0"],
            ["O2Sat (%)", "50 - 100", "98.0", "DBP (mmHg)", "20 - 200", "59.0"],
            ["Temp (deg C)", "30 - 43", "36.94", "Resp (br/min)", "4 - 70", "18.0"],
            ["SBP (mmHg)", "40 - 300", "119.0", "Age (yrs) / Gender", "14 - 100 / {0,1}*", "65.47 / 1.0"],
        ]
        self.addTable("Physiological Clipping Bounds and Training Medians (*Age/Gender enforced in custom validation)",
                      ["Vital / Col", "Allowed Range", "Train Median", "Vital / Col", "Allowed Range", "Train Median"],
                      limitRows, colWidthsCm=[2.7, 2.9, 2.6, 2.7, 2.9, 2.6], rightAlignCols={2, 5}, fontSize=8.8)

        self.addHeading("5.5 Causal 6-Hour Window Features and Complete 38-Feature Catalog", level=2)
        self.addBody(
            "In src/features.py, rows are sorted by patientId and hour, and backward-only 6-hour rolling summaries "
            "(rolling(6, min_periods=1)) plus 6-hour trend change (df[vital] - shift(5), set to 0 for the first 5 hours) "
            "are derived for every vital sign. At Hour t, only Hours max(0, t-5) through t are examined—never Hour t+1. "
            "Figure 1 illustrates how HRmean smooths short spikes without using future readings."
        )
        self.addFigure("outputs/windowexample.png",
                       "Causal 6-hour backward rolling HRmean versus hourly HR leading up to first SepsisLabel = 1.",
                       maxWidthCm=14.6, maxHeightCm=7.2)

        # All 38 exact features from models/featurecolumns.json
        with open(ROOT / "models" / "featurecolumns.json") as f:
            featList = json.load(f)
        calcMap = {
            "mean": "Backward 6-hour rolling mean of vital (min_periods=1 per patient)",
            "min": "Backward 6-hour rolling minimum of vital (min_periods=1 per patient)",
            "max": "Backward 6-hour rolling maximum of vital (min_periods=1 per patient)",
            "change": "Current value minus reading 5 hours earlier (0 if hour < 5)",
        }
        baseCalc = {
            "HR": "Current cleaned/imputed heart rate (bpm)",
            "O2Sat": "Current cleaned/imputed pulse oximetry saturation (%)",
            "Temp": "Current cleaned/imputed body temperature (deg C)",
            "SBP": "Current cleaned/imputed systolic blood pressure (mmHg)",
            "MAP": "Current cleaned/imputed mean arterial pressure (mmHg)",
            "DBP": "Current cleaned/imputed diastolic blood pressure (mmHg)",
            "Resp": "Current cleaned/imputed respiration rate (breaths/min)",
            "Age": "Patient age in years (train median 65.47 if missing)",
            "Gender": "Binary indicator (0 = female, 1 = male; train median 1.0 if missing)",
            "ICULOS": "Hours since ICU admission (starts at 1 for custom records)",
        }
        featRows = []
        for idx, col in enumerate(featList, start=1):
            if col in baseCalc:
                grp, formula = "Base (Current / Static)", baseCalc[col]
            else:
                grp = "Window (6h Backward)"
                matched = False
                for sfx, desc in calcMap.items():
                    if col.endswith(sfx):
                        vital = col[:-len(sfx)]
                        formula = f"{vital}: {desc}"
                        matched = True
                        break
                if not matched:
                    formula = "Derived window statistic"
            featRows.append([str(idx), col, grp, formula])
        self.addTable("Complete List of All 38 Model Features and Exact Calculation Rules (models/featurecolumns.json)",
                      ["#", "Feature Name", "Category", "Calculation Definition"],
                      featRows, colWidthsCm=[0.9, 3.1, 3.8, 8.6], rightAlignCols={0}, fontSize=8.2)

        self.addHeading("5.6 Models, Hyperparameters, and Class-Imbalance Handling", level=2)
        self.addBody(
            "Three tabular models spanning linear baselines, bagging ensembles, and gradient boosting were trained on "
            "trainfeatures.parquet in src/train.py. To counter the 45.91:1 negative-to-positive ratio (542,256 negative "
            "hours vs. 11,811 sepsis hours), class weights inverse to class frequency were applied during fitting."
        )
        modelRows = [
            ["Logistic Regression", "StandardScaler + LogisticRegression(class_weight='balanced', max_iter=500)",
             "Linear weighted baseline; balanced positive/negative loss; no early stopping"],
            ["Random Forest", "RandomForestClassifier(n_estimators=100, max_depth=12, min_samples_leaf=50, "
                              "class_weight='balanced_subsample', n_jobs=-1, random_state=42)",
             "100 bounded-depth trees; subsample balancing prevents majority dominance"],
            ["XGBoost (Primary)", "XGBClassifier(n_estimators=400, max_depth=6, learning_rate=0.1, "
                                  "scale_pos_weight=45.9111, tree_method='hist', eval_metric='aucpr', "
                                  "early_stopping_rounds=30, random_state=42)",
             "Evaluated PR-AUC on validation split each round; stopped at best_iteration=23 (24 trees kept)"],
        ]
        self.addTable("Model Architectures and Exact Hyperparameters (src/train.py)",
                      ["Model", "Exact Hyperparameters", "Imbalance & Stopping Strategy"],
                      modelRows, colWidthsCm=[3.3, 7.3, 5.8], fontSize=8.5)

        self.addHeading("5.7 Risk Level Threshold Selection", level=2)
        self.addBody(
            "Rather than exposing only a binary alarm, src/evaluate.py and src/risklevels.py define two thresholds strictly "
            "on the validation split so sealed test metrics remain unbiased. The High threshold (0.760086, rounded 0.76 on "
            "UI cards) maximizes hourly validation F1 score on the precision-recall curve (bestcuts.json). The Medium "
            "threshold (0.452648, rounded 0.45) is chosen via cutForRecall(validLabels, validScore, 0.60) so scores >= 0.4526 "
            "capture approximately 60% of validation sepsis hours. Any score < 0.4526 maps to Low."
        )

        self.addHeading("5.8 SHAP Explainability Methodology", level=2)
        self.addBody(
            "In src/explain.py, getBooster trims the saved XGBoost model to booster[: best_iteration + 1] (the 24 active "
            "trees) and invokes shap.TreeExplainer [4] (falling back to XGBoost's native pred_contribs=True if needed). "
            "Global importance (shapimportance.csv) averages |SHAP| across 3,000 randomly sampled test hours (seed=42), "
            "while single-hour inference decomposes an individual patient row into log-odds pushes around the expected "
            "baseline value, verified to sum exactly to the raw model margin."
        )

        self.addHeading("5.9 Interactive Streamlit Dashboard", level=2)
        self.addBody(
            "Built in app.py with modular CSS tokens (src/uistyle.py), custom HTML builders (src/uiparts.py), and Stitch-"
            "styled Plotly traces (src/uicharts.py), the interface opens in wide 1440px-centered layout (300px sidebar + "
            "1100px main column) with live Light and Dark theme synchronization. Users switch across three modes via a "
            "top segmented control:"
        )
        self.addBullet("Test patient mode: ",
                       "Search by de-identified ID (e.g., p000203) or filter by outcome radio button; scrub Hour of ICU stay "
                       "from 0h to stay end without look-ahead leakage; inspect 'Read before use' and adjust live vitals inside "
                       "'What if? Change the latest vitals'.")
        self.addBullet("Upload CSV mode: ",
                       "Download samples/samplerecord.csv, drag-and-drop or browse a .csv file <= 2 MB (1-336 rows, 10 exact "
                       "columns), validate in memory without disk writes, and inspect live charts and SHAP bars.")
        self.addBullet("Manual entry mode: ",
                       "Edit or append hourly rows directly in Streamlit's interactive st.data_editor table (pre-loaded with a "
                       "6-hour starter record) and click Score.")

        self.addFigure("report_build/screenshots/testpatientmultihourlight.png",
                       "Test patient mode (Light theme, p000203 Hour 76) showing sidebar controls, risk cards, ICULOS banner, and stay charts.",
                       maxWidthCm=15.4, maxHeightCm=9.4)
        self.addFigure("report_build/screenshots/howreliablelight.png",
                       "Lower dashboard view: 'Why this score?' top-8 SHAP explanation, 'How reliable are the levels?' table, and footer.",
                       maxWidthCm=15.4, maxHeightCm=9.4)
        self.addFigure("report_build/screenshots/whatifopenlight.png",
                       "Expanded 'What if? Change the latest vitals' panel showing live sensitivity reaction (Temp set to 39.2 -> score 0.891).",
                       maxWidthCm=15.4, maxHeightCm=9.0)
        self.addFigure("report_build/screenshots/readbeforeuselight.png",
                       "Expanded 'Read before use' safety guidance accordion in Test patient mode.",
                       maxWidthCm=15.4, maxHeightCm=9.0)
        self.addFigure("report_build/screenshots/uploadcsvscoredlight.png",
                       "Upload CSV mode after scoring the 12-hour sample stay in memory (no true label available).",
                       maxWidthCm=15.4, maxHeightCm=9.0)
        self.addFigure("report/screenshots/manualentrylight.png",
                       "Manual entry mode showing editable hourly vital-sign grid and Score action button.",
                       maxWidthCm=15.4, maxHeightCm=9.0)
        self.addFigure("report/screenshots/testpatientdark.png",
                       "Test patient mode in synchronized Dark theme.",
                       maxWidthCm=15.4, maxHeightCm=9.0)

        self.addHeading("5.10 Automated Verification and Testing", level=2)
        self.addBody(
            "Three automated test suites guard correctness and UI behavior: (1) tests/testnewrecord.py (15 unit tests covering "
            "schema rules, missing/extra columns, ICULOS monotonicity, age/gender invariance, physiological bounds, blank "
            "vitals, and exact parity with Test patient scoring); (2) tests/testmodes.py (8 Streamlit AppTest state checks "
            "across all three modes); and (3) tests/testbrowser.py (end-to-end Playwright Chromium verification checking zero "
            "console errors, CSV upload/bad-file handling without tracebacks, manual scoring, live Light/Dark theme switching "
            "via Settings menu and URL embed options, and disclaimer visibility)."
        )

        # ======================== 6. FLOWCHART ========================
        self.addHeading("6. Flowchart")
        self.addBody(
            "Figure 9 maps the complete offline machine learning pipeline and online dashboard execution flow. "
            "Two explicit decision loops enforce rigor: during training, the validation early-stopping diamond tests "
            "whether validation PR-AUC improves within 30 rounds before freezing the 24-tree booster and validation-tuned "
            "risk thresholds; at inference time, custom CSV or manual inputs must pass strict in-memory schema and "
            "physiological checks before any scoring or SHAP attribution is displayed."
        )
        self.addFigure("report_build/flowchart.png",
                       "PulseGuard end-to-end architecture including the validation early-stopping and input-validation loops.",
                       maxWidthCm=15.2, maxHeightCm=18.2)

        # ======================== 7. PSEUDOCODE ========================
        self.addHeading("7. Pseudocode")
        self.addBody(
            "The three language-neutral procedures below capture the implemented logic across preprocessing/features "
            "(src/dataloader.py, src/preprocess.py, src/features.py), training/calibration (src/train.py, src/evaluate.py, "
            "src/risklevels.py), and dashboard explainability (src/newrecord.py, src/explain.py, app.py)."
        )

        self.addHeading("7.1 Data Preparation and Causal Features", level=2)
        self.addPseudoBlock([
            "PROCEDURE PrepareDataset(rawPatientFiles, physiologicalLimits):",
            "    INITIALIZE empty recordList",
            "    FOR each patientFile in rawPatientFiles (sorted):",
            "        READ hourly rows; KEEP 7 vitals, Age, Gender, ICULOS, and SepsisLabel",
            "        ASSIGN patientId from filename and sequential hour = 0, 1, 2, ...",
            "        APPEND rows to recordList",
            "    COMBINE recordList into masterTable",
            "    FOR each vital in [HR, O2Sat, Temp, SBP, MAP, DBP, Resp]:",
            "        SET readings outside physiologicalLimits[vital] to Missing",
            "    SORT unique patientIds; SHUFFLE using fixed seed 42",
            "    SPLIT patients into Train (70%), Validation (15%), and Test (15%) with ZERO overlap",
            "    FOR each split independently:",
            "        SORT rows by (patientId, hour)",
            "        APPLY forward-fill per patientId across time",
            "    COMPUTE column medians on Train split ONLY; SAVE medians to trainmedians.csv",
            "    FILL remaining leading missing cells in Train, Validation, and Test using Train medians",
            "    FOR each split, each patientId, and each vital:",
            "        COMPUTE backward 6-hour rolling mean, minimum, and maximum (min 1 hour)",
            "        COMPUTE 6-hour change = current value minus value 5 hours prior (0 if hour < 5)",
            "    RETURN featureMatrix with 38 causal columns and SepsisLabel targets",
        ])

        self.addHeading("7.2 Training, Validation Evaluation, and Risk Level Calibration", level=2)
        self.addPseudoBlock([
            "PROCEDURE TrainEvaluateAndCalibrate(TrainData, ValidationData, TestData):",
            "    COMPUTE classRatio = count(Train negative rows) / count(Train positive rows)  // 45.91",
            "    FIT Logistic Regression (standardized features, balanced class weight)",
            "    FIT Random Forest (100 trees, max depth 12, min leaf 50, balanced subsample weight)",
            "    INITIALIZE XGBoost (max 400 histogram trees, depth 6, lr 0.1, pos weight classRatio)",
            "    FOR boostingRound = 1 TO 400:",
            "        ADD decision tree to XGBoost ensemble on TrainData",
            "        COMPUTE PR-AUC on ValidationData",
            "        IF Validation PR-AUC fails to improve for 30 consecutive rounds:",
            "            STOP early and RETAIN trees up to bestRound  // iteration 23 (24 trees)",
            "    FOR each model:",
            "        SEARCH Precision-Recall curve on ValidationData ONLY for threshold maximizing F1 -> bestCut",
            "    SET HighThreshold = bestCut[XGBoost]  // 0.7601",
            "    SORT Validation positive-hour XGBoost scores; SELECT score capturing 60% recall -> MediumThreshold  // 0.4526",
            "    FREEZE models and thresholds; EVALUATE once on sealed TestData for ROC-AUC, PR-AUC, F1, and lead time",
            "    SAVE models, thresholds, and test evaluation tables",
        ])

        self.addHeading("7.3 Dashboard Scoring and SHAP Explanation", level=2)
        self.addPseudoBlock([
            "PROCEDURE ScorePatientStayInDashboard(inputMode, activeModel, thresholds, trainMedians):",
            "    KEEP all user-supplied rows strictly in memory (NEVER write custom data to disk)",
            "    IF inputMode is TestPatient:",
            "        SELECT de-identified test patientId and hour h; SLICE stay from hour 0 up to hour h only",
            "        IF 'What if?' vital edits exist THEN overwrite row h vitals with edited numbers",
            "    ELSE (UploadCSV with size <= 2 MB, or ManualEntry table):",
            "        CHECK exact 10 columns, 1 to 336 rows, numeric vitals within limits,",
            "              rising whole ICULOS >= 1, constant Age (14-100), and constant Gender (0 or 1)",
            "        IF any validation error exists THEN SHOW friendly banner (max 10 issues) and STOP",
            "        FORWARD-FILL missing vitals along stay, fill remaining blanks with trainMedians,",
            "        BUILD 38 backward 6-hour features, and SLICE up to selected hour h",
            "    COMPUTE XGBoost riskScore in [0, 1] for rows 0..h",
            "    ASSIGN riskLevel: 'High' if score >= 0.7601, 'Medium' if >= 0.4526, else 'Low'",
            "    RUN TreeSHAP on hour h feature row -> EXTRACT top 8 features by |SHAP push|",
            "    CONVERT positive/negative SHAP pushes into red/blue bars and plain-English bullets",
            "    RENDER risk cards, Risk & Vital stay charts, ICULOS caution, reliability table, and footer",
        ])

        # ======================== 8. CONCLUSION ========================
        self.addHeading("8. Conclusion")
        self.addBody(
            "PulseGuard demonstrates an end-to-end, leak-free workflow for ICU sepsis risk estimation and "
            "explanation across 20,336 hospital stays. Table 9 summarizes each objective and its verified completion status."
        )
        objStatusRows = [
            ["O1. Causal Data Pipeline", "Accomplished", "790,215 rows cleaned; 70/15/15 patient split with zero overlap"],
            ["O2. 6-Hour Window Features", "Accomplished", "38 strictly backward causal columns saved in featurecolumns.json"],
            ["O3. Multi-Model Training", "Accomplished", "LR, RF, and XGBoost (early-stopped at 24 trees) trained on Set A"],
            ["O4. Risk Level Calibration", "Accomplished", "Val cuts Medium=0.4526, High=0.7601; test High rate 15.70% vs Low 1.16%"],
            ["O5. SHAP & ICULOS Audits", "Accomplished", "Global/local TreeSHAP + timecheck ablation (ROC-AUC drops 0.7632->0.6931)"],
            ["O6. Dual-Theme Dashboard", "Accomplished", "3 modes, Light/Dark themes, What-if edits, 2 MB in-memory upload check"],
            ["O7. Automated & User Tests", "Accomplished", "15/15 unit + 8/8 AppTest + E2E Playwright; n=13 user survey analyzed"],
        ]
        self.addTable("Summary of Objectives Accomplished",
                      ["Objective", "Status", "Evidence"],
                      objStatusRows, colWidthsCm=[4.6, 2.7, 9.1], fontSize=9.0)

        self.addHeading("Validation and Sealed Test Performance", level=2)
        valRows = [
            ["Logistic Regression", "0.744", "0.9503", "0.1322", "0.2378", "0.1699", "0.7293", "0.0848", "111,042", "3,920", "1,914", "597"],
            ["Random Forest", "0.583", "0.9429", "0.1356", "0.3114", "0.1890", "0.7602", "0.0900", "109,978", "4,984", "1,729", "782"],
            ["XGBoost", "0.760", "0.9478", "0.1394", "0.2788", "0.1859", "0.7632", "0.0940", "110,642", "4,320", "1,811", "700"],
        ]
        self.addTable("Validation Split Results and Confusion Matrix Counts (n = 117,473 hours, 2,511 sepsis; outputs/validationdetails.csv)",
                      ["Model", "Cut", "Acc", "Prec", "Rec", "F1", "ROC", "PR", "TN", "FP", "FN", "TP"],
                      valRows, colWidthsCm=[2.8, 1.0, 1.15, 1.15, 1.15, 1.15, 1.15, 1.15, 1.55, 1.35, 1.35, 1.45],
                      rightAlignCols=set(range(1, 12)), fontSize=8.0)

        testRows = [
            ["Logistic Regression", "0.744", "0.9502", "0.1572", "0.2520", "0.1936", "0.7321", "0.1081", "41.6%", "8.3%", "112,060 / 3,801 / 2,105 / 709"],
            ["Random Forest", "0.583", "0.9359", "0.1511", "0.3692", "0.2144", "0.7539", "0.1184", "50.2%", "7.5%", "110,024 / 5,837 / 1,775 / 1,039"],
            ["XGBoost", "0.760", "0.9409", "0.1570", "0.3412", "0.2151", "0.7501", "0.1177", "42.7%", "2.7%", "110,707 / 5,154 / 1,854 / 960"],
        ]
        self.addTable("Sealed Test Split Results Across All Models (n = 118,675 hours, 2,814 sepsis; outputs/testscores.csv)",
                      ["Model", "Cut", "Acc", "Prec", "Rec", "F1", "ROC", "PR", "Caught", "Norm Alm", "TN / FP / FN / TP"],
                      testRows, colWidthsCm=[2.5, 0.9, 1.05, 1.05, 1.05, 1.05, 1.05, 1.05, 1.15, 1.25, 4.25],
                      rightAlignCols=set(range(1, 11)), fontSize=7.8)

        self.addBody(
            "Understanding the accuracy trap: Because 97.63% of sealed test hours (115,861 of 118,675) are non-sepsis, "
            "a dummy classifier that always predicts 'No sepsis' achieves 97.63% accuracy yet catches 0% of sepsis hours. "
            "All three learned models trade nominal accuracy (93.59%-95.02%) to recover sepsis sensitivity, reaching "
            "roughly five times the random-guess PR-AUC baseline (0.1177-0.1184 vs. 0.0237). No single model dominates "
            "every metric: Random Forest leads test ROC-AUC (0.7539 vs. 0.7501) and PR-AUC (0.1184 vs. 0.1177), whereas "
            "XGBoost achieves the highest test F1 (0.2151) with nearly one-third the false normal-patient alarm share "
            "(2.7% vs. 7.5%)."
        )
        self.addFigure("outputs/roccurves.png", "ROC curves on the sealed test split (Random Forest 0.754, XGBoost 0.750, LR 0.732).",
                       maxWidthCm=11.5, maxHeightCm=7.0)
        self.addFigure("outputs/prcurves.png", "Precision-Recall curves on the sealed test split (dashed line = 0.0237 prevalence).",
                       maxWidthCm=11.5, maxHeightCm=7.0)
        self.addFigure("outputs/confusionmatrices.png", "Test-split hourly confusion matrices at validation-tuned thresholds.",
                       maxWidthCm=15.4, maxHeightCm=5.6)

        self.addHeading("Risk Tiers, Lead Time, SHAP Drivers, and ICULOS Audit", level=2)
        tierRows = [
            ["Low (< 0.4526)", "92,633", "78.1%", "1.16%", "38.3%"],
            ["Medium (0.4526 - 0.7601)", "19,928", "16.8%", "3.89%", "27.5%"],
            ["High (>= 0.7601)", "6,114", "5.2%", "15.70%", "34.1%"],
        ]
        self.addTable("Sealed Test Tier Stratification for XGBoost (outputs/risktiers.csv)",
                      ["Risk Tier", "Hours", "Share of Hours", "Sepsis Rate Inside Tier", "Share of All Sepsis Hours"],
                      tierRows, colWidthsCm=[4.2, 2.3, 2.8, 3.6, 3.5], rightAlignCols={1, 2, 3, 4}, fontSize=9.0)
        self.addFigure("outputs/risktiers.png", "Monotonic rise in test sepsis hour rate from Low (1.16%) to High (15.70%).",
                       maxWidthCm=10.5, maxHeightCm=6.8)

        leadRows = [
            ["Medium (0.4526)", "293", "28", "265", "201", "29", "35", "46.0 (1 - 264)", "93", "57.51%"],
            ["High (0.7601)", "293", "28", "265", "106", "18", "141", "42.0 (2 - 218)", "49", "2.68%"],
        ]
        self.addTable("Test Alarm Lead-Time Summary (outputs/leadtime.csv; 28 sepsis patients positive at Hour 0)",
                      ["Tier (Cut)", "Sepsis Pts", "At Start", "Later", "Early", "At/After", "Never", "Median h (Min-Max)", ">48h Early", "Normal Pts Alarmed"],
                      leadRows, colWidthsCm=[2.2, 1.3, 1.2, 1.1, 1.1, 1.4, 1.2, 2.6, 1.6, 2.7],
                      rightAlignCols=set(range(1, 10)), fontSize=8.0)

        shapRows = [
            ["1", "ICULOS", "0.4891", "6", "Temp", "0.0699"],
            ["2", "Tempmax", "0.1340", "7", "MAPmin", "0.0675"],
            ["3", "Respmin", "0.0945", "8", "SBPmin", "0.0616"],
            ["4", "Respmean", "0.0817", "9", "HR", "0.0529"],
            ["5", "SBPmax", "0.0784", "10", "O2Satmin", "0.0514"],
        ]
        self.addTable("Top 10 Global TreeSHAP Features (3,000 test hours, seed=42; outputs/shapimportance.csv)",
                      ["Rank", "Feature", "Mean |SHAP|", "Rank", "Feature", "Mean |SHAP|"],
                      shapRows, colWidthsCm=[1.3, 3.8, 3.1, 1.3, 3.8, 3.1], rightAlignCols={0, 2, 3, 5}, fontSize=9.0)

        timeRows = [
            ["Saved XGBoost (all 38 features)", "38", "0.7632", "0.0940"],
            ["XGBoost without ICULOS", "37", "0.6931", "0.0543"],
            ["ICULOS alone (Logistic Regression)", "1", "0.6237", "0.0826"],
        ]
        self.addTable("Validation ICULOS Ablation Check (outputs/timecheck.csv)",
                      ["Model Variant", "Features", "Validation ROC-AUC", "Validation PR-AUC"],
                      timeRows, colWidthsCm=[6.8, 2.4, 3.6, 3.6], rightAlignCols={1, 2, 3}, fontSize=9.0)

        self.addFigure("outputs/shapglobal.png", "Top 15 global SHAP feature importances across 3,000 test hours.",
                       maxWidthCm=12.6, maxHeightCm=7.2)
        self.addFigure("outputs/shapbeeswarm.png", "SHAP beeswarm showing direction and feature-value spread across 3,000 test hours.",
                       maxWidthCm=12.6, maxHeightCm=8.2)
        self.addFigure("outputs/shappatient.png",
                       "Single high-risk example (patient p000188, Hour 83, score 0.918): ICULOS and fever drive High risk.",
                       maxWidthCm=12.6, maxHeightCm=6.8)

        self.addHeading("User Survey Results (n = 13)", level=2)
        self.addBody(
            "An evaluation survey built from survey/questions.md collected 13 responses (2026-12-08 to 2026-12-09). "
            "Respondents comprised 8 IT/Computer Science students (61.5%), 4 students from other fields (30.8%), and 1 "
            "respondent with a healthcare or medical background (7.7%); 7 opened PulseGuard on a phone or tablet (53.8%) "
            "and 6 used a laptop or desktop (46.2%)."
        )
        surveyRows = [
            ["Dashboard layout is easy to understand", "4.00", "84.6% (11/13)"],
            ["Risk score card & Low/Medium/High level are clear", "3.85", "61.5% (8/13)"],
            ["'Risk score over the stay' chart is easy to read", "3.62", "61.5% (8/13)"],
            ["Vital-sign trend charts are easy to read", "3.85", "69.2% (9/13)"],
            ["List of influential variables (explanation) is understandable", "3.54", "61.5% (8/13)"],
            ["'How reliable are the levels?' helped understand trust", "3.77", "69.2% (9/13)"],
            ["'Research use only' & 'Read before use' clearly visible", "3.77", "61.5% (8/13)"],
            ["'What if? Change the latest vitals' feature is easy to use", "4.00", "61.5% (8/13)"],
            ["I could use the dashboard without any help", "4.15", "76.9% (10/13)"],
            ["Explanation helped understand why model gave this risk level", "3.92", "69.2% (9/13)"],
        ]
        self.addTable("User Survey Usability Ratings (1-5 Scale, Computed with pandas from PulseGuard Dashboard Feedback.csv)",
                      ["Survey Statement", "Mean", "Rated 4 or 5 (%)"],
                      surveyRows, colWidthsCm=[10.8, 2.2, 3.4], rightAlignCols={1, 2}, fontSize=8.8)

        compRows = [
            ["Correct: 'The model estimates a higher risk and a clinician should review the case'", "4", "30.8%"],
            ["Misconception: 'The patient will definitely develop sepsis'", "3", "23.1%"],
            ["Misconception: 'The patient has already been diagnosed'", "3", "23.1%"],
            ["Uncertain: 'I am not sure'", "3", "23.1%"],
        ]
        self.addTable("User Comprehension of the 'High' Risk Level (n = 13)",
                      ["Selected Interpretation", "Count", "Share"],
                      compRows, colWidthsCm=[12.0, 2.0, 2.4], rightAlignCols={1, 2}, fontSize=8.8)
        self.addBody(
            "Open-response analysis showed 6 respondents left confusion blank and 5 left improvements blank; several praised "
            "the overall app ('Not confusing', 'Nothing needs to be improved'), whereas specific criticisms cited unfamiliar "
            "clinical/model terminology, initial confusion in the 'Model performance' section, and UI clarity on small screens. "
            "Crucially, only 4 of 13 users (30.8%) interpreted 'High' risk correctly without clinical over-certainty."
        )

        self.addHeading("Automated Test Results, Engineering Fixes, and Honest Weaknesses", level=2)
        testRunRows = [
            ["tests/testnewrecord.py", "Unit tests + Test-patient scoring parity", "15 passed / 0 failed (maxDiff=0.000000000000 on p000010)"],
            ["tests/testmodes.py", "Streamlit AppTest across all 3 input modes", "8 checks passed / 0 exceptions"],
            ["tests/testbrowser.py", "Playwright live UI, upload, manual entry, theme suite", "Defined end-to-end suite (see statusreport & code)"],
        ]
        self.addTable("Automated Software Test Coverage and Results",
                      ["Test Suite", "Scope", "Observed Result"],
                      testRunRows, colWidthsCm=[3.9, 6.2, 6.3], fontSize=8.8)

        self.addBody(
            "Three subtle UI and deployment bugs surfaced in the git history: (1) a fixed Streamlit toolbar overlay blocked "
            "pointer clicks on the top Input Mode segmented control until fixed in commit 4775de0; (2) absolute Windows "
            "paths were converted to pathlib relative paths in commit 66046c0 for Linux cloud deployment; and (3) live "
            "Settings-menu theme switching initially recolored native Streamlit widgets while leaving the main body dark "
            "(commits 8e9269d and fda3082 fixed runtime CSS synchronization). Figure 17 shows this theme-sync bug before fix."
        )
        self.addFigure("report/screenshots/bugs/liveMenuDarkLoadedPatient.png",
                       "Before-fix screenshot of the live theme-switching bug: patient dropdown turned dark while main page stayed light.",
                       maxWidthCm=14.6, maxHeightCm=8.4)

        self.addBody(
            "Honest assessment of remaining weaknesses: sealed test PR-AUC (0.1177) remains modest, leaving ~84.3% of "
            "High-tier hours as false alarms and 141 of 265 later-onset sepsis patients never triggering a High alarm prior "
            "to onset; ICULOS still provides the single largest SHAP signal; 66.22% of Temperature values depend on "
            "imputation; and only one healthcare-background reviewer participated in the small 13-person survey."
        )

        # ======================== 9. FUTURE WORK ========================
        self.addHeading("9. Future Work")
        futureItems = [
            ("External validation on PhysioNet Set B: ",
             "Evaluate frozen Set A pipelines on the 20,000 Hospital B patients without re-tuning thresholds to test "
             "cross-hospital calibration shift."),
            ("Selective laboratory biomarker integration: ",
             "Incorporate Lactate, WBC, Creatinine, and Platelets together with missingness-indicator flags so sparse labs "
             "add clinical signal without masking recording frequency."),
            ("Reducing ICULOS shortcut dependence: ",
             "Investigate time-normalized training or survival/hazard formulations so risk relies primarily on physiological "
             "trajectory rather than stay duration."),
            ("Probability calibration: ",
             "Apply Platt scaling or isotonic regression on validation scores after removing training inverse class weights "
             "so numeric outputs reflect calibrated sepsis probabilities rather than uncalibrated rankings."),
            ("Time-aware clinical utility evaluation: ",
             "Adopt the official PhysioNet Challenge 2019 normalized clinical utility function alongside hourly F1 so early "
             "warnings 6-12 hours before onset are rewarded over premature 100-hour alarms."),
            ("Clearer risk-level wording in UI: ",
             "Because 9 of 13 survey respondents misinterpreted 'High' risk as certainty or existing diagnosis, revise card "
             "subtitles to emphasize 'elevated statistical risk requiring clinician review' rather than diagnostic phrasing."),
            ("Larger, balanced usability study: ",
             "Expand feedback beyond 13 mostly student participants using stratified cohorts and standardized System Usability Scale metrics."),
            ("Formal clinician-in-the-loop testing: ",
             "Conduct structured tabletop case reviews with ICU physicians and nurses on silent historical data to measure "
             "alert fatigue and explanation usefulness before any clinical trial."),
        ]
        for lead, desc in futureItems:
            self.addBullet(lead, desc)

        # ======================== 10. REFERENCES ========================
        self.addHeading("10. References")
        refs = [
            "[1] Reyna, M. A., Josef, C. S., Jeter, R., Shashikumar, S. P., Westover, M. B., Nemati, S., Clifford, G. D., & Sharma, A. (2020). Early prediction of sepsis from clinical data: The PhysioNet/Computing in Cardiology Challenge 2019. Critical Care Medicine, 48(2), 210-217. https://physionet.org/content/challenge-2019/1.0.0/",
            "[2] Goldberger, A. L., Amaral, L. A. N., Glass, L., Hausdorff, J. M., Ivanov, P. C., Mark, R. G., Mietus, J. E., Moody, G. B., Peng, C.-K., & Stanley, H. E. (2000). PhysioBank, PhysioToolkit, and PhysioNet: Components of a new research resource for complex physiologic signals. Circulation, 101(23), e215-e220.",
            "[3] Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (pp. 785-794). ACM.",
            "[4] Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. Advances in Neural Information Processing Systems, 30, 4765-4774.",
            "[5] Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., & Duchesnay, E. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825-2830.",
            "[6] Streamlit Inc. (2026). Streamlit: A faster way to build and share data apps (Version 1.67.0) [Computer software]. https://streamlit.io",
            "[7] McKinney, W. (2010). Data structures for statistical computing in Python (pandas Version 3.1.2). Proceedings of the 9th Python in Science Conference, 56-61.",
            "[8] Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., ... Oliphant, T. E. (2020). Array programming with NumPy (Version 2.5.5). Nature, 585, 357-362.",
            "[9] Hunter, J. D. (2007). Matplotlib: A 2D graphics environment (Version 3.11.2). Computing in Science & Engineering, 9(3), 90-95.",
            "[10] Plotly Technologies Inc. (2026). Collaborative data science / Plotly Python Graphing Library (Version 7.2.0) [Computer software]. https://plotly.com",
            "[11] Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5-32.",
            "[12] Amin, M. T. (2026). PulseGuard source code repository [GitHub]. https://github.com/ranatalhaamin/pulseguard",
            "[13] Amin, M. T. (2026). PulseGuard interactive explainable sepsis early warning web dashboard [Streamlit Community Cloud]. https://pulseguardbahria.streamlit.app",
        ]
        for ref in refs:
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
            p.paragraph_format.space_after = Pt(4)
            formatRun(p.add_run(ref), size=11, color=COLOR_DARK)
            self.mdLines.append(ref)

        # ======================== APPENDICES ========================
        self.addPageBreak()
        self.addHeading("Appendix A: User Survey Questionnaire (survey/questions.md)")
        surveyQs = [
            ["Q1", "Background", "Single choice: Healthcare/medical, Student (IT/CS), Student (other), Faculty, Other"],
            ["Q2", "Device used", "Single choice: Laptop / desktop, Phone / tablet"],
            ["Q3", "Layout clarity", "1-5 Likert: 'The dashboard layout is easy to understand.'"],
            ["Q4", "Risk score & tier clarity", "1-5 Likert: 'The risk score card and the risk level (Low/Medium/High) are clear.'"],
            ["Q5", "Risk trajectory chart", "1-5 Likert: 'The Risk score over the stay chart is easy to read.'"],
            ["Q6", "Vital trend charts", "1-5 Likert: 'The vital-sign trend charts are easy to read.'"],
            ["Q7", "Explanation clarity", "1-5 Likert: 'The list of influential variables (the explanation) is understandable.'"],
            ["Q8", "Trust & reliability", "1-5 Likert: 'The How reliable are the levels? section helped me understand how far to trust.'"],
            ["Q9", "Safety disclaimers", "1-5 Likert: 'The Research use only warning and Read before use section are clearly visible.'"],
            ["Q10", "What-if usability", "1-5 Likert: 'The What if? Change the latest vitals feature is easy to use.'"],
            ["Q11", "Independent use", "1-5 Likert: 'I could use the dashboard without any help.'"],
            ["Q12", "High-risk meaning check", "Multiple choice testing whether High = higher estimated risk needing clinician review"],
            ["Q13", "Explanation value", "1-5 Likert: 'The explanation helped me understand why the model gave this risk level.'"],
            ["Q14", "Most confusing part", "Short open text: 'Which part was most confusing?'"],
            ["Q15", "One improvement", "Short open text: 'What one thing would you improve?'"],
        ]
        self.addTable("Full Survey Instrument Used for Feedback Collection (n = 13 responses)",
                      ["Item", "Topic", "Prompt / Options"],
                      surveyQs, colWidthsCm=[1.3, 4.0, 11.1], fontSize=8.5)

        self.addHeading("Appendix B: Complete Project File Inventory")
        fileRows = [
            ["app.py", "Main Streamlit dashboard entrypoint wiring all three modes, scoring, SHAP, and UI"],
            ["config.py", "Relative pathlib directories, seed=42, 7 vitals, clipping limits, 6h window parameter"],
            ["requirements.txt / requirementsdev.txt", "Pinned runtime Python packages and Playwright dev test dependency"],
            [".streamlit/config.toml & configdark.toml", "Native Streamlit Light/Dark theme palettes, typography, and widget border radius"],
            ["README.md / report/outline.md / statusreport.md", "Project overview, reporting outline, and technical verification logs"],
            ["src/dataloader.py", "Phase 1 loader ingesting PhysioNet Set A .psv stays into rawdata.parquet"],
            ["src/preprocess.py", "Phase 2 vital clipping, zero-overlap 70/15/15 split, forward-fill, train medians"],
            ["src/features.py", "Phase 3 backward 6-hour rolling mean/min/max/change generator (38 columns)"],
            ["src/train.py", "Phase 4 trainer fitting Logistic Regression, Random Forest, and XGBoost"],
            ["src/evaluate.py", "Phase 5 validation threshold tuner and sealed test evaluation + curve/CM plots"],
            ["src/risklevels.py", "Phase 6a Low/Medium/High cut calibration and test-tier table/chart generator"],
            ["src/explain.py", "Phase 6b TreeSHAP global importance and single-patient explanation generator"],
            ["src/validationreport.py / timecheck.py / leadtime.py", "Phase 10 validation confusion details, ICULOS ablation, and lead-time audits"],
            ["src/newrecord.py", "In-memory schema/bounds validator, causal prep, XGBoost scorer, sample stay"],
            ["src/uistyle.py / uiparts.py / uicharts.py", "Stitch CSS theme engine, HTML cards/badges/SHAP bars, and Plotly figures"],
            ["models/*.joblib, *.json, *.csv", "Saved trained models, 38 feature names, threshold cuts, and train medians"],
            ["outputs/*.csv, *.png", "Saved validation, test, risk tier, lead time, ICULOS check, and evaluation plots"],
            ["samples/samplerecord.csv", "12-hour valid sample CSV stay used as downloadable upload template"],
            ["tests/testnewrecord.py / testmodes.py / testbrowser.py", "15 unit tests, 8 AppTest checks, and Playwright Chromium E2E test suite"],
            ["survey/questions.md", "Structured 15-item usability and comprehension survey specification"],
        ]
        self.addTable("Repository File Structure and Purpose",
                      ["File / Path", "Purpose"],
                      fileRows, colWidthsCm=[6.0, 10.4], fontSize=8.5)

        self.addHeading("Appendix C: Complete Git Commit History (24 Commits)")
        gitRows = [
            ["e947f3b", "2026-12-01", "Phase 1 and 2: data loading, cleaning, patient split"],
            ["a3d43d3", "2026-12-01", "Phase 2 data cleaned and split by patient"],
            ["e0e0f0a", "2026-12-01", "Phase 3 window features"],
            ["e7dff80", "2026-12-02", "Phase 4 three models trained"],
            ["5ea6870", "2026-12-02", "Phase 4 results: validation scores"],
            ["2ee8e3e", "2026-12-02", "Phase 5 test evaluation"],
            ["89cb490", "2026-12-02", "Phase 6 risk levels and SHAP explanations"],
            ["8ac10c3", "2026-12-02", "Phase 7 Streamlit dashboard"],
            ["d0c21d8", "2026-12-02", "Phase 8 survey, report outline, demo script, README"],
            ["cbc260f", "2026-12-02", "Restyle dashboard to Stitch design"],
            ["9bb46e4", "2026-12-04", "Phase 10 final checks and dashboard polish"],
            ["d6a6ca0", "2026-12-04", "Add patient ID search, limitations expander and new record logic"],
            ["cea8b19", "2026-12-07", "Add risk chart markers"],
            ["d96980f", "2026-12-07", "Wire Upload CSV and Manual entry modes into dashboard"],
            ["8f86858", "2026-12-07", "Stitch design: frame and sidebar"],
            ["27d5b1c", "2026-12-07", "Stitch design: cards and tables"],
            ["7c25801", "2026-12-07", "Stitch design: charts"],
            ["eac74a8", "2026-12-07", "Stitch design: custom modes"],
            ["66046c0", "2026-12-07", "Prepare for Streamlit deployment"],
            ["4775de0", "2026-12-08", "Fix header click overlay on mode buttons"],
            ["8e9269d", "2026-12-08", "Fix theme switching"],
            ["5546e5b", "2026-12-08", "Save work in progress"],
            ["9222afb", "2026-12-08", "Add browser test"],
            ["fda3082", "2026-12-08", "Read theme key by current path"],
        ]
        self.addTable("Verified Repository Commit Log (Chronological Order)",
                      ["Hash", "Date", "Commit Message"],
                      gitRows, colWidthsCm=[2.2, 2.7, 11.5], fontSize=8.5)

    def buildAll(self, plannedToc=None, plannedFigs=None):
        self.buildCoverPage()
        self.buildFrontMatter(plannedToc or [], plannedFigs or [])
        self.buildBodySections()
        self.doc.save(str(DOCX_PATH))
        MD_PATH.write_text("\n".join(self.mdLines), encoding="utf-8")
        return self.tocEntries, self.figEntries


def exportPdfViaWord(docxPath, pdfPath):
    import win32com.client  # optional check; fallback to PowerShell COM if pywin32 absent
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    doc = word.Documents.Open(str(docxPath.resolve()))
    doc.ExportAsFixedFormat(str(pdfPath.resolve()), 17)
    doc.Close(False)
    word.Quit()


def exportPdfPowerShell(docxPath, pdfPath):
    import subprocess
    ps = (
        "$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
        f"$d = $w.Documents.Open('{str(docxPath.resolve())}'); "
        f"$d.ExportAsFixedFormat('{str(pdfPath.resolve())}', 17); "
        "$d.Close($false); $w.Quit()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def extractPageLocations(pdfPath, tocLabels, figLabels):
    doc = fitz.open(str(pdfPath))
    pageCount = len(doc)
    # Skip front-matter pages when matching actual section & figure locations (contents usually pages 2-3)
    tocPages = {}
    figPages = {}
    pagesText = [doc[i].get_text("text") for i in range(pageCount)]

    # Start searching from Section 1 body page (skipping Contents / List of Figures / Mapping)
    startIdx = 0
    for idx, txt in enumerate(pagesText):
        if "Sepsis is a life-threatening medical condition" in txt:
            startIdx = idx
            break

    for label in tocLabels:
        for i in range(startIdx, pageCount):
            # Look for standalone heading line rather than prose mention
            lines = [ln.strip() for ln in pagesText[i].splitlines()]
            if label in lines:
                tocPages[label] = i + 1
                break

    for figStr in figLabels:
        prefix = figStr.split(":")[0] + ":"
        for i in range(startIdx, pageCount):
            if prefix in pagesText[i]:
                figPages[figStr] = i + 1
                break

    doc.close()
    return pageCount, tocPages, figPages


if __name__ == "__main__":
    # Pass 1: discover exact headings and figures list (structure discovery)
    b1 = ReportBuilder()
    tocList, figList = b1.buildAll()

    # Pass 2: build full layout WITH placeholder page numbers so front-matter height is exact
    dummyToc = {lbl: "00" for _, lbl in tocList}
    dummyFig = {f"Figure {num}: {title}": "00" for num, title in figList}
    b2 = ReportBuilder(tocPages=dummyToc, figPages=dummyFig)
    b2.buildAll(plannedToc=tocList, plannedFigs=figList)
    exportPdfPowerShell(DOCX_PATH, PDF_PATH)

    tocLabels = [lbl for _, lbl in tocList]
    figLabels = [f"Figure {num}: {title}" for num, title in figList]
    pages, tocPages, figPages = extractPageLocations(PDF_PATH, tocLabels, figLabels)

    # Pass 3: rebuild with exact PDF-verified page numbers (same front-matter height -> zero drift)
    b3 = ReportBuilder(tocPages=tocPages, figPages=figPages)
    b3.buildAll(plannedToc=tocList, plannedFigs=figList)
    exportPdfPowerShell(DOCX_PATH, PDF_PATH)

    # Verify exact match against final PDF
    finalPages, verifyToc, verifyFig = extractPageLocations(PDF_PATH, tocLabels, figLabels)
    assert tocPages == verifyToc, f"TOC page drift: {tocPages} vs {verifyToc}"
    assert figPages == verifyFig, f"Figure page drift: {figPages} vs {verifyFig}"
    print(f"Built {DOCX_PATH.name}, {MD_PATH.name}, and {PDF_PATH.name}: {finalPages} pages (0 TOC/Figure drift verified)")
