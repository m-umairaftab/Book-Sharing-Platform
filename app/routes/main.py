from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Book, BorrowRequest

main = Blueprint('main', __name__)

@main.route('/')
def index():
    recent_books = Book.query.filter_by(status='Available').order_by(Book.date_added.desc()).limit(6).all()
    return render_template('main/index.html', books=recent_books)

@main.route('/dashboard')
@login_required
def dashboard():
    shared_books = Book.query.filter_by(user_id=current_user.id).order_by(Book.date_added.desc()).all()
    
    # Requests on books owned by me
    incoming_requests = BorrowRequest.query.join(Book).filter(Book.user_id == current_user.id).order_by(BorrowRequest.request_date.desc()).all()
    
    # Books I have requested from others
    my_requests = BorrowRequest.query.filter_by(borrower_id=current_user.id).order_by(BorrowRequest.request_date.desc()).all()
    
    return render_template('user/dashboard.html', 
                           shared_books=shared_books, 
                           incoming_requests=incoming_requests, 
                           my_requests=my_requests)
