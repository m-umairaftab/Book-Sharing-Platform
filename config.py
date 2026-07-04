import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    # SECRET_KEY signs session cookies and password-reset tokens (see auth.py).
    # Falls back to a hardcoded value only for local dev convenience.
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'book-sharing-secret-key-123'
    # DB URI: SQLite file by default; DATABASE_URL env var lets this switch to
    # e.g. PostgreSQL in production without changing any code (see README).
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///' + os.path.join(BASE_DIR, 'database.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'app', 'static', 'uploads')
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB max upload, enforced by Flask itself
