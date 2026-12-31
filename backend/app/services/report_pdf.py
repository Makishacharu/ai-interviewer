from io import BytesIO

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def build_report_pdf(report: dict) -> bytes:
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=letter)
    width, height = letter
    y = height - 56

    def line(text: str, size: int = 10, gap: int = 16):
        nonlocal y
        if y < 64:
            pdf.showPage()
            y = height - 56
        pdf.setFont("Helvetica", size)
        pdf.drawString(52, y, text[:110])
        y -= gap

    line("Interview performance report", 18, 28)
    line(f"Role: {report['role']}  |  Difficulty: {report['difficulty']}")
    line(f"Overall score: {report['score']}/100", 14, 24)
    line("Question-wise feedback", 13, 20)
    for item in report["answers"]:
        line(f"Q: {item['question']}")
        line(f"Score: {item['score']}/100")
        line(f"Answer: {item['answer'] or '[Skipped]'}")
        line(f"Tip: {item['feedback'].get('improvement_tip', '')}", gap=22)
    line("Seven-day improvement plan", 13, 20)
    for day, task in enumerate(report["learning_plan"], start=1):
        line(f"Day {day}: {task}", gap=18)
    pdf.save()
    return output.getvalue()
