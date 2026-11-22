import io
import re
from datetime import datetime
from typing import Dict, Any, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    HRFlowable,
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas to calculate dynamic 'Page X of Y' and headers/footers."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))

        # Running header on pages after page 1
        if self._pageNumber > 1:
            self.drawString(54, 755, "INSTITUTIONAL EQUITY RESEARCH — AUTONOMOUS MULTI-AGENT REPORT")
            self.setStrokeColor(colors.HexColor("#E2E8F0"))
            self.setLineWidth(0.5)
            self.line(54, 747, 558, 747)

        # Running footer
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 32, page_str)
        self.drawString(54, 32, "CONFIDENTIAL — FOR RESEARCH & EDUCATIONAL PURPOSES ONLY — NOT INVESTMENT ADVICE")
        self.setStrokeColor(colors.HexColor("#E2E8F0"))
        self.setLineWidth(0.5)
        self.line(54, 44, 558, 44)

        self.restoreState()

def clean_html_tags(text: str) -> str:
    """Sanitize markdown tags for ReportLab Paragraph compatibility."""
    if not text:
        return ""
    # Convert bold **text** to <b>text</b>
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    # Convert italic *text* to <i>text</i>
    text = re.sub(r'(?<!\*)\*(?!\*)(.*?)(?<!\*)\*(?!\*)', r'<i>\1</i>', text)
    # Convert code `text` to font
    text = re.sub(r'`(.*?)`', r'<font face="Courier">\1</font>', text)
    # Remove unsupported HTML tags
    text = re.sub(r'</?(div|span|h[1-6]|p|section)[^>]*>', '', text)
    # Escape standalone ampersands not part of HTML entities
    text = re.sub(r'&(?!(?:amp|lt|gt|quot|apos);)', '&amp;', text)
    return text.strip()

