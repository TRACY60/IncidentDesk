
import csv
import io
from functools import wraps

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    Response
)
from flask_login import login_required, current_user
from sqlalchemy import func

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

from app import db
from app.models import User, Incident, AuditLog, UserAuditLog

admin = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view_function):
    @wraps(view_function)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != "admin":
            flash("You do not have permission to access that page.", "danger")
            return redirect(url_for("main.dashboard"))

        return view_function(*args, **kwargs)

    return decorated_function


@admin.route("/dashboard")
@admin_required
def dashboard():

    total_users = User.query.count()
    total_employees = User.query.filter_by(role="employee").count()
    total_analysts = User.query.filter_by(role="analyst").count()

    total_incidents = Incident.query.count()

    open_incidents = Incident.query.filter_by(status="Open").count()

    investigating_incidents = Incident.query.filter_by(
        status="Under Investigation"
    ).count()

    resolved_incidents = Incident.query.filter_by(
        status="Resolved"
    ).count()

    closed_incidents = Incident.query.filter_by(
        status="Closed"
    ).count()

    category_results = db.session.query(
        Incident.category,
        func.count(Incident.id)
    ).group_by(Incident.category).all()

    severity_results = db.session.query(
        Incident.severity,
        func.count(Incident.id)
    ).group_by(Incident.severity).all()

    status_results = db.session.query(
        Incident.status,
        func.count(Incident.id)
    ).group_by(Incident.status).all()

    category_labels = [item[0] for item in category_results]
    category_values = [item[1] for item in category_results]

    severity_labels = [item[0] for item in severity_results]
    severity_values = [item[1] for item in severity_results]

    status_labels = [item[0] for item in status_results]
    status_values = [item[1] for item in status_results]

    recent_incidents = Incident.query.order_by(
        Incident.created_at.desc()
    ).limit(5).all()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_employees=total_employees,
        total_analysts=total_analysts,
        total_incidents=total_incidents,
        open_incidents=open_incidents,
        investigating_incidents=investigating_incidents,
        resolved_incidents=resolved_incidents,
        closed_incidents=closed_incidents,
        category_labels=category_labels,
        category_values=category_values,
        severity_labels=severity_labels,
        severity_values=severity_values,
        status_labels=status_labels,
        status_values=status_values,
        recent_incidents=recent_incidents
    )


@admin.route("/reports/incidents/csv")
@admin_required
def download_incident_csv():

    incidents = Incident.query.order_by(
        Incident.created_at.desc()
    ).all()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Incident ID",
        "Title",
        "Description",
        "Category",
        "Severity",
        "Status",
        "Reported By",
        "Assigned Analyst",
        "Date Reported",
        "Last Updated"
    ])

    for incident in incidents:

        reporter_name = (
            incident.reporter.full_name
            if incident.reporter else "Unknown"
        )

        analyst_name = (
            incident.assigned_analyst.full_name
            if incident.assigned_analyst else "Not Assigned"
        )

        writer.writerow([
            incident.id,
            incident.title,
            incident.description,
            incident.category,
            incident.severity,
            incident.status,
            reporter_name,
            analyst_name,
            incident.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            incident.updated_at.strftime("%Y-%m-%d %H:%M:%S")
        ])

    response = Response(
        output.getvalue(),
        mimetype="text/csv"
    )

    response.headers["Content-Disposition"] = (
        "attachment; filename=incidentdesk_incident_report.csv"
    )

    return response


