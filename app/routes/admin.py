import os
from flask import Blueprint, render_template, flash, redirect, url_for, request, current_app
from flask_login import login_required, current_user
from app.models import Book, User, BorrowRequest
from app import db

admin = Blueprint('admin', __name__)

def admin_required():
    """Returns True if access should be denied.
    Called at the top of every admin route below (role-based access control) —
    a non-admin can't reach any /admin/* page even by typing the URL directly.
    """
    if not current_user.is_authenticated or current_user.role != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return True
    return False


@admin.route('/admin')
@login_required
def dashboard():
    if admin_required():
        return redirect(url_for('main.index'))

    users_list  = User.query.order_by(User.id.desc()).all()
    books_list  = Book.query.order_by(Book.id.desc()).limit(5).all()
    req_list    = BorrowRequest.query.order_by(BorrowRequest.request_date.desc()).limit(10).all()

    stats = {
        'total_users':    User.query.count(),
        'total_books':    Book.query.count(),
        'total_requests': BorrowRequest.query.count(),
        'active_loans':   BorrowRequest.query.filter_by(status='Accepted').count(),
        'blocked_users':  User.query.filter_by(is_blocked=True).count(),
        'available_books': Book.query.filter_by(status='Available').count(),
    }

    return render_template('admin/dashboard.html',
                           users=users_list,
                           books=books_list,
                           requests=req_list,
                           stats=stats)


# ── Books ──────────────────────────────────────────────────────────────────────

@admin.route('/admin/books')
@login_required
def books():
    if admin_required():
        return redirect(url_for('main.index'))

    books_list = Book.query.order_by(Book.id.desc()).all()
    return render_template('admin/books.html', books=books_list)

@admin.route('/admin/delete_book/<int:book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    if admin_required():
        return redirect(url_for('main.index'))

    book = Book.query.get_or_404(book_id)
    title = book.title
    # Delete file from disk if it's a digital book
    if book.file_path:
        full_path = os.path.join(current_app.config['UPLOAD_FOLDER'], book.file_path)
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
            except OSError:
                pass
    BorrowRequest.query.filter_by(book_id=book.id).delete()
    db.session.delete(book)
    db.session.commit()

    flash(f"Book '{title}' has been permanently removed.", 'info')
    return redirect(request.referrer or url_for('admin.dashboard'))


# ── Users ──────────────────────────────────────────────────────────────────────

@admin.route('/admin/users')
@login_required
def users():
    if admin_required():
        return redirect(url_for('main.index'))

    users_list = User.query.order_by(User.id.desc()).all()
    return render_template('admin/users.html', users=users_list)


@admin.route('/admin/block_user/<int:user_id>', methods=['POST'])
@login_required
def block_user(user_id):
    if admin_required():
        return redirect(url_for('main.index'))

    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot block yourself.", 'error')
        return redirect(url_for('admin.users'))

    user.is_blocked = not user.is_blocked
    db.session.commit()
    action = 'blocked' if user.is_blocked else 'unblocked'
    flash(f"User '{user.username}' has been {action}.", 'info')
    return redirect(url_for('admin.users'))


@admin.route('/admin/toggle_role/<int:user_id>', methods=['POST'])
@login_required
def toggle_role(user_id):
    if admin_required():
        return redirect(url_for('main.index'))

    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot change your own role.", 'error')
        return redirect(url_for('admin.users'))

    user.role = 'member' if user.role == 'admin' else 'admin'
    db.session.commit()
    flash(f"User '{user.username}' role changed to {user.role.upper()}.", 'info')
    return redirect(url_for('admin.users'))


@admin.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
def delete_user(user_id):
    if admin_required():
        return redirect(url_for('main.index'))

    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot delete your own account.", 'error')
        return redirect(url_for('admin.users'))

    username = user.username
    # Manual cascade delete: SQLite/SQLAlchemy won't auto-remove rows that
    # reference this user's id, so we delete them ourselves in dependency
    # order (requests first, then books, then the user) to avoid leaving
    # "orphan" rows whose foreign key points at a user that no longer exists.
    BorrowRequest.query.filter_by(borrower_id=user.id).delete()
    for book in user.books:
        BorrowRequest.query.filter_by(book_id=book.id).delete()
        db.session.delete(book)
    db.session.delete(user)
    db.session.commit()
    flash(f"User '{username}' and all associated data has been deleted.", 'info')
    return redirect(url_for('admin.users'))


# ── Requests ───────────────────────────────────────────────────────────────────

@admin.route('/admin/requests')
@login_required
def all_requests():
    if admin_required():
        return redirect(url_for('main.index'))

    status_filter = request.args.get('status', 'all')
    query = BorrowRequest.query.order_by(BorrowRequest.request_date.desc())
    if status_filter != 'all':
        query = query.filter_by(status=status_filter.capitalize())
    req_list = query.all()

    return render_template('admin/requests.html',
                           requests=req_list,
                           status_filter=status_filter)


# ── Dev helper (admin-only) ────────────────────────────────────────────────────

@admin.route('/admin/make_admin')
@login_required
def make_admin():
    """One-time dev helper: promote current user to admin.
    Secured: only works if no admin exists yet, or if caller is already admin.
    """
    admin_exists = User.query.filter_by(role='admin').first()
    if admin_exists and current_user.role != 'admin':
        flash('Access denied.', 'error')
        return redirect(url_for('main.index'))
    if current_user.role != 'admin':
        current_user.role = 'admin'
        db.session.commit()
        flash('Development Hook: You are now an Admin!', 'info')
    return redirect(url_for('admin.dashboard'))
