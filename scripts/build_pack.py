#!/usr/bin/env python3
"""Deterministically build the PayParity EU Kit 5-sheet Excel workbook, PDF guide, ZIP, and Gumroad images."""

from __future__ import annotations

import datetime as dt
from pathlib import Path
import zipfile

import openpyxl
from openpyxl.styles import Font, PatternFill
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "dist"
ZIP_NAME = "eu-pay-transparency-2023-970-gap-analyser-pack-v1.0.zip"
XLSX_NAME = "EU_Pay_Transparency_2023_970_Pack.xlsx"
PDF_NAME = "QuickStart_PayParity_EU_Kit.pdf"

HDR_FILL = PatternFill("solid", fgColor="0F172A")
HDR_FONT = Font(color="FFFFFF", bold=True)

SAMPLE_WORKERS = [
    ("E001", "M", "Engineering", 62000, 8000),
    ("E002", "M", "Engineering", 65000, 9500),
    ("E003", "F", "Engineering", 58000, 5500),
    ("E004", "F", "Engineering", 59000, 6000),
    ("E005", "M", "Operations", 42000, 2000),
    ("E006", "F", "Operations", 41000, 1900),
    ("E007", "M", "Operations", 44000, 2500),
    ("E008", "F", "Operations", 43000, 2400),
    ("E009", "M", "Sales", 52000, 12000),
    ("E010", "M", "Sales", 54000, 14000),
    ("E011", "F", "Sales", 46000, 7000),
    ("E012", "F", "Sales", 47000, 8000),
    ("E013", "M", "Support", 34000, 0),
    ("E014", "F", "Support", 33500, 0),
    ("E015", "M", "Support", 36000, 1000),
    ("E016", "F", "Support", 35500, 900),
]


def _style_header(ws, row: int, ncol: int) -> None:
    for col in range(1, ncol + 1):
        c = ws.cell(row=row, column=col)
        c.fill = HDR_FILL
        c.font = HDR_FONT


