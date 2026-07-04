from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

# db and login_manager are created here (not inside create_app) so that
# models.py and the route blueprints can `from app import db` without
# needing an app instance yet. init_app() below binds them to the real app.
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'          # where @login_required redirects to
login_manager.login_message_category = 'info'

# App Factory pattern: building the app inside a function (instead of a
# bare module-level `app = Flask(__name__)`) avoids circular imports between
# app/__init__.py, models.py and the route blueprints, and lets tests build
# multiple app instances with different configs.
def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    # Blueprints split the app into independent modules (auth, books, admin, main)
    # instead of one giant routes file.
    from app.routes.main import main
    from app.routes.auth import auth
    from app.routes.book import book
    from app.routes.admin import admin

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(book)
    app.register_blueprint(admin)

    with app.app_context():
        # Import models so SQLAlchemy registers the tables, then create any
        # that don't exist yet. NOTE: this only creates missing tables, it
        # does not alter existing ones — see check_db.py for schema changes.
        from app import models
        db.create_all()

    from flask import request, redirect, flash, url_for
    @app.errorhandler(413)
    def request_entity_too_large(error):
        # Fires when an uploaded file exceeds MAX_CONTENT_LENGTH (config.py)
        flash('File is too large. Maximum file size allowed is 50MB.', 'error')
        return redirect(request.referrer or url_for('book.add_book'))

    return app