@admin.route("/reports/incidents/pdf")
@admin_required
def download_incident_pdf():

    incidents = Incident.query.order_by(
        Incident.created_at.desc()
    ).all()

    output = io.BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=25,
        leftMargin=25,
        topMargin=30,
        bottomMargin=30
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("IncidentDesk - Incident Report", styles["Title"])
    )

    elements.append(Spacer(1, 12))

    elements.append(
        Paragraph(
            f"Total incidents recorded: {len(incidents)}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 18))

    table_data = [[
        "ID",
        "Title",
        "Category",
        "Severity",
        "Status",
        "Reported By",
        "Assigned Analyst",
        "Date Reported"
    ]]

    for incident in incidents:

        reporter_name = (
            incident.reporter.full_name
            if incident.reporter else "Unknown"
        )

        analyst_name = (
            incident.assigned_analyst.full_name
            if incident.assigned_analyst else "Not Assigned"
        )

        table_data.append([
            str(incident.id),
            Paragraph(str(incident.title), styles["BodyText"]),
            str(incident.category),
            str(incident.severity),
            str(incident.status),
            Paragraph(str(reporter_name), styles["BodyText"]),
            Paragraph(str(analyst_name), styles["BodyText"]),
            incident.created_at.strftime("%Y-%m-%d")
        ])

    report_table = Table(
        table_data,
        repeatRows=1,
        colWidths=[30, 125, 85, 65, 90, 100, 105, 80]
    )

    report_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#EAF0F6")
        ]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
    ]))

    elements.append(report_table)

    document.build(elements)

    pdf_data = output.getvalue()
    output.close()

    response = Response(
        pdf_data,
        mimetype="application/pdf"
    )

    response.headers["Content-Disposition"] = (
        "attachment; filename=incidentdesk_incident_report.pdf"
    )

    return response


@admin.route("/users")
@admin_required
def users():

    search = request.args.get("search", "").strip()

    query = User.query

    if search:
        query = query.filter(
            db.or_(
                User.full_name.ilike(f"%{search}%"),
                User.email.ilike(f"%{search}%")
            )
        )

    all_users = query.order_by(User.full_name).all()

    return render_template(
        "admin_users.html",
        users=all_users,
        search=search
    )


@admin.route("/users/create", methods=["GET", "POST"])
@admin_required
def create_user():

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "")

        if not full_name or not email or not password:
            flash("All fields are required.", "danger")

        elif role not in ["employee", "analyst", "admin"]:
            flash("Invalid user role.", "danger")

        elif len(password) < 12:
            flash("Password must contain at least 12 characters.", "danger")

        elif User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "danger")

        else:
            user = User(
                full_name=full_name,
                email=email,
                role=role,
                is_active=True
            )

            user.set_password(password)

            db.session.add(user)
            db.session.flush()

            user_audit = UserAuditLog(
                admin_id=current_user.id,
                target_user_id=user.id,
                action="Account Created",
                details=(
                    f"Administrator created an account for "
                    f"{user.full_name} ({user.email}) "
                    f"with the role '{user.role}'."
                )
            )

            db.session.add(user_audit)
            db.session.commit()

            flash("User account created successfully.", "success")
            return redirect(url_for("admin.users"))

    return render_template("admin_create_user.html")


@admin.route("/users/<int:user_id>/toggle-status", methods=["POST"])
@admin_required
def toggle_status(user_id):

    user = db.session.get(User, user_id)

    if not user:
        flash("User not found.", "danger")

    elif user.id == current_user.id:
        flash("You cannot deactivate your own account.", "danger")

    else:
        user.is_active = not user.is_active

        if user.is_active:
            action = "Account Activated"
            details = (
                f"Administrator activated the account belonging to "
                f"{user.full_name} ({user.email})."
            )
        else:
            action = "Account Deactivated"
            details = (
                f"Administrator deactivated the account belonging to "
                f"{user.full_name} ({user.email})."
            )

        user_audit = UserAuditLog(
            admin_id=current_user.id,
            target_user_id=user.id,
            action=action,
            details=details
        )

        db.session.add(user_audit)
        db.session.commit()

        flash("User status updated successfully.", "success")

    return redirect(url_for("admin.users"))


@admin.route("/incidents")
@admin_required
def manage_incidents():

    all_incidents = Incident.query.order_by(
        Incident.created_at.desc()
    ).all()

    analysts = User.query.filter_by(
        role="analyst",
        is_active=True
    ).order_by(User.full_name).all()

    return render_template(
        "admin_incidents.html",
        incidents=all_incidents,
        analysts=analysts
    )


