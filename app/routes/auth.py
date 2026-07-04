from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User
from app import db
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
import os

auth = Blueprint('auth', __name__)


def get_serializer():
    # Builds a signer used to create/verify password-reset tokens (see
    # forgot_password / reset_password below). Signed with SECRET_KEY so a
    # token can't be forged or edited without invalidating its signature.
    secret = current_app.config.get('SECRET_KEY', 'dev-secret-key')
    return URLSafeTimedSerializer(secret)


# ─── Login ────────────────────────────────────────────────────────────────────

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            if user.is_blocked:
                flash('Your account has been blocked. Please contact the administrator.', 'error')
                return render_template('auth/login.html')
            login_user(user)  # creates the session cookie Flask-Login checks on later requests
            flash('Welcome back, {}! 👋'.format(user.username), 'success')
            next_page = request.form.get('next') or request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('main.dashboard'))
        else:
            # Same generic message whether the email doesn't exist or the
            # password is wrong — avoids confirming which emails are registered.
            flash('Invalid email or password. Please try again.', 'error')

    return render_template('auth/login.html')


# ─── Register ─────────────────────────────────────────────────────────────────

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        # Validation — pass form_data back so fields stay filled
        if password != confirm:
            flash('Passwords do not match.', 'error')
            return render_template('auth/register.html', form_data=request.form)

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return render_template('auth/register.html', form_data=request.form)

        if User.query.filter_by(email=email).first():
            flash('Email address already registered.', 'error')
            return render_template('auth/register.html', form_data=request.form)

        if User.query.filter_by(username=username).first():
            flash('Username already taken. Please choose another.', 'error')
            return render_template('auth/register.html', form_data=request.form)

        new_user = User(username=username, email=email)
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', form_data=None)




# ─── Logout ───────────────────────────────────────────────────────────────────

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out. See you soon! 👋', 'info')
    return redirect(url_for('main.index'))


# ─── Forgot Password ──────────────────────────────────────────────────────────

@auth.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        user = User.query.filter_by(email=email).first()

        if user:
            s = get_serializer()
            # Token = the user's email, signed + salted, no reset-code stored
            # in the DB at all. reset_password() below re-verifies it.
            token = s.dumps(email, salt='password-reset-salt')
            reset_url = url_for('auth.reset_password', token=token, _external=True)
            # In production: send via email (Flask-Mail)
            # For development: flash the link
            flash(
                'Password reset link generated! '
                'In production this would be emailed. '
                'For now, use this link: <a href="{0}" style="word-break:break-all">{0}</a>'.format(reset_url),
                'dev_link'
            )
        else:
            # Security: don't reveal if email exists
            flash('If that email is registered, a reset link has been sent.', 'info')

        return redirect(url_for('auth.forgot_password'))

    return render_template('auth/forgot_password.html')


# ─── Reset Password ───────────────────────────────────────────────────────────

@auth.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))

    s = get_serializer()
    try:
        # Decodes the token back to an email ONLY if the signature is valid
        # and it's within max_age seconds of being issued (1 hour here).
        email = s.loads(token, salt='password-reset-salt', max_age=3600)  # 1 hour
    except SignatureExpired:
        flash('The reset link has expired. Please request a new one.', 'error')
        return redirect(url_for('auth.forgot_password'))
    except BadSignature:
        # Token was edited/corrupted, or wasn't issued by this app at all.
        flash('Invalid or tampered reset link.', 'error')
        return redirect(url_for('auth.forgot_password'))

    user = User.query.filter_by(email=email).first()
    if not user:
        flash('User not found.', 'error')
        return redirect(url_for('auth.forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if password != confirm:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('auth.reset_password', token=token))

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'error')
            return redirect(url_for('auth.reset_password', token=token))

        user.set_password(password)
        db.session.commit()
        flash('Password reset successfully! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', token=token)
