from datetime import datetime
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='member') # 'member' or 'admin'
    phone = db.Column(db.String(20), nullable=True)
    is_blocked = db.Column(db.Boolean, nullable=False, default=False)
    books = db.relationship('Book', backref='owner', lazy=True)
    borrow_requests_sent = db.relationship('BorrowRequest', foreign_keys='BorrowRequest.borrower_id', backref='borrower', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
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
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    borrower_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    status = db.Column(db.String(20), nullable=False, default='Pending') # Pending, Accepted, Rejected, Returned
    
    # Details for Physical exchange
    proposed_date = db.Column(db.String(50), nullable=True)
    proposed_time = db.Column(db.String(50), nullable=True)
    proposed_location = db.Column(db.String(200), nullable=True)
    
    request_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
