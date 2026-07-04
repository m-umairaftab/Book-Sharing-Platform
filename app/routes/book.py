import os
from flask import (
    Blueprint,
    render_template,
    request,
    flash,
    redirect,
    url_for,
    current_app,
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.models import Book, BorrowRequest
from app import db


def delete_book_file(file_path):
    """Safely delete uploaded file from disk if it exists."""
    if file_path:
        full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], file_path)
        if os.path.exists(full_path):
            try:
                os.remove(full_path)
            except OSError:
                pass  # Log in production


book = Blueprint("book", __name__)

ALLOWED_EXTENSIONS = {"pdf", "epub", "mobi", "txt", "zip"}


def allowed_file(filename):
    # Whitelist check so users can't upload arbitrary/executable file types.
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@book.route("/books")
def list_books():
    query = Book.query.filter_by(status="Available")
    if current_user.is_authenticated:
        # Hide the logged-in user's own listings from the public browse page
        # (a user can't request to borrow their own book).
        query = query.filter(Book.user_id != current_user.id)
    books = query.all()
    return render_template("book/list.html", books=books)


@book.route("/book/add", methods=["GET", "POST"])
@login_required
def add_book():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        category = request.form.get("category", "")
        book_type = request.form.get("book_type", "")

        new_book = Book(
            title=title,
            author=author,
            category=category,
            book_type=book_type,
            user_id=current_user.id,
            status="Available",
        )

        if book_type == "physical":
            new_book.location_notes = request.form.get("location_notes", "")

        elif book_type == "digital":
            file = request.files.get("file_upload")
            download_link = request.form.get("download_link", "").strip()

            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
                full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
                file.save(full_path)
                new_book.file_path = filename
            elif download_link:
                new_book.download_link = download_link
            else:
                flash(
                    "Digital books ke liye file upload ya valid link type karni hogi.",
                    "error",
                )
                # Preserve form data so user doesn't lose what they typed
                return render_template("book/add_book.html", form_data=request.form)

        db.session.add(new_book)
        db.session.commit()

        flash("Your book is listed for sharing successfully! 🎉", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("book/add_book.html", form_data=None)


@book.route("/book/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def edit_book(book_id):
    book_obj = Book.query.get_or_404(book_id)

    # Only owner can edit
    if book_obj.user_id != current_user.id:
        flash("You can only edit your own books.", "error")
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        book_obj.title = request.form.get("title", book_obj.title)
        book_obj.author = request.form.get("author", book_obj.author)
        book_obj.category = request.form.get("category", book_obj.category)

        if book_obj.book_type == "physical":
            book_obj.location_notes = request.form.get(
                "location_notes", book_obj.location_notes
            )
        elif book_obj.book_type == "digital":
            download_link = request.form.get("download_link", "")
            file = request.files.get("file_upload")
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
                file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
                book_obj.file_path = filename
                book_obj.download_link = None
            elif download_link:
                book_obj.download_link = download_link
                book_obj.file_path = None

        db.session.commit()
        flash("Book updated successfully!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("book/edit_book.html", book=book_obj)


@book.route("/book/<int:book_id>/delete", methods=["POST"])
@login_required
def delete_book_user(book_id):
    book_obj = Book.query.get_or_404(book_id)

    if book_obj.user_id != current_user.id:
        flash("You can only delete your own books.", "error")
        return redirect(url_for("main.dashboard"))

    title = book_obj.title
    # BUG FIX 1: Delete physical file from disk before removing DB record
    delete_book_file(book_obj.file_path)
    BorrowRequest.query.filter_by(book_id=book_obj.id).delete()
    db.session.delete(book_obj)
    db.session.commit()
    flash(f"Book '{title}' has been deleted.", "info")
    return redirect(url_for("main.dashboard"))


@book.route("/book/<int:book_id>")
def book_detail(book_id):
    book_obj = Book.query.get_or_404(book_id)
    existing_request = None
    if current_user.is_authenticated:
        existing_request = (
            BorrowRequest.query.filter_by(book_id=book_id, borrower_id=current_user.id)
            .filter(BorrowRequest.status.in_(["Pending", "Accepted"]))
            .first()
        )
    return render_template(
        "book/detail.html", book=book_obj, existing_request=existing_request
    )


@book.route("/book/<int:book_id>/request", methods=["GET", "POST"])
@login_required
def request_book(book_id):
    # Creates a BorrowRequest ('Pending'). Physical books also collect a
    # proposed date/time/location for the offline handover; digital books
    # don't need one since access is granted instantly once accepted.
    book_obj = Book.query.get_or_404(book_id)

    if book_obj.user_id == current_user.id:
        flash("You cannot borrow your own book.", "error")
        return redirect(url_for("book.book_detail", book_id=book_obj.id))

    if book_obj.status != "Available" and book_obj.book_type == "physical":
        # Digital books stay requestable even while one is "Borrowed" — only
        # one physical copy exists at a time, but a digital file has no such limit.
        flash("This physical book is not available right now.", "error")
        return redirect(url_for("book.book_detail", book_id=book_obj.id))

    if request.method == "POST":
        if book_obj.book_type == "physical":
            proposed_date = request.form.get("proposed_date")
            proposed_time = request.form.get("proposed_time")
            proposed_location = request.form.get("proposed_location")

            new_request = BorrowRequest(
                book_id=book_obj.id,
                borrower_id=current_user.id,
                status="Pending",
                proposed_date=proposed_date,
                proposed_time=proposed_time,
                proposed_location=proposed_location,
            )
            db.session.add(new_request)
            db.session.commit()
            flash("Borrow request sent to the owner!", "info")

        elif book_obj.book_type == "digital":
            new_request = BorrowRequest(
                book_id=book_obj.id, borrower_id=current_user.id, status="Pending"
            )
            db.session.add(new_request)
            db.session.commit()
            flash(
                "Borrow request sent to the owner! You will get access once approved.",
                "info",
            )

        return redirect(url_for("main.dashboard"))

    return render_template("book/request.html", book=book_obj)


@book.route("/request/<int:req_id>/<action>")
@login_required
def manage_request(req_id, action):
    # One endpoint handles all 3 actions on a BorrowRequest: accept / reject
    # (by the book's owner) and return (by whichever side actually has the
    # book — owner for physical, borrower for digital). Each branch below
    # re-checks that current_user is the right person for that action, so
    # this route can't be misused just by changing the URL.
    req = BorrowRequest.query.get_or_404(req_id)
    book_obj = req.book

    if action == "accept" and book_obj.user_id == current_user.id:
        req.status = "Accepted"
        book_obj.status = "Borrowed"
        # BUG FIX 2: Auto-reject all other pending requests for this book
        # (only one borrower can hold a book at a time, so once one request
        # is accepted the rest no longer make sense).
        other_pending = BorrowRequest.query.filter(
            BorrowRequest.book_id == book_obj.id,
            BorrowRequest.id != req.id,
            BorrowRequest.status == "Pending",
        ).all()
        for other_req in other_pending:
            other_req.status = "Rejected"
        flash(
            "Request Accepted. Other pending requests have been automatically rejected.",
            "info",
        )

    elif action == "reject" and book_obj.user_id == current_user.id:
        req.status = "Rejected"
        flash("Request Rejected.", "info")

    elif action == "return":
        # "Return" flips the book back to Available so it can be borrowed
        # again. Physical: the owner confirms they physically got it back.
        # Digital: the borrower marks their own access as ended.
        if book_obj.book_type == "physical" and book_obj.user_id == current_user.id:
            req.status = "Returned"
            book_obj.status = "Available"
            flash("Book marked as returned successfully.", "info")
        elif book_obj.book_type == "digital" and req.borrower_id == current_user.id:
            req.status = "Returned"
            book_obj.status = "Available"
            flash("Digital copy marked as returned.", "info")

    db.session.commit()
    return redirect(url_for("main.dashboard"))