def build_workbook(out_path: Path) -> None:
    wb = openpyxl.Workbook()

    # 1. Dashboard
    ws = wb.active
    ws.title = "Dashboard"
    ws["A1"] = "PayParity EU Kit — Directive (EU) 2023/970 Art. 9 Compliance Workbook"
    ws["A1"].font = Font(size=14, bold=True, color="0F172A")
    ws["A2"] = "Anonymised payroll analysis only (zero PII). Includes Art. 4, Art. 7, Art. 9 & Art. 10 trackers."
    ws["A4"], ws["B4"] = "Metric", "Value"
    _style_header(ws, 4, 2)
    kpis = [
        ("Total Anonymised Workers", "=COUNTA(Art9_Quartile_Calculator!A2:A501)", "0"),
        ("Mean Base Pay Gap (%)", '=IFERROR((AVERAGEIF(Art9_Quartile_Calculator!B2:B501,"M",Art9_Quartile_Calculator!D2:D501)-AVERAGEIF(Art9_Quartile_Calculator!B2:B501,"F",Art9_Quartile_Calculator!D2:D501))/AVERAGEIF(Art9_Quartile_Calculator!B2:B501,"M",Art9_Quartile_Calculator!D2:D501),0)', "0.0%"),
        ("Mean Variable Pay Gap (%)", '=IFERROR((AVERAGEIF(Art9_Quartile_Calculator!B2:B501,"M",Art9_Quartile_Calculator!E2:E501)-AVERAGEIF(Art9_Quartile_Calculator!B2:B501,"F",Art9_Quartile_Calculator!E2:E501))/AVERAGEIF(Art9_Quartile_Calculator!B2:B501,"M",Art9_Quartile_Calculator!E2:E501),0)', "0.0%"),
        ("Categories >=5% Trigger", '=COUNTIF(Category_Gap_Audit!G2:G50,"TRIGGER")', "0"),
        ("Art. 10 Joint Assessment Alert", '=IF(B8>0,"ACTION REQUIRED (6-mo remedy)","OK")', "@"),
        ("Open Art. 7 Info Requests", '=COUNTIF(Employee_Info_Request_Log!F2:F201,"Open")', "0"),
        ("Equal-Value Jobs Mapped", "=COUNTA(Equal_Value_Job_Register!A2:A101)", "0"),
    ]
    for idx, (label, formula, fmt) in enumerate(kpis, start=5):
        ws.cell(row=idx, column=1, value=label)
        cell = ws.cell(row=idx, column=2, value=formula)
        cell.number_format = fmt
    ws["A14"] = "Disclaimer: Informational planning utility only; not legal, HR, or regulatory advice."
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 28

    # 2. Equal_Value_Job_Register
    wj = wb.create_sheet("Equal_Value_Job_Register")
    wj.append(["Job_Category", "Skills_1_25", "Effort_1_25", "Responsibility_1_25", "Working_Cond_1_25", "Total_Score_100", "Equal_Value_Band"])
    _style_header(wj, 1, 7)
    jobs = [
        ("Engineering", 22, 16, 20, 8),
        ("Sales", 18, 17, 19, 10),
        ("Operations", 16, 15, 16, 12),
        ("Support", 14, 14, 13, 11),
    ]
    for r, (j, s, e, resp, wc) in enumerate(jobs, start=2):
        wj.append([
            j, s, e, resp, wc,
            f"=SUM(B{r}:E{r})",
            f'=IF(F{r}>=65,"Band A",IF(F{r}>=55,"Band B","Band C"))',
        ])
    for col, w in [("A", 18), ("B", 13), ("C", 13), ("D", 20), ("E", 19), ("F", 17), ("G", 18)]:
        wj.column_dimensions[col].width = w

    # 3. Art9_Quartile_Calculator
    wa = wb.create_sheet("Art9_Quartile_Calculator")
    wa.append(["Anon_ID", "Gender", "Job_Category", "Base_Pay", "Variable_Pay", "Total_Pay", "Quartile"])
    _style_header(wa, 1, 7)
    for r, (eid, g, cat, base, varp) in enumerate(SAMPLE_WORKERS, start=2):
        wa.append([
            eid, g, cat, base, varp,
            f"=D{r}+E{r}",
            f'=IF(F{r}="","",IF(F{r}<=PERCENTILE($F$2:$F$501,0.25),"Q1",IF(F{r}<=PERCENTILE($F$2:$F$501,0.5),"Q2",IF(F{r}<=PERCENTILE($F$2:$F$501,0.75),"Q3","Q4"))))',
        ])
    for col, w in [("A", 12), ("B", 10), ("C", 16), ("D", 14), ("E", 14), ("F", 14), ("G", 12)]:
        wa.column_dimensions[col].width = w

    # 4. Category_Gap_Audit
    wc_tab = wb.create_sheet("Category_Gap_Audit")
    wc_tab.append(["Job_Category", "Male_Count", "Female_Count", "Male_Mean_Base", "Female_Mean_Base", "Base_Gap_Pct", "Art10_Status", "Objective_Justification", "Remedy_Deadline_6Mo"])
    _style_header(wc_tab, 1, 9)
    for r, cat in enumerate(["Engineering", "Operations", "Sales", "Support"], start=2):
        wc_tab.append([
            cat,
            f'=COUNTIFS(Art9_Quartile_Calculator!$C$2:$C$501,A{r},Art9_Quartile_Calculator!$B$2:$B$501,"M")',
            f'=COUNTIFS(Art9_Quartile_Calculator!$C$2:$C$501,A{r},Art9_Quartile_Calculator!$B$2:$B$501,"F")',
            f'=IFERROR(AVERAGEIFS(Art9_Quartile_Calculator!$D$2:$D$501,Art9_Quartile_Calculator!$C$2:$C$501,A{r},Art9_Quartile_Calculator!$B$2:$B$501,"M"),0)',
            f'=IFERROR(AVERAGEIFS(Art9_Quartile_Calculator!$D$2:$D$501,Art9_Quartile_Calculator!$C$2:$C$501,A{r},Art9_Quartile_Calculator!$B$2:$B$501,"F"),0)',
            f'=IFERROR((D{r}-E{r})/D{r},0)',
            f'=IF(ABS(F{r})>=0.05,"TRIGGER","OK")',
            "Review objective gender-neutral factors",
            f'=IF(G{r}="TRIGGER",EDATE(DATE(2026,12,28),6),"")',
        ])
        wc_tab.cell(row=r, column=6).number_format = "0.0%"
        wc_tab.cell(row=r, column=9).number_format = "yyyy-mm-dd"
    for col, w in [("A", 16), ("B", 12), ("C", 14), ("D", 16), ("E", 17), ("F", 14), ("G", 13), ("H", 34), ("I", 20)]:
        wc_tab.column_dimensions[col].width = w

    # 5. Employee_Info_Request_Log
    we = wb.create_sheet("Employee_Info_Request_Log")
    we.append(["Request_ID", "Request_Date", "Job_Category", "Due_Date_2Mo", "Response_Date", "Status", "Notes"])
    _style_header(we, 1, 7)
    we.append([
        "REQ-001", dt.date(2026, 12, 10), "Engineering",
        '=IF(B2="","",EDATE(B2,2))', "", "Open",
        "Art. 7 right to pay level info (anonymised category averages)",
    ])
    we.cell(row=2, column=2).number_format = "yyyy-mm-dd"
    we.cell(row=2, column=4).number_format = "yyyy-mm-dd"
    for col, w in [("A", 13), ("B", 14), ("C", 16), ("D", 14), ("E", 14), ("F", 10), ("G", 44)]:
        we.column_dimensions[col].width = w

    wb.save(out_path)


