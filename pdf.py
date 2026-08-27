import os

from fpdf import FPDF

OUTPUT_DIR = "generated"


def build_circular(title, date, content, filename):
    """Render a circular as a PDF and return the path it was written to."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "Circular", ln=True, align='C')

    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, f"Title: {title}", ln=True)
    pdf.set_font("Arial", '', 12)
    pdf.multi_cell(0, 10, f"Date: {date}\n\n{content}")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(OUTPUT_DIR, filename)
    pdf.output(filepath)
    return filepath
