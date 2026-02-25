import tempfile, os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from db import SessionLocal
from models import MoodEntry
from security import decrypt_field

def generate_pdf_report(user_id: int):
    session = SessionLocal()
    moods = session.query(MoodEntry).filter(MoodEntry.user_id == user_id).order_by(MoodEntry.timestamp).all()
    fd, path = tempfile.mkstemp(suffix='.pdf')
    os.close(fd)
    c = canvas.Canvas(path, pagesize=letter)
    y = 750
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, y, "MindEase Emotional Report")
    y -= 30
    c.setFont("Helvetica", 10)
    for m in moods:
        note = decrypt_field(m.note_encrypted) if m.note_encrypted else ""
        line = f"{m.timestamp.strftime('%Y-%m-%d %H:%M')} — {m.mood} — {note}"
        c.drawString(40, y, line[:1000])
        y -= 14
        if y < 60:
            c.showPage()
            y = 750
    c.save()
    return path