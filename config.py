import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///dtn.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TOKEN_MAX_AGE = int(os.getenv("TOKEN_MAX_AGE", "86400"))
    ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "")  # same-origin by default
    ENABLE_DEMO_USER = os.getenv("ENABLE_DEMO_USER", "1") == "1"
