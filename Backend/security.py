import os
import base64
from passlib.context import CryptContext
from itsdangerous import TimedJSONWebSignatureSerializer as Serializer
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv

load_dotenv()
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-change-me')

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_token(data: dict, expires_sec: int = 3600):
    s = Serializer(SECRET_KEY, expires_sec)
    return s.dumps(data).decode('utf-8')

def verify_token(token: str):
    s = Serializer(SECRET_KEY)
    try:
        data = s.loads(token)
        return data
    except Exception:
        return None

# Simple AES-GCM field encryption helpers (key derived from SECRET_KEY for demo)
def _get_key():
    # In production derive from user password + device salt using PBKDF2
    key = SECRET_KEY.encode('utf-8')[:32]
    return key

def encrypt_field(plaintext: str) -> str:
    if plaintext is None:
        return None
    key = _get_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ct = aesgcm.encrypt(nonce, plaintext.encode('utf-8'), None)
    return base64.b64encode(nonce + ct).decode('utf-8')

def decrypt_field(ciphertext_b64: str) -> str:
    if ciphertext_b64 is None:
        return None
    key = _get_key()
    data = base64.b64decode(ciphertext_b64)
    nonce = data[:12]
    ct = data[12:]
    aesgcm = AESGCM(key)
    pt = aesgcm.decrypt(nonce, ct, None)
    return pt.decode('utf-8')