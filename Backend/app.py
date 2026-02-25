import os
from fastapi import FastAPI, HTTPException, Depends, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from dotenv import load_dotenv

load_dotenv()

from db import SessionLocal, init_db
from models import Base, User, MoodEntry, ChatMessage, JournalEntry, Setting
from schemas import RegisterIn, TokenOut, MoodIn, ChatRequest, ChatResponse
from security import hash_password, verify_password, create_token, encrypt_field, decrypt_field
from gemini_client import send_to_gemini, redact_pii
from crisis import detect_crisis
from export import generate_pdf_report

# Initialize DB
init_db(Base)

app = FastAPI(title="MindEase Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8100", "http://127.0.0.1:8100"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/api/auth/register", response_model=TokenOut)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    user = User(username=payload.username, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_token({"user_id": user.id})
    return {"access_token": token}

@app.post("/api/auth/login", response_model=TokenOut)
def login(payload: RegisterIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token({"user_id": user.id})
    return {"access_token": token}

def get_user_from_token(token: str, db: Session):
    from security import verify_token
    data = verify_token(token)
    if not data:
        return None
    user = db.query(User).filter(User.id == data.get("user_id")).first()
    return user

@app.post("/api/mood", status_code=201)
def add_mood(mood_in: MoodIn, request: Request, db: Session = Depends(get_db)):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user = get_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    note_enc = encrypt_field(mood_in.note) if mood_in.note else None
    entry = MoodEntry(user_id=user.id, mood=mood_in.mood, note_encrypted=note_enc, timestamp=mood_in.timestamp)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {"status": "ok", "id": entry.id}

@app.get("/api/moods")
def list_moods(request: Request, db: Session = Depends(get_db)):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user = get_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    rows = db.query(MoodEntry).filter(MoodEntry.user_id == user.id).order_by(MoodEntry.timestamp.desc()).all()
    out = []
    for r in rows:
        out.append({
            "id": r.id,
            "mood": r.mood,
            "note": decrypt_field(r.note_encrypted) if r.note_encrypted else None,
            "timestamp": r.timestamp.isoformat()
        })
    return out

@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest, request: Request, db: Session = Depends(get_db)):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user = get_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    last_msg = req.messages[-1].get("content", "") if req.messages else ""
    if detect_crisis(last_msg):
        return {"crisis": True, "hotlines": ["988", "741741"]}
    # redact PII
    redacted_messages = []
    for m in req.messages:
        content = m.get("content", "")
        content = redact_pii(content)
        redacted_messages.append({"role": m.get("role"), "content": content})
    # system prompt
    system_prompt = (
        "You are an empathetic support companion for students. Provide supportive, non-diagnostic responses. "
        "Encourage help-seeking and provide resources when appropriate. Do not provide medical advice."
    )
    try:
        reply = send_to_gemini(redacted_messages, system_prompt=system_prompt)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI service error: {str(e)}")
    # persist conversation (encrypted)
    from security import encrypt_field
    db.add(ChatMessage(user_id=user.id, role="user", content_encrypted=encrypt_field(last_msg)))
    db.add(ChatMessage(user_id=user.id, role="assistant", content_encrypted=encrypt_field(reply)))
    db.commit()
    return {"crisis": False, "reply": reply}

@app.post("/api/detect-crisis")
def detect_endpoint(payload: dict):
    text = payload.get("text", "")
    return {"crisis": detect_crisis(text)}

@app.get("/api/export/report")
def export_report(request: Request, db: Session = Depends(get_db)):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    user = get_user_from_token(token, db)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    path = generate_pdf_report(user.id)
    return FileResponse(path, filename="mindease_report.pdf", media_type="application/pdf")