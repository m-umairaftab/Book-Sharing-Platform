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