def build_pdf(out_path: Path) -> None:
    c = canvas.Canvas(str(out_path), pagesize=A4)
    w, h = A4
    c.setFillColorRGB(0.06, 0.09, 0.16)
    c.rect(0, h - 90, w, 90, fill=1, stroke=0)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, h - 52, "PayParity EU Kit — Quick-Start Checklist")
    c.setFont("Helvetica", 10)
    c.drawString(40, h - 72, "Directive (EU) 2023/970 | Articles 4, 7, 9 & 10")

    c.setFillColorRGB(0.1, 0.1, 0.1)
    y = h - 130
    items = [
        ("1. Anonymise payroll CSV", "Strip names, emails, and national IDs before pasting into the tool or Excel."),
        ("2. Map equal-value categories", "Score skills, effort, responsibility, and working conditions in Equal_Value_Job_Register (Art. 4)."),
        ("3. Review Art. 9 quartiles & gaps", "Paste anonymised pay data into Art9_Quartile_Calculator or the browser tool."),
        ("4. Act on >=5% triggers (Art. 10)", "Document objective justification or remedy within 6 months to avoid Joint Pay Assessment."),
        ("5. Track Art. 7 requests", "Log right-to-information requests in Employee_Info_Request_Log (2-month statutory deadline)."),
    ]
    for title, body in items:
        c.setFont("Helvetica-Bold", 12)
        c.drawString(40, y, title)
        y -= 18
        c.setFont("Helvetica", 10)
        c.drawString(52, y, body)
        y -= 34

    c.setFont("Helvetica-Oblique", 9)
    c.setFillColorRGB(0.35, 0.4, 0.45)
    c.drawString(40, 56, "Disclaimer: Informational planning guide only; not legal, HR, or regulatory advice.")
    c.drawString(40, 40, "Support & bug reports: https://github.com/TrainStanding272/pay-parity-eu-kit/issues")
    c.save()


