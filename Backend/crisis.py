HIGH_RISK_KEYWORDS = [
    'suicide', 'kill myself', 'end my life', 'hurt myself', 'i want to die', 'no reason to live'
]

def detect_crisis(text: str) -> bool:
    if not text:
        return False
    t = text.lower()
    for kw in HIGH_RISK_KEYWORDS:
        if kw in t:
            return True
    return False