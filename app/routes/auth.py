
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    get_flashed_messages
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from app import db
from app.models import User

auth = Blueprint("auth", __name__)


@auth.before_app_request
def enforce_password_change():

    if current_user.is_authenticated and current_user.must_change_password:

        allowed_endpoints = [
            "auth.change_password",
            "auth.logout",
            "static"
        ]

        if request.endpoint not in allowed_endpoints:
            return redirect(url_for("auth.change_password"))


@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:

        if current_user.must_change_password:
            return redirect(url_for("auth.change_password"))

        if current_user.role == "admin":
            return redirect(url_for("admin.dashboard"))

        return redirect(url_for("main.dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and user.is_active and user.check_password(password):

            # Clear old notifications from previous requests.
            get_flashed_messages()

            login_user(user)

            if user.must_change_password:
                return redirect(url_for("auth.change_password"))

            flash("Welcome back!", "success")

            if user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            return redirect(url_for("main.dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@auth.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():

    if not current_user.must_change_password:

        if current_user.role == "admin":
            return redirect(url_for("admin.dashboard"))

        return redirect(url_for("main.dashboard"))

    # Clear old notifications when first opening this page.
    if request.method == "GET":
        get_flashed_messages()

    if request.method == "POST":

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not current_user.check_password(current_password):

            flash("Your current password is incorrect.", "danger")

        elif len(new_password) < 12:

            flash(
                "Your new password must contain at least 12 characters.",
                "danger"
            )

        elif new_password != confirm_password:

            flash("The new passwords do not match.", "danger")

        elif current_user.check_password(new_password):

            flash(
                "Your new password must be different from your current password.",
                "danger"
            )

        else:

            current_user.set_password(new_password)
            current_user.must_change_password = False

            db.session.commit()

            flash("Your password has been changed successfully.", "success")

            if current_user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            return redirect(url_for("main.dashboard"))

    return render_template("change_password.html")


@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
