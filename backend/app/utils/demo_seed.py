"""Sample resume PDF generator for testing and optional sample preview."""

import io
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def build_demo_resume_pdf_bytes() -> bytes:
    """Generate a clean sample engineering student resume PDF in memory."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.setTitle("Sample Engineering Student Resume")
    lines = [
        "AARAV VERMA — B.Tech Computer Science & Engineering",
        "College: COEP Technological University | Expected Graduation: 2028",
        "",
        "TECHNICAL SKILLS",
        "Languages: Python, SQL | Tools: Git, Pandas, Scikit-learn",
        "",
        "PROJECTS",
        "1. Expense Tracker CLI & Analytics (Python, SQL)",
        "   - Built a categorized expense tracker storing monthly records in SQLite.",
        "2. Exploratory Sales Summary (Python, Pandas)",
        "   - Cleaned 10,000+ retail CSV rows and generated summary KPI charts.",
    ]
    y = 740
    for line in lines:
        c.drawString(54, y, line)
        y -= 20
    c.save()
    return buf.getvalue()
