"""Report identity; administrators can override pending institutional approval."""
import os
from pathlib import Path

ADDRESS = os.getenv('AUTUMN_ADDRESS', 'All India Institute of Medical Sciences, Bhopal\nSaket Nagar, Pipalia Pende Khan, Bhopal, Madhya Pradesh 462020, India')
DISCLAIMER = os.getenv('AUTUMN_DISCLAIMER', 'This report is intended for clinical correlation only and is not valid for medico-legal purposes or use in a court of law.')

def decorate(doc):
    from docx.shared import Inches, Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    logo = Path(os.getenv('AUTUMN_LOGO', str(Path(__file__).parent / 'assets' / 'aiims-bhopal.png')))
    for section in doc.sections:
        h = section.header.add_paragraph()
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if logo.is_file():
            h.add_run().add_picture(str(logo), width=Inches(.85))
            h.add_run('\n')
        h.add_run(ADDRESS).bold = True
        f = section.footer.add_paragraph(DISCLAIMER)
        f.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in f.runs: r.font.size = Pt(8)
    # Heading terminates the preceding impression section for safe reimport.
    doc.add_heading('REPORTING TEAM', 2)
    table = doc.add_table(rows=1, cols=3)
    for cell, name in zip(table.rows[0].cells,
                          ['Dr. Shreya / Dr. Anitha', 'Dr. Suruchi Jain', 'Dr. Deepa Singh']):
        cell.text = '\n\n' + name
    doc.add_paragraph('Names identify the reporting team; they do not constitute signatures or approval.').style = 'Caption'
