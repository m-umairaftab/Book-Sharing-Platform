import os
from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.models import Book, BorrowRequest
from app import db

book = Blueprint('book', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'epub', 'mobi', 'txt', 'zip'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@book.route('/books')
def list_books():
    books = Book.query.filter_by(status='Available').all()
    return render_template('book/list.html', books=books)

@book.route('/book/add', methods=['GET', 'POST'])
@login_required
def add_book():
    if request.method == 'POST':
        title = request.form.get('title')
        author = request.form.get('author')
        category = request.form.get('category')
        book_type = request.form.get('book_type')
        
        new_book = Book(
            title=title,
            author=author,
            category=category,
            book_type=book_type,
            user_id=current_user.id,
            status='Available'
        )
        
        if book_type == 'physical':
            new_book.location_notes = request.form.get('location_notes')
        
        elif book_type == 'digital':
            file = request.files.get('file_upload')
            download_link = request.form.get('download_link')
            
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
                full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(full_path)
                new_book.file_path = filename
            elif download_link:
                new_book.download_link = download_link
            else:
                flash('Par Digital books k liye aapko file upload ya valid link type krni hogi.', 'error')
                return redirect(url_for('book.add_book'))

        db.session.add(new_book)
        db.session.commit()
        
        flash('Your book is listed for sharing successfully!', 'info')
        return redirect(url_for('book.list_books'))
        
    return render_template('book/add_book.html')

@book.route('/book/<int:book_id>')
def book_detail(book_id):
    book_obj = Book.query.get_or_404(book_id)
    # Check if current user already requested
    existing_request = None
    if current_user.is_authenticated:
        existing_request = BorrowRequest.query.filter_by(book_id=book_id, borrower_id=current_user.id).filter(BorrowRequest.status.in_(['Pending', 'Accepted'])).first()
    return render_template('book/detail.html', book=book_obj, existing_request=existing_request)

@book.route('/book/<int:book_id>/request', methods=['GET', 'POST'])
@login_required
def request_book(book_id):
    book_obj = Book.query.get_or_404(book_id)
    
    if book_obj.user_id == current_user.id:
        flash("You cannot borrow your own book.", "error")
        return redirect(url_for('book.book_detail', book_id=book_obj.id))
        
    if book_obj.status != 'Available' and book_obj.book_type == 'physical':
        flash("This physical book is not available right now.", "error")
        return redirect(url_for('book.book_detail', book_id=book_obj.id))

    if request.method == 'POST':
        if book_obj.book_type == 'physical':
            proposed_date = request.form.get('proposed_date')
            proposed_time = request.form.get('proposed_time')
            proposed_location = request.form.get('proposed_location')
            
            new_request = BorrowRequest(
                book_id=book_obj.id,
                borrower_id=current_user.id,
                status='Pending',
                proposed_date=proposed_date,
                proposed_time=proposed_time,
                proposed_location=proposed_location
            )
            db.session.add(new_request)
            db.session.commit()
            flash("Borrow request sent to the owner!", "info")
            
        elif book_obj.book_type == 'digital':
            # Instant access requested for digital books
            new_request = BorrowRequest(book_id=book_obj.id, borrower_id=current_user.id, status='Accepted')
            book_obj.status = 'Borrowed'
            db.session.add(new_request)
            db.session.commit()
            flash("You borrowed the digital book successfully!", "info")
            
        return redirect(url_for('main.dashboard'))
        
    return render_template('book/request.html', book=book_obj)

@book.route('/request/<int:req_id>/<action>')
@login_required
def manage_request(req_id, action):
    req = BorrowRequest.query.get_or_404(req_id)
    book_obj = req.book
    
    if action == 'accept' and book_obj.user_id == current_user.id:
        req.status = 'Accepted'
        book_obj.status = 'Borrowed'
        flash('Request Accepted.', 'info')
        
    elif action == 'reject' and book_obj.user_id == current_user.id:
        req.status = 'Rejected'
        flash('Request Rejected.', 'info')
        
    elif action == 'return':
        # Logic for return
        if book_obj.book_type == 'physical' and book_obj.user_id == current_user.id:
            req.status = 'Returned'
            book_obj.status = 'Available'
            flash('Book marked as returned successfully.', 'info')
        elif book_obj.book_type == 'digital' and req.borrower_id == current_user.id:
            req.status = 'Returned'
            # For digital, if there are other active users, maybe it's still borrowed. 
            # But the requirement says "Borrower clicks Mark as returned". 
            # Let's mark it Available.
            book_obj.status = 'Available'
            flash('Digital copy marked as returned.', 'info')

    db.session.commit()
    return redirect(url_for('main.dashboard'))
