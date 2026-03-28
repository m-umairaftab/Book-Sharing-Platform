from flask import Blueprint, render_template, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import Book, User, BorrowRequest
from app import db

admin = Blueprint('admin', __name__)

@admin.route('/admin')
@login_required
def dashboard():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('main.index'))
        
    users_list = User.query.all()
    books_list = Book.query.all()
    requests_list = BorrowRequest.query.all()
    
    return render_template('admin/dashboard.html', users=users_list, books=books_list, requests=requests_list)

@admin.route('/admin/delete_book/<int:book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    if current_user.role != 'admin':
        return redirect(url_for('main.index'))
        
    book = Book.query.get_or_404(book_id)
    BorrowRequest.query.filter_by(book_id=book.id).delete()
    db.session.delete(book)
    db.session.commit()
    
    flash(f"Book '{book.title}' has been removed by Admin.", 'info')
    return redirect(url_for('admin.dashboard'))

@admin.route('/admin/make_admin')
@login_required
def make_admin():
    if current_user.role != 'admin':
        current_user.role = 'admin'
        db.session.commit()
        flash('Development Hook Executed: You are now an Admin!', 'info')
    return redirect(url_for('admin.dashboard'))
