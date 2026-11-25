"""Render the Markdown technical report as a new PDF using ReportLab and pypdf."""

import argparse
from html import escape
from io import BytesIO
from pathlib import Path
import re

from pypdf import PdfReader
import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle


SOURCE = Path(__file__).with_name('GENAI_PROJECT_REPORT_DRAFT.md')
INK = colors.HexColor('#152636')
MUTED = colors.HexColor('#46596A')
TEAL = colors.HexColor('#076D67')
RULE = colors.HexColor('#CAD9DF')
PAPER = colors.HexColor('#F0F6F6')
MARGIN = 50
WIDTH = A4[0] - 2 * MARGIN - 12
FONT = 'Vera'
BOLD = 'Vera-Bold'

BODY = ParagraphStyle('Body', fontName=FONT, fontSize=10, leading=14.2,
                      textColor=INK, spaceAfter=8)
TITLE = ParagraphStyle('Title', parent=BODY, fontName=BOLD, fontSize=27,
                       leading=32, spaceAfter=13, keepWithNext=True)
PAGE_TITLE = ParagraphStyle('Page title', parent=TITLE, fontSize=23, leading=26, spaceAfter=13)
SUBTITLE = ParagraphStyle('Section', parent=BODY, fontName=BOLD,
                           fontSize=12.3, leading=16, textColor=TEAL, spaceBefore=7,
                           spaceAfter=4, keepWithNext=True)
NOTE = ParagraphStyle('Note', parent=BODY, fontSize=9.4, leading=13, textColor=MUTED,
                      leftIndent=10, borderColor=RULE, borderWidth=.6, borderPadding=6,
                      backColor=PAPER, spaceBefore=5, spaceAfter=9)
CELL = ParagraphStyle('Cell', parent=BODY, fontSize=9.6, leading=13, spaceAfter=0)
TABLE_HEADER = ParagraphStyle('Header', parent=CELL, fontName=BOLD,
                              textColor=colors.white)


def inline(text):
    text = escape(text)
    text = re.sub(r'\[([^\]]+)\]\((https://[^ )]+)\)',
                  r'<link href="\2" color="#076D67"><u>\1</u></link>', text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)
    return re.sub(r'\x60([^\x60]+)\x60', r'<font name="Courier" size="9">\1</font>', text)


def report_table(block):
    def cells(line):
        return [part.strip() for part in line.strip('|').split('|')]

    labels, _, *data = block.splitlines()
    labels = cells(labels)
    fractions = {2: (.30, .70), 3: (.27, .33, .40)}[len(labels)]
    rows = [[Paragraph(inline(value), TABLE_HEADER) for value in labels]]
    for line in data:
        row = cells(line)
        if len(row) != len(labels):
            raise ValueError(f'Table row has the wrong number of cells: {line}')
        rows.append([Paragraph(inline(value), CELL) for value in row])
    table = Table(rows, colWidths=[WIDTH * fraction for fraction in fractions], hAlign='LEFT')
    table.spaceBefore, table.spaceAfter = 4, 11
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), TEAL),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [PAPER, colors.white]),
        ('LINEBELOW', (0, 1), (-1, -1), .35, RULE),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 9),
        ('RIGHTPADDING', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    return table


def story(markdown):
    for block in markdown.strip().split('\n\n'):
        if block == '<!-- pagebreak -->':
            yield PageBreak()
            continue
        if block.startswith('| '):
            yield report_table(block)
            continue
        style = BODY
        for prefix, heading in (('### ', SUBTITLE), ('## ', PAGE_TITLE), ('# ', TITLE), ('> ', NOTE)):
            if block.startswith(prefix):
                style, block = heading, block[len(prefix):]
                break
        markup = ' '.join(inline(line[:-1]) + '<br/>' if line.endswith('\\') else inline(line)
                          for line in block.splitlines())
        yield Paragraph(markup, style)


def page_furniture(canvas, doc):
    width, height = A4
    canvas.setStrokeColor(RULE)
    canvas.line(MARGIN, height - 48, width - MARGIN, height - 48)
    canvas.line(MARGIN, 49, width - MARGIN, 49)
    canvas.setFont(BOLD, 8)
    canvas.setFillColor(TEAL)
    canvas.drawString(MARGIN, height - 38, 'TACTICSCOPILOT')
    canvas.setFont(FONT, 8)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(width - MARGIN, height - 38, 'HOWEST  /  GENERATIVE AI SYSTEMS')
    canvas.drawString(MARGIN, 34, 'TECHNICAL REPORT  /  2026–2027')
    canvas.drawRightString(width - MARGIN, 34, f'{doc.page} / 3')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='A new PDF path')
    args = parser.parse_args()
    fonts = Path(reportlab.__file__).with_name('fonts')
    pdfmetrics.registerFont(TTFont(FONT, str(fonts / 'Vera.ttf')))
    pdfmetrics.registerFont(TTFont(BOLD, str(fonts / 'VeraBd.ttf')))
    pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=BOLD)
    data = BytesIO()
    doc = SimpleDocTemplate(data, pagesize=A4, rightMargin=MARGIN, leftMargin=MARGIN,
                            topMargin=61, bottomMargin=59,
                            title='TacticsCopilot | Technical project report',
                            author='Hamzzah Kattan and Hadi Hleihel')
    doc.build(list(story(SOURCE.read_text(encoding='utf8'))),
              onFirstPage=page_furniture, onLaterPages=page_furniture)
    count = len(PdfReader(data).pages)
    if count != 3:
        raise ValueError(f'Expected exactly three pages, rendered {count}')
    with args.output.open('xb') as output:
        output.write(data.getbuffer())
    print(f'{count} pages, {args.output.stat().st_size} bytes')


if __name__ == '__main__':
    main()