@admin.route("/incidents/<int:incident_id>/assign", methods=["POST"])
@admin_required
def assign_incident(incident_id):

    incident = db.session.get(Incident, incident_id)

    if not incident:
        flash("Incident not found.", "danger")
        return redirect(url_for("admin.manage_incidents"))

    previous_analyst = incident.assigned_analyst
    previous_analyst_name = (
        previous_analyst.full_name if previous_analyst else None
    )

    analyst_id = request.form.get("analyst_id", "").strip()

    if not analyst_id:

        if incident.assigned_to_id is None:
            flash("This incident is not currently assigned.", "info")

        else:
            incident.assigned_to_id = None

            audit = AuditLog(
                incident_id=incident.id,
                user_id=current_user.id,
                action="Incident Assignment Removed",
                details=(
                    f"Administrator removed the assignment from "
                    f"{previous_analyst_name}."
                )
            )

            db.session.add(audit)
            db.session.commit()

            flash("Incident assignment removed.", "success")

        return redirect(url_for("admin.manage_incidents"))

    try:
        analyst_id = int(analyst_id)

    except ValueError:
        flash("Invalid analyst selection.", "danger")
        return redirect(url_for("admin.manage_incidents"))

    analyst = db.session.get(User, analyst_id)

    if not analyst or analyst.role != "analyst" or not analyst.is_active:
        flash("Please select an active security analyst.", "danger")

    elif incident.assigned_to_id == analyst.id:
        flash("This incident is already assigned to that analyst.", "info")

    else:
        incident.assigned_to_id = analyst.id

        if previous_analyst_name:
            action = "Incident Reassigned"
            details = (
                f"Incident reassigned from {previous_analyst_name} "
                f"to {analyst.full_name} by the administrator."
            )
        else:
            action = "Incident Assigned"
            details = (
                f"Incident assigned to {analyst.full_name} "
                f"by the administrator."
            )

        audit = AuditLog(
            incident_id=incident.id,
            user_id=current_user.id,
            action=action,
            details=details
        )

        db.session.add(audit)
        db.session.commit()

        flash(
            f"Incident assigned to {analyst.full_name} successfully.",
            "success"
        )

    return redirect(url_for("admin.manage_incidents"))


@admin.route("/audit-logs")
@admin_required
def audit_logs():

    activity_type = request.args.get("type", "all").strip().lower()
    search = request.args.get("search", "").strip()

    if activity_type not in ["all", "incidents", "users"]:
        activity_type = "all"

    logs = []

    if activity_type in ["all", "incidents"]:

        incident_logs = AuditLog.query.order_by(
            AuditLog.created_at.desc()
        ).all()

        for log in incident_logs:
            if search:
                searchable_text = " ".join([
                    log.action or "",
                    log.details or "",
                    log.user.full_name if log.user else "",
                    log.user.email if log.user else "",
                    str(log.incident_id)
                ]).lower()

                if search.lower() not in searchable_text:
                    continue

            logs.append({
                "type": "Incident",
                "action": log.action,
                "details": log.details,
                "performed_by": (
                    log.user.full_name if log.user else "Unknown"
                ),
                "target": f"Incident #{log.incident_id}",
                "created_at": log.created_at
            })

    if activity_type in ["all", "users"]:

        user_logs = UserAuditLog.query.order_by(
            UserAuditLog.created_at.desc()
        ).all()

        for log in user_logs:
            if search:
                searchable_text = " ".join([
                    log.action or "",
                    log.details or "",
                    log.administrator.full_name
                    if log.administrator else "",
                    log.administrator.email
                    if log.administrator else "",
                    log.target_user.full_name
                    if log.target_user else "",
                    log.target_user.email
                    if log.target_user else ""
                ]).lower()

                if search.lower() not in searchable_text:
                    continue

            logs.append({
                "type": "User Management",
                "action": log.action,
                "details": log.details,
                "performed_by": (
                    log.administrator.full_name
                    if log.administrator else "Unknown"
                ),
                "target": (
                    log.target_user.full_name
                    if log.target_user else "Unknown"
                ),
                "created_at": log.created_at
            })

    logs.sort(
        key=lambda item: item["created_at"],
        reverse=True
    )

    return render_template(
        "admin_audit_logs.html",
        logs=logs,
        activity_type=activity_type,
        search=search
    )
