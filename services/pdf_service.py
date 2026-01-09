from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

def build_pdf(alerts):
    path = "/tmp/alerts.pdf"
    c = canvas.Canvas(path, pagesize=A4)
    y = 800

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "PPE Alert Report")
    y -= 40

    c.setFont("Helvetica", 10)

    for alert in alerts:
        msg = f"{alert.get('timestamp')} - {alert.get('message')}"
        c.drawString(50, y, msg)
        y -= 18

        if y < 40:  # next page if needed
            c.showPage()
            c.setFont("Helvetica", 10)
            y = 800

    c.save()
    return path
