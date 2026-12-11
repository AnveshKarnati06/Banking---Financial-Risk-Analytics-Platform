"""Q22: Build a downloadable Word management report from calculated aggregates.

No customer-level rows or invented metrics are included.
Requires python-docx. Returns DOCX bytes for Streamlit download_button.
"""
from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

NAVY = RGBColor(18, 42, 67)
TEAL = RGBColor(0, 125, 112)


def _currency(value: Any) -> str:
    try:
        return f"INR {float(value):,.2f}"
    except (ValueError, TypeError):
        return "Not available"


def _setup(doc: Document) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)
    normal = doc.styles['Normal']
    normal.font.name = 'Aptos'
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(7)
    for style_name, size in [('Title', 22), ('Heading 1', 15), ('Heading 2', 12)]:
        style = doc.styles[style_name]
        style.font.name = 'Aptos Display'
        style.font.size = Pt(size)
        style.font.color.rgb = NAVY
    section.header.paragraphs[0].text = 'MERIDIAN  |  BANKING RISK INTELLIGENCE'
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.text = 'Synthetic data • Management review • Not a credit decision'


def _table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Light Shading Accent 1'
    for cell, text in zip(table.rows[0].cells, headers):
        cell.text = text
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = str(value)
    doc.add_paragraph()


def build_management_report(
    kpis: dict[str, Any],
    insights: list[dict[str, str]],
    category_df=None,
    branch_df=None,
    commentary: str | None = None,
    analysis_date: str = '2026-12-01',
) -> bytes:
    """Create a professional .docx in memory using validated aggregate evidence.

    commentary is optional AI-written text; it is labeled as AI commentary.
    """
    if not kpis:
        raise ValueError('KPI results are required to generate a report.')
    if not insights:
        raise ValueError('At least one evidence-based insight is required.')

    doc = Document()
    _setup(doc)
    title = doc.add_paragraph(style='Title')
    title.add_run('Banking Financial Risk\nManagement Report')
    subtitle = doc.add_paragraph('Executive review of synthetic banking portfolio and repayment data')
    subtitle.style = 'Subtitle'
    doc.add_paragraph(f'Analysis date: {analysis_date}    |    Prepared: {datetime.now():%d %b %Y}')

    doc.add_heading('1. Executive summary', level=1)
    doc.add_paragraph(
        f"The analysed dataset contains {int(kpis.get('Total Customers', 0)):,} unique customers "
        f"and {int(kpis.get('Total Loans', 0)):,} loan applications. "
        f"Approved application value is {_currency(kpis.get('Approved Loan Amount'))}. "
        f"Recorded overdue EMI amount is {_currency(kpis.get('Recorded Overdue Amount'))}. "
        'These figures describe a synthetic training dataset and require the qualifications below.'
    )

    doc.add_heading('2. Financial KPIs', level=1)
    money_keys = {
        'Total Loan Amount', 'Approved Loan Amount', 'Average Loan Amount',
        'Total Repayments Received', 'Recorded Outstanding Amount', 'Recorded Overdue Amount',
    }
    pct_keys = {'Overdue Account Percentage', 'Due Collection Rate'}
    rows = []
    for key, value in kpis.items():
        if key in money_keys:
            formatted = _currency(value)
        elif key in pct_keys:
            formatted = f'{float(value):.2f}%'
        else:
            formatted = f'{int(value):,}' if isinstance(value, (int, float)) else str(value)
        rows.append([key, formatted])
    _table(doc, ['Indicator', 'Calculated value'], rows)

    if category_df is not None and not category_df.empty:
        doc.add_heading('3. Loan portfolio by category', level=1)
        cols = ['Loan_Type', 'Applications', 'Approved Loan Amount', 'Recorded Overdue Amount']
        available = [c for c in cols if c in category_df.columns]
        category_rows = []
        for _, row in category_df[available].iterrows():
            category_rows.append([_currency(row[c]) if 'Amount' in c else str(row[c]) for c in available])
        _table(doc, [c.replace('_', ' ') for c in available], category_rows)

    if branch_df is not None and not branch_df.empty:
        doc.add_heading('4. Branch performance: highest recorded overdue amounts', level=1)
        cols = ['Branch_Name', 'Approved Loan Amount', 'Recorded Overdue Amount']
        available = [c for c in cols if c in branch_df.columns]
        branch_rows = []
        for _, row in branch_df.head(5)[available].iterrows():
            branch_rows.append([_currency(row[c]) if 'Amount' in c else str(row[c]) for c in available])
        _table(doc, [c.replace('_', ' ') for c in available], branch_rows)

    doc.add_heading('5. Management findings and recommendations', level=1)
    for index, item in enumerate(insights, 1):
        doc.add_heading(f"{index}. {item.get('title', 'Finding')}", level=2)
        doc.add_paragraph(item.get('finding', 'No finding available.'))
        p = doc.add_paragraph()
        p.add_run('Recommended follow-up: ').bold = True
        p.add_run(item.get('recommendation', 'Review supporting data.'))

    if commentary and commentary.strip():
        doc.add_heading('6. AI-assisted management commentary', level=1)
        doc.add_paragraph(commentary.strip())
        doc.add_paragraph('AI commentary is supplementary and should be reviewed against the calculated evidence.')

    doc.add_heading('Data definitions and limitations', level=1)
    for text in [
        'Approved loan value is a proxy for issuance; actual disbursement is not recorded.',
        'Outstanding and overdue amounts represent unpaid balances in sampled EMI records, not outstanding loan principal.',
        'Overdue-account percentage uses distinct loans represented in repayment records as its denominator.',
        'High-risk flags are simple overdue-day rules and do not establish likelihood of default.',
        'The source generator may produce repayment dates inconsistent with application dates or contractual schedules.',
        'Review missing values, date anomalies and reconciliation with Excel/Power BI before external circulation.',
    ]:
        doc.add_paragraph(text, style='List Bullet')

    output = BytesIO()
    doc.save(output)
    return output.getvalue()


