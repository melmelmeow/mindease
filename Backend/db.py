import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv('DB_PATH', './mindease.db')
DATABASE_URL = f"sqlite:///{DB_PATH}"

# For SQLCipher use: sqlite+pysqlcipher://:password@/path/to/db
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db(Base):
    Base.metadata.create_all(bind=engine)