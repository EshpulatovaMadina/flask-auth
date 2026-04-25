from urllib.parse import urlparse
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Message

from app import db, mail, limiter
from app.forms import RegisterForm, LoginForm, RequestResetForm, ResetPasswordForm
from app.models import User

auth_bp = Blueprint("auth", __name__)


def _is_safe_url(target):
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == ""


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        user = User(email=form.email.data.lower(), username=form.username.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Account created. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("20 per hour")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            next_url = request.args.get("next")
            if not _is_safe_url(next_url):
                next_url = url_for("main.index")
            return redirect(next_url)
        flash("Invalid email or password.", "error")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))


def _send_reset_email(user):
    token = user.get_reset_token()
    reset_url = url_for("auth.reset_password", token=token, _external=True)
    msg = Message(
        subject="Password reset request",
        recipients=[user.email],
        body=(
            f"Hello {user.username},\n\n"
            f"To reset your password, click the link below "
            f"(valid for {current_app.config['RESET_TOKEN_MAX_AGE'] // 60} minutes):\n\n"
            f"{reset_url}\n\n"
            f"If you did not request this, you can safely ignore this email."
        ),
    )
    if current_app.config.get("MAIL_SUPPRESS_SEND"):
        current_app.logger.info("Password reset link (dev mode): %s", reset_url)
    else:
        mail.send(msg)


@auth_bp.route("/reset", methods=["GET", "POST"])
@limiter.limit("5 per hour")
def request_reset():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user:
            _send_reset_email(user)
        flash(
            "If that email is registered, a reset link has been sent.",
            "info",
        )
        return redirect(url_for("auth.login"))

    return render_template("auth/request_reset.html", form=form)


@auth_bp.route("/reset/<token>", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    user = User.verify_reset_token(token)
    if not user:
        flash("That reset link is invalid or has expired.", "error")
        return redirect(url_for("auth.request_reset"))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash("Your password has been updated. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", form=form)
