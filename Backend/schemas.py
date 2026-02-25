from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class RegisterIn(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class MoodIn(BaseModel):
    mood: str
    note: Optional[str] = None
    timestamp: Optional[datetime] = None

class MoodOut(BaseModel):
    id: int
    mood: str
    note: Optional[str]
    timestamp: datetime

class ChatRequest(BaseModel):
    messages: List[dict]  # for [{role: 'user', content: '...'}]

class ChatResponse(BaseModel):
    crisis: bool
    reply: Optional[str] = None
    hotlines: Optional[List[str]] = None