def build_pdf_report(state: Dict[str, Any]) -> io.BytesIO:
    """Generate an institutional-grade PDF equity research memo using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom typography styles
    primary_color = colors.HexColor("#0F172A")  # Slate 900
    brand_blue = colors.HexColor("#0284C7")     # Sky 600
    subtext_color = colors.HexColor("#475569")  # Slate 600

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=primary_color
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=subtext_color
    )
    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=brand_blue,
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10.5,
        leading=14,
        textColor=primary_color,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )
    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13.5,
        textColor=colors.HexColor("#1E293B")
    )
    bullet_style = ParagraphStyle(
        'BulletDark',
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-10,
        spaceAfter=3
    )

    story = []

    # 1. Header Masthead
    ticker = state.get("ticker", "N/A").upper()
    company_name = state.get("company_name", ticker)
    sector = state.get("sector", "N/A")
    industry = state.get("industry", "N/A")
    fin_overview = (state.get("financial_data") or {}).get("overview", {})
    currency = fin_overview.get("currency", "USD")

    # Brand Title
    story.append(Paragraph(f"<b>EQUITY RESEARCH INITIATION REPORT</b>", ParagraphStyle(
        'CategoryTag', fontName='Helvetica-Bold', fontSize=8, textColor=brand_blue, leading=10, spaceAfter=4
    )))
    story.append(Paragraph(f"{company_name} ({ticker})", title_style))
    story.append(Spacer(1, 2))
    report_date = datetime.now().strftime("%B %d, %Y")
    story.append(Paragraph(f"Date: <b>{report_date}</b> | Sector: <b>{sector}</b> | Industry: <b>{industry}</b>", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=brand_blue, spaceBefore=2, spaceAfter=10))

    # 2. Executive Key Metrics Table Banner
    metrics_data = [
        [
            Paragraph("<b>Share Price</b>", subtitle_style),
            Paragraph(f"<b>{fin_overview.get('currentPrice', 'N/A')} {currency}</b>", body_style),
            Paragraph("<b>Trailing P/E</b>", subtitle_style),
            Paragraph(f"<b>{fin_overview.get('trailingPE', 'N/A')}</b>", body_style),
        ],
        [
            Paragraph("<b>Market Cap</b>", subtitle_style),
            Paragraph(f"<b>{fin_overview.get('marketCap', 'N/A')}</b>", body_style),
            Paragraph("<b>Forward P/E</b>", subtitle_style),
            Paragraph(f"<b>{fin_overview.get('forwardPE', 'N/A')}</b>", body_style),
        ],
        [
            Paragraph("<b>52-Wk Range</b>", subtitle_style),
            Paragraph(f"{fin_overview.get('52WeekLow', 'N/A')} - {fin_overview.get('52WeekHigh', 'N/A')}", body_style),
            Paragraph("<b>PEG Ratio</b>", subtitle_style),
            Paragraph(f"<b>{fin_overview.get('pegRatio', 'N/A')}</b>", body_style),
        ],
        [
            Paragraph("<b>Debt / Equity</b>", subtitle_style),
            Paragraph(f"{fin_overview.get('debtToEquity', 'N/A')}", body_style),
            Paragraph("<b>Operating Margin</b>", subtitle_style),
            Paragraph(f"{fin_overview.get('operatingMargins', 'N/A')}", body_style),
        ],
    ]
    t = Table(metrics_data, colWidths=[100, 150, 100, 154])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 14))

    # 3. Parse Markdown Report into Structured ReportLab Flowables
    raw_markdown = state.get("final_report", "")
    lines = raw_markdown.split("\n")
    in_table = False
    table_rows = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_table and table_rows:
                # Flush markdown table
                try:
                    styled_rows = [[Paragraph(clean_html_tags(c), body_style) for c in r] for r in table_rows]
                    tbl = Table(styled_rows)
                    tbl.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                        ('TOPPADDING', (0, 0), (-1, -1), 4),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                    ]))
                    story.append(tbl)
                    story.append(Spacer(1, 8))
                except Exception:
                    pass
                in_table = False
                table_rows = []
            continue

        # Markdown Table Detection
        if stripped.startswith("|") and stripped.endswith("|"):
            parts = [p.strip() for p in stripped.split("|")[1:-1]]
            # Skip separator line e.g. |---|---|
            if all(set(p).issubset({'-', ':', ' '}) for p in parts if p):
                continue
            in_table = True
            table_rows.append(parts)
            continue
        elif in_table:
            # Table ended
            try:
                styled_rows = [[Paragraph(clean_html_tags(c), body_style) for c in r] for r in table_rows]
                tbl = Table(styled_rows)
                tbl.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ]))
                story.append(tbl)
                story.append(Spacer(1, 8))
            except Exception:
                pass
            in_table = False
            table_rows = []

        # Headings
        if stripped.startswith("# "):
            # Main title already in masthead, skip or render secondary
            continue
        elif stripped.startswith("## "):
            text = clean_html_tags(stripped[3:])
            story.append(Paragraph(text, h1_style))
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#E2E8F0"), spaceBefore=2, spaceAfter=6))
        elif stripped.startswith("### "):
            text = clean_html_tags(stripped[4:])
            story.append(Paragraph(text, h2_style))
        elif stripped.startswith("- ") or stripped.startswith("* "):
            text = clean_html_tags(stripped[2:])
            story.append(Paragraph(f"• {text}", bullet_style))
        elif stripped.startswith("---"):
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#E2E8F0"), spaceBefore=6, spaceAfter=8))
        else:
            text = clean_html_tags(stripped)
            story.append(Paragraph(text, body_style))
            story.append(Spacer(1, 4))

    # Flush any remaining table at the end
    if in_table and table_rows:
        try:
            styled_rows = [[Paragraph(clean_html_tags(c), body_style) for c in r] for r in table_rows]
            tbl = Table(styled_rows)
            tbl.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(tbl)
        except Exception:
            pass

    # Build PDF with dynamic numbering
    doc.build(story, canvasmaker=NumberedCanvas)
    buffer.seek(0)
    return buffer
