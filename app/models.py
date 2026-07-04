# Database models (SQLAlchemy ORM). Each class = one table.
# Relationships:
#   User (1) --- (many) Book          via Book.user_id
#   User (1) --- (many) BorrowRequest via BorrowRequest.borrower_id
#   Book (1) --- (many) BorrowRequest via BorrowRequest.book_id
from datetime import datetime
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

@login_manager.user_loader
def load_user(user_id):
    # Flask-Login calls this on every request to reload the logged-in user
    # from the id stored in the session cookie.
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    # UserMixin (Flask-Login) supplies is_authenticated/is_active/get_id() etc.
    # so Flask-Login can manage sessions without us writing that boilerplate.
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='member') # 'member' or 'admin'
    phone = db.Column(db.String(20), nullable=True)
    is_blocked = db.Column(db.Boolean, nullable=False, default=False)
    books = db.relationship('Book', backref='owner', lazy=True)
    # foreign_keys= is required here: BorrowRequest has two columns that both
    # point at User (borrower_id here, and book.user_id indirectly for the
    # owner), so SQLAlchemy can't auto-detect which one this relationship
    # should use unless we say so explicitly.
    borrow_requests_sent = db.relationship('BorrowRequest', foreign_keys='BorrowRequest.borrower_id', backref='borrower', lazy=True)

    def set_password(self, password):
        # Never store raw passwords — only the one-way hash.
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        # Hashes the input and compares to the stored hash (hash is not reversible).
        return check_password_hash(self.password_hash, password)

class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    book_type = db.Column(db.String(20), nullable=False) # 'physical' or 'digital'
    status = db.Column(db.String(20), nullable=False, default='Available') # Available, Borrowed

    # For physical books
    location_notes = db.Column(db.Text, nullable=True)

    # For digital books
    file_path = db.Column(db.String(200), nullable=True)
    download_link = db.Column(db.String(200), nullable=True)

    date_added = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    requests = db.relationship('BorrowRequest', foreign_keys='BorrowRequest.book_id', backref='book', lazy=True)

class BorrowRequest(db.Model):
    # Represents one borrow attempt: a borrower asking to borrow one book.
    # Its status is the core of the borrowing workflow:
    #   Pending -> Accepted -> Returned   (owner approves, then book comes back)
    #   Pending -> Rejected               (owner declines)
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    borrower_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    status = db.Column(db.String(20), nullable=False, default='Pending') # Pending, Accepted, Rejected, Returned

    # Details for Physical exchange (only set when the related Book is 'physical')
    proposed_date = db.Column(db.String(50), nullable=True)
    proposed_time = db.Column(db.String(50), nullable=True)
    proposed_location = db.Column(db.String(200), nullable=True)

    request_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
