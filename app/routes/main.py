from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from app.models import Book, BorrowRequest, User
from app import db
from werkzeug.security import check_password_hash

main = Blueprint('main', __name__)

@main.route('/')
def index():
    recent_books = Book.query.filter_by(status='Available').order_by(Book.date_added.desc()).limit(6).all()
    return render_template('main/index.html', books=recent_books)

@main.route('/dashboard')
@login_required
def dashboard():
    # Three independent lists for the logged-in user, since they can be both
    # a book owner and a borrower at the same time:
    shared_books = Book.query.filter_by(user_id=current_user.id).order_by(Book.date_added.desc()).all()
    # incoming_requests: requests OTHERS sent for books THIS user owns (join
    # needed because BorrowRequest only stores book_id, not the owner directly)
    incoming_requests = BorrowRequest.query.join(Book).filter(
        Book.user_id == current_user.id
    ).order_by(BorrowRequest.request_date.desc()).all()
    # my_requests: requests THIS user sent for other people's books
    my_requests = BorrowRequest.query.filter_by(
        borrower_id=current_user.id
    ).order_by(BorrowRequest.request_date.desc()).all()

    return render_template('user/dashboard.html',
                           shared_books=shared_books,
                           incoming_requests=incoming_requests,
                           my_requests=my_requests)


@main.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_info':
            new_username = request.form.get('username', '').strip()
            new_email    = request.form.get('email', '').strip()
            new_phone    = request.form.get('phone', '').strip()

            if not new_username or not new_email:
                flash('Username and email cannot be empty.', 'error')
                return redirect(url_for('main.profile'))

            # Check uniqueness (excluding self)
            existing_user = User.query.filter_by(username=new_username).first()
            if existing_user and existing_user.id != current_user.id:
                flash('Username already taken. Please choose another.', 'error')
                return redirect(url_for('main.profile'))

            existing_email = User.query.filter_by(email=new_email).first()
            if existing_email and existing_email.id != current_user.id:
                flash('Email already registered by another account.', 'error')
                return redirect(url_for('main.profile'))

            current_user.username = new_username
            current_user.email    = new_email
            current_user.phone    = new_phone
            db.session.commit()
            flash('Profile updated successfully!', 'success')

        elif action == 'change_password':
            current_pw  = request.form.get('current_password', '')
            new_pw      = request.form.get('new_password', '')
            confirm_pw  = request.form.get('confirm_password', '')

            if not current_user.check_password(current_pw):
                flash('Current password is incorrect.', 'error')
                return redirect(url_for('main.profile'))

            if len(new_pw) < 6:
                flash('New password must be at least 6 characters.', 'error')
                return redirect(url_for('main.profile'))

            if new_pw != confirm_pw:
                flash('New passwords do not match.', 'error')
                return redirect(url_for('main.profile'))

            current_user.set_password(new_pw)
            db.session.commit()
            flash('Password changed successfully! Please log in again.', 'success')
            # Redirect to home after password change
            from flask_login import logout_user
            logout_user()
            return redirect(url_for('main.index'))

        return redirect(url_for('main.profile'))

    # Stats for profile
    shared_count  = Book.query.filter_by(user_id=current_user.id).count()
    borrowed_count = BorrowRequest.query.filter_by(
        borrower_id=current_user.id, status='Accepted'
    ).count()
    returned_count = BorrowRequest.query.filter_by(
        borrower_id=current_user.id, status='Returned'
    ).count()

    return render_template('user/profile.html',
                           shared_count=shared_count,
                           borrowed_count=borrowed_count,
                           returned_count=returned_count)
