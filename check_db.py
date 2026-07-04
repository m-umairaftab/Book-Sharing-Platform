# Dev-only helper: db.create_all() (used in app/__init__.py) only creates
# MISSING tables, it never alters a table that already exists with an old
# schema. This script detects that situation (checks whether a known column
# is present) and re-syncs the schema by dropping + recreating all tables.
#
# WARNING: db.drop_all() deletes all existing data. This is fine for
# development/prototype use, but a real production app would use a proper
# migration tool (Flask-Migrate / Alembic) so schema changes don't wipe data.
from app import create_app, db
from app.models import Book, User, BorrowRequest
from sqlalchemy import inspect

app = create_app()

with app.app_context():
    inspector = inspect(db.engine)
    columns = [c['name'] for c in inspector.get_columns('borrow_request')]
    print(f"BorrowRequest columns: {columns}")

    if 'proposed_date' not in columns:
        print("Schema mismatch detected! Synchronizing database (dropping and recreating for development)...")
        db.drop_all()
        db.create_all()
        print("Database synchronized successfully.")
    else:
        print("Schema is in sync.")