def build_management_pdf(
    kpis: dict[str, Any],
    insights: list[dict[str, str]],
    category_df=None,
    branch_df=None,
    commentary: str | None = None,
    analysis_date: str = '2026-12-01',
) -> bytes:
    """Create a PDF with the same sections and evidence as the Word report."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
    from xml.sax.saxutils import escape

    if not kpis or not insights:
        raise ValueError('Financial KPIs and management insights are required.')

    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=19*mm,
                                 leftMargin=19*mm, topMargin=21*mm, bottomMargin=19*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='MeridianTitle', parent=styles['Title'],
                              fontName='Helvetica-Bold', fontSize=19, leading=23,
                              textColor=colors.HexColor('#122A43'), spaceAfter=11))
    styles.add(ParagraphStyle(name='MeridianH1', parent=styles['Heading2'],
                              fontSize=12.5, leading=16, textColor=colors.HexColor('#087C70'),
                              spaceBefore=15, spaceAfter=7))
    styles.add(ParagraphStyle(name='MeridianBody', parent=styles['BodyText'],
                              fontSize=9, leading=13, spaceAfter=7))
    styles.add(ParagraphStyle(name='MeridianCell', parent=styles['BodyText'],
                              fontSize=8, leading=10))
    styles.add(ParagraphStyle(name='MeridianSmall', parent=styles['BodyText'],
                              fontSize=8, leading=11, textColor=colors.HexColor('#52667C')))

    story = []
    def para(text, style='MeridianBody'):
        story.append(Paragraph(escape(str(text)).replace('\n', '<br/>'), styles[style]))
    def heading(text):
        para(text, 'MeridianH1')
    def table(headers, rows):
        cell = lambda text: Paragraph(escape(str(text)), styles['MeridianCell'])
        data = [[cell(h) for h in headers]] + [[cell(v) for v in row] for row in rows]
        t = Table(data, repeatRows=1, hAlign='LEFT', colWidths=[document.width/len(headers)]*len(headers))
        t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#14344E')),
            ('TEXTCOLOR',(0,0),(-1,0),colors.white),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#EDF5F8')]),
            ('VALIGN',(0,0),(-1,-1),'TOP'),
            ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
            ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),
            ('LINEBELOW',(0,0),(-1,0),0.6,colors.HexColor('#16B99A')),
        ]))
        story.append(t)
        story.append(Spacer(1, 7))

    para('MERIDIAN | BANKING RISK INTELLIGENCE', 'MeridianSmall')
    para('Banking Financial Risk Management Report', 'MeridianTitle')
    para(f'Analysis date: {analysis_date} | Prepared: {datetime.now():%d %b %Y}', 'MeridianSmall')
    heading('1. Executive summary')
    para(f"The analysed dataset contains {int(kpis.get('Total Customers',0)):,} unique customers "
         f"and {int(kpis.get('Total Loans',0)):,} loan applications. "
         f"Approved application value is {_currency(kpis.get('Approved Loan Amount'))}. "
         f"Recorded overdue EMI amount is {_currency(kpis.get('Recorded Overdue Amount'))}.")
    heading('2. Financial KPIs')
    money_keys = {'Total Loan Amount','Approved Loan Amount','Average Loan Amount',
                  'Total Repayments Received','Recorded Outstanding Amount','Recorded Overdue Amount'}
    pct_keys = {'Overdue Account Percentage','Due Collection Rate'}
    rows=[]
    for key,value in kpis.items():
        if key in money_keys:
            shown=_currency(value)
        elif key in pct_keys:
            shown=f'{float(value):.2f}%'
        else:
            shown=f'{int(value):,}' if isinstance(value,(int,float)) else str(value)
        rows.append([key,shown])
    table(['Indicator','Calculated value'],rows)
    if category_df is not None and not category_df.empty:
        heading('3. Loan portfolio by category')
        cols=[c for c in ('Loan_Type','Applications','Approved Loan Amount','Recorded Overdue Amount') if c in category_df.columns]
        table([c.replace('_',' ') for c in cols],
              [[_currency(row[c]) if 'Amount' in c else str(row[c]) for c in cols]
               for _,row in category_df[cols].iterrows()])
    if branch_df is not None and not branch_df.empty:
        heading('4. Branch performance: highest recorded overdue amounts')
        cols=[c for c in ('Branch_Name','Approved Loan Amount','Recorded Overdue Amount') if c in branch_df.columns]
        table([c.replace('_',' ') for c in cols],
              [[_currency(row[c]) if 'Amount' in c else str(row[c]) for c in cols]
               for _,row in branch_df.head(5)[cols].iterrows()])
    heading('5. Management findings and recommendations')
    for index,item in enumerate(insights,1):
        parts=[Paragraph(escape(f"{index}. {item.get('title','Finding')}"),styles['MeridianH1']),
               Paragraph(escape(item.get('finding','No finding available.')),styles['MeridianBody']),
               Paragraph('<b>Recommended follow-up:</b> '+escape(item.get('recommendation','Review supporting data.')),styles['MeridianBody'])]
        story.append(KeepTogether(parts))
    if commentary and commentary.strip():
        heading('6. AI-assisted management commentary')
        para(commentary.strip())
        para('AI commentary should be reviewed against the calculated evidence.', 'MeridianSmall')
    heading('Data definitions and limitations')
    for text in [
        'Approved loan value is a proxy for issuance; actual disbursement is not recorded.',
        'Outstanding and overdue amounts are unpaid balances in sampled EMI records, not outstanding loan principal.',
        'Overdue-account percentage uses distinct loans represented in repayment records as its denominator.',
        'High-risk flags are simple overdue-day rules and do not establish likelihood of default.',
        'Source repayment dates may be inconsistent with application dates or contractual schedules.',
        'Review data quality and reconcile totals with Excel and Power BI before circulation.',
    ]:
        para('• '+text)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica',8)
        canvas.setFillColor(colors.HexColor('#52667C'))
        canvas.drawString(19*mm,12*mm,'Synthetic data | Management review | Not a credit decision')
        canvas.drawRightString(A4[0]-19*mm,12*mm,f'Page {doc.page}')
        canvas.restoreState()
    document.build(story,onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()
    