def _font(size: int, bold: bool = False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def build_images(dist_dir: Path) -> None:
    img = Image.new("RGB", (1280, 720), (15, 23, 42))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1280, 14], fill=(56, 189, 248))
    d.rounded_rectangle([64, 62, 360, 102], radius=8, fill=(56, 189, 248))
    d.text((82, 72), "DIRECTIVE (EU) 2023/970", fill=(15, 23, 42), font=_font(18, True))
    d.text((64, 140), "PayParity EU Kit", fill=(248, 250, 252), font=_font(56, True))
    d.text((64, 216), "Art. 9 Gender Pay Gap Analyser", fill=(226, 232, 240), font=_font(34, True))
    d.text((64, 260), "& Equal-Value Excel Compliance Pack", fill=(226, 232, 240), font=_font(34, True))
    y = 355
    for b in [
        "5-tab macro-free Excel pack + Quick-Start PDF",
        "Browser-only CSV analyser (zero upload, zero PII)",
        "Q1-Q4 quartiles, variable pay & >=5% triggers",
        "Art. 7 2-mo request log & 6-mo remedy tracker",
    ]:
        d.ellipse([70, y + 8, 86, y + 24], fill=(56, 189, 248))
        d.text((106, y), b, fill=(203, 213, 225), font=_font(26))
        y += 58
    d.text((64, 648), "One-time purchase £24.99  |  Zero macros  |  Zero PII", fill=(56, 189, 248), font=_font(22, True))
    img.save(dist_dir / "cover_main.png", "PNG", optimize=True)

    p = Image.new("RGB", (1280, 720), (15, 23, 42))
    dp = ImageDraw.Draw(p)
    dp.rectangle([0, 0, 1280, 12], fill=(56, 189, 248))
    dp.text((64, 54), "Inside the 5-Sheet Workbook", fill=(248, 250, 252), font=_font(40, True))
    y = 148
    for title, desc in [
        ("1. Dashboard", "Mean/median gaps, >=5% trigger count & Art. 10 alert"),
        ("2. Equal_Value_Job_Register", "Art. 4 gender-neutral 100-pt scoring & bands"),
        ("3. Art9_Quartile_Calculator", "Q1-Q4 quartile assignment & total pay formulas"),
        ("4. Category_Gap_Audit", "Per-category gap %, TRIGGER flag & 6-mo remedy"),
        ("5. Employee_Info_Request_Log", "Art. 7 pay-info request log (2-month deadline)"),
    ]:
        dp.rounded_rectangle([64, y, 1216, y + 84], radius=10, fill=(30, 41, 59), outline=(51, 65, 85), width=2)
        dp.text((90, y + 26), title, fill=(56, 189, 248), font=_font(24, True))
        dp.text((510, y + 28), desc, fill=(226, 232, 240), font=_font(22))
        y += 102
    p.save(dist_dir / "cover_preview.png", "PNG", optimize=True)

    t = Image.new("RGB", (600, 600), (15, 23, 42))
    dt_draw = ImageDraw.Draw(t)
    dt_draw.rectangle([0, 0, 600, 14], fill=(56, 189, 248))
    dt_draw.text((48, 120), "PayParity", fill=(56, 189, 248), font=_font(64, True))
    dt_draw.text((48, 200), "EU Kit", fill=(248, 250, 252), font=_font(68, True))
    dt_draw.text((48, 315), "EU 2023/970", fill=(226, 232, 240), font=_font(34, True))
    dt_draw.text((48, 362), "Gap Analyser Pack", fill=(226, 232, 240), font=_font(32, True))
    dt_draw.rounded_rectangle([48, 460, 340, 520], radius=10, fill=(56, 189, 248))
    dt_draw.text((86, 476), "5 Tabs  |  £24.99", fill=(15, 23, 42), font=_font(26, True))
    t.save(dist_dir / "thumbnail.png", "PNG", optimize=True)


def main() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    xlsx_path = DIST_DIR / XLSX_NAME
    pdf_path = DIST_DIR / PDF_NAME
    zip_path = DIST_DIR / ZIP_NAME

    build_workbook(xlsx_path)
    build_pdf(pdf_path)
    build_images(DIST_DIR)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(xlsx_path, arcname=XLSX_NAME)
        zf.write(pdf_path, arcname=PDF_NAME)
        zf.write(REPO_ROOT / "PACK_README.md", arcname="PACK_README.md")

    print(f"Built {zip_path} ({zip_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
