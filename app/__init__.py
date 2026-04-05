from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    # Register blueprints
    from app.routes.main import main
    from app.routes.auth import auth
    from app.routes.book import book
    from app.routes.admin import admin

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(book)
    app.register_blueprint(admin)

    with app.app_context():
        # import models to let SQLAlchemy know they exist
        from app import models
        db.create_all()

    from flask import request, redirect, flash, url_for
    @app.errorhandler(413)
    def request_entity_too_large(error):
        flash('File is too large. Maximum file size allowed is 50MB.', 'error')
        return redirect(request.referrer or url_for('book.add_book'))

    return app
