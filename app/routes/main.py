
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user

main = Blueprint("main", __name__)


@main.route("/")
def home():
    if current_user.is_authenticated:
        if current_user.role.lower() == "admin":
            return redirect(url_for("admin.dashboard"))

        return redirect(url_for("main.dashboard"))

    return render_template("home.html")


@main.route("/dashboard")
@login_required
def dashboard():

    role = current_user.role.lower()

    if role == "admin":
        return redirect(url_for("admin.dashboard"))

    if role not in ["employee", "analyst"]:
        return redirect(url_for("auth.login"))

    return render_template("dashboard.html")
