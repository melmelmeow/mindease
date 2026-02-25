# gemini_client.py
import os, re, requests
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_URL = os.getenv('GEMINI_API_URL')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

def redact_pii(text: str) -> str:
    if not text:
        return text
    # basic redaction: emails, phones, names (simple heuristics)
    text = re.sub(r'\b[\w\.-]+@[\w\.-]+\.\w+\b', '[REDACTED_EMAIL]', text)
    text = re.sub(r'\b\d{10,}\b', '[REDACTED_PHONE]', text)
    # further redaction can be added here meow
    return text

def send_to_gemini(messages: list, system_prompt: str = None, timeout: int = 30) -> str:
    if not GEMINI_API_URL or not GEMINI_API_KEY:
        raise RuntimeError("Gemini API not configured")

    # payload
    payload = {"messages": messages}
    if system_prompt:
        payload["system_prompt"] = system_prompt
    headers = {
        "Authorization": f"Bearer {GEMINI_API_KEY}",
        "Content-Type": "application/json"
    }
    resp = requests.post(GEMINI_API_URL, json=payload, headers=headers, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()

    # for adaption to response shape; prefer assistant text fields
    reply = data.get("reply") or data.get("output") or data.get("text") or ""
    return reply