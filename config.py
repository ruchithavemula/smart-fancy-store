import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///store.db")
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
    SESSION_COOKIE_SAMESITE = "Lax"
