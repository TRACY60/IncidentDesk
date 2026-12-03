
import os
import uuid

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    current_app,
    send_file
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app import db
from app.models import (
    Incident,
    InvestigationNote,
    AuditLog,
    Evidence
)

incidents = Blueprint("incidents", __name__, url_prefix="/incidents")


ALLOWED_CATEGORIES = [
    "Phishing",
    "Malware",
    "Suspicious Login",
    "Unauthorised Access",
    "Data Loss",
    "Other"
]

ALLOWED_SEVERITIES = [
    "Low",
    "Medium",
    "High",
    "Critical"
]

ALLOWED_STATUSES = [
    "Open",
    "Under Investigation",
    "Resolved",
    "Closed"
]

ALLOWED_EVIDENCE_EXTENSIONS = {
    "pdf",
    "png",
    "jpg",
    "jpeg",
    "txt",
    "csv",
    "docx"
}

MAX_EVIDENCE_SIZE = 10 * 1024 * 1024


def can_access_incident(incident, user):
    role = user.role.lower()

    if role == "admin":
        return True

    if role == "analyst":
        return incident.assigned_to_id == user.id

    if role == "employee":
        return incident.reported_by_id == user.id

    return False


@incidents.route("/report", methods=["GET", "POST"])
@login_required
def report():

    if current_user.role.lower() != "employee":
        flash("Only employees can submit incident reports.", "danger")
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        severity = request.form.get("severity", "").strip()

        if not title or not description:
            flash("Please complete all required fields.", "danger")

        elif category not in ALLOWED_CATEGORIES:
            flash("Please select a valid incident category.", "danger")

        elif severity not in ALLOWED_SEVERITIES:
            flash("Please select a valid severity level.", "danger")

        else:
            incident = Incident(
                title=title,
                description=description,
                category=category,
                severity=severity,
                reported_by_id=current_user.id
            )

            db.session.add(incident)
            db.session.flush()

            audit = AuditLog(
                incident_id=incident.id,
                user_id=current_user.id,
                action="Incident Reported",
                details=(
                    f"Incident '{incident.title}' was reported. "
                    f"Category: {incident.category}. "
                    f"Severity: {incident.severity}."
                )
            )

            db.session.add(audit)
            db.session.commit()

            flash("Your incident has been reported successfully.", "success")

            return redirect(url_for("incidents.list_incidents"))

    return render_template("report_incident.html")


@incidents.route("/")
@login_required
def list_incidents():

    role = current_user.role.lower()

    if role == "employee":
        all_incidents = Incident.query.filter_by(
            reported_by_id=current_user.id
        ).order_by(Incident.created_at.desc()).all()

    elif role in ["analyst", "admin"]:
        all_incidents = Incident.query.order_by(
            Incident.created_at.desc()
        ).all()

    else:
        flash("You do not have permission to view incidents.", "danger")
        return redirect(url_for("auth.login"))

    return render_template(
        "incidents.html",
        incidents=all_incidents
    )


@incidents.route("/assigned")
@login_required
def assigned_incidents():

    if current_user.role.lower() != "analyst":
        flash("Only security analysts can view assigned incidents.", "danger")
        return redirect(url_for("main.dashboard"))

    assigned = Incident.query.filter_by(
        assigned_to_id=current_user.id
    ).order_by(Incident.created_at.desc()).all()

    return render_template(
        "assigned_incidents.html",
        incidents=assigned
    )


@incidents.route("/<int:incident_id>", methods=["GET", "POST"])
@login_required
def incident_details(incident_id):

    incident = db.session.get(Incident, incident_id)

    if not incident:
        flash("Incident not found.", "danger")
        return redirect(url_for("incidents.list_incidents"))

    role = current_user.role.lower()

    if not can_access_incident(incident, current_user):
        flash("You do not have permission to access this incident.", "danger")

        if role == "analyst":
            return redirect(url_for("incidents.assigned_incidents"))

        return redirect(url_for("incidents.list_incidents"))

    can_investigate = role in ["analyst", "admin"]

    if request.method == "POST":

        if not can_investigate:
            flash("You are not authorised to add investigation notes.", "danger")
            return redirect(
                url_for("incidents.incident_details", incident_id=incident.id)
            )

        note_text = request.form.get("note", "").strip()

        if not note_text:
            flash("Investigation note cannot be empty.", "danger")

        else:
            note = InvestigationNote(
                incident_id=incident.id,
                user_id=current_user.id,
                note=note_text
            )

            audit = AuditLog(
                incident_id=incident.id,
                user_id=current_user.id,
                action="Investigation Note Added",
                details="An investigation note was added to this incident."
            )

            db.session.add(note)
            db.session.add(audit)
            db.session.commit()

            flash("Investigation note added successfully.", "success")

            return redirect(
                url_for("incidents.incident_details", incident_id=incident.id)
            )

    investigation_notes = []

    if can_investigate:
        investigation_notes = InvestigationNote.query.filter_by(
            incident_id=incident.id
        ).order_by(InvestigationNote.created_at.desc()).all()

    return render_template(
        "incident_details.html",
        incident=incident,
        investigation_notes=investigation_notes,
        can_investigate=can_investigate,
        allowed_statuses=ALLOWED_STATUSES
    )


@incidents.route("/<int:incident_id>/evidence", methods=["POST"])
@login_required
def upload_evidence(incident_id):

    role = current_user.role.lower()

    if role not in ["analyst", "admin"]:
        flash("You are not authorised to upload investigation evidence.", "danger")
        return redirect(url_for("incidents.list_incidents"))

    incident = db.session.get(Incident, incident_id)

    if not incident:
        flash("Incident not found.", "danger")
        return redirect(url_for("incidents.list_incidents"))

    if not can_access_incident(incident, current_user):
        flash("You can only upload evidence to incidents you can access.", "danger")

        if role == "analyst":
            return redirect(url_for("incidents.assigned_incidents"))

        return redirect(url_for("incidents.list_incidents"))

    uploaded_file = request.files.get("evidence_file")

    if not uploaded_file or not uploaded_file.filename:
        flash("Please select a file to upload.", "danger")

        return redirect(
            url_for("incidents.incident_details", incident_id=incident.id)
        )

    original_filename = secure_filename(uploaded_file.filename)

    if not original_filename:
        flash("The selected filename is invalid.", "danger")

        return redirect(
            url_for("incidents.incident_details", incident_id=incident.id)
        )

    if "." not in original_filename:
        flash("This file type is not allowed.", "danger")

        return redirect(
            url_for("incidents.incident_details", incident_id=incident.id)
        )

    extension = original_filename.rsplit(".", 1)[1].lower()

    if extension not in ALLOWED_EVIDENCE_EXTENSIONS:
        flash(
            "File type not allowed. Upload PDF, PNG, JPG, JPEG, TXT, CSV or DOCX files.",
            "danger"
        )

        return redirect(
            url_for("incidents.incident_details", incident_id=incident.id)
        )

    upload_folder = current_app.config["PRIVATE_UPLOAD_FOLDER"]
    os.makedirs(upload_folder, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}.{extension}"
    file_path = os.path.join(upload_folder, stored_filename)

    try:
        uploaded_file.save(file_path)

        file_size = os.path.getsize(file_path)

        if file_size == 0:
            os.remove(file_path)

            flash("The selected file is empty.", "danger")

            return redirect(
                url_for("incidents.incident_details", incident_id=incident.id)
            )

        if file_size > MAX_EVIDENCE_SIZE:
            os.remove(file_path)

            flash("The maximum evidence file size is 10 MB.", "danger")

            return redirect(
                url_for("incidents.incident_details", incident_id=incident.id)
            )

        evidence = Evidence(
            incident_id=incident.id,
            uploaded_by_id=current_user.id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_size=file_size,
            content_type=uploaded_file.mimetype or "application/octet-stream"
        )

        audit = AuditLog(
            incident_id=incident.id,
            user_id=current_user.id,
            action="Evidence Uploaded",
            details=(
                f"Evidence file '{original_filename}' "
                f"was uploaded to this incident."
            )
        )

        db.session.add(evidence)
        db.session.add(audit)
        db.session.commit()

        flash("Evidence uploaded successfully.", "success")

    except Exception:
        db.session.rollback()

        if os.path.exists(file_path):
            os.remove(file_path)

        current_app.logger.exception("Evidence upload failed.")

        flash("The evidence upload could not be completed.", "danger")

    return redirect(
        url_for("incidents.incident_details", incident_id=incident.id)
    )


@incidents.route("/evidence/<int:evidence_id>/download")
@login_required
def download_evidence(evidence_id):

    evidence = db.session.get(Evidence, evidence_id)

    if not evidence:
        flash("Evidence file not found.", "danger")
        return redirect(url_for("incidents.list_incidents"))

    incident = evidence.incident

    if not can_access_incident(incident, current_user):
        flash("You are not authorised to download this evidence.", "danger")
        return redirect(url_for("incidents.list_incidents"))

    upload_folder = current_app.config["PRIVATE_UPLOAD_FOLDER"]
    file_path = os.path.join(upload_folder, evidence.stored_filename)

    if not os.path.isfile(file_path):
        flash("The evidence file could not be found on the server.", "danger")

        return redirect(
            url_for("incidents.incident_details", incident_id=incident.id)
        )

    return send_file(
        file_path,
        as_attachment=True,
        download_name=evidence.original_filename
    )


@incidents.route("/<int:incident_id>/status", methods=["POST"])
@login_required
def update_status(incident_id):

    role = current_user.role.lower()

    if role not in ["analyst", "admin"]:
        flash("You are not authorised to change incident statuses.", "danger")
        return redirect(url_for("incidents.list_incidents"))

    incident = db.session.get(Incident, incident_id)

    if not incident:
        flash("Incident not found.", "danger")
        return redirect(url_for("incidents.list_incidents"))

    if role == "analyst" and incident.assigned_to_id != current_user.id:
        flash("You can only update incidents assigned to you.", "danger")
        return redirect(url_for("incidents.assigned_incidents"))

    new_status = request.form.get("status", "").strip()

    if new_status not in ALLOWED_STATUSES:
        flash("Please select a valid incident status.", "danger")

    elif new_status == incident.status:
        flash("The incident already has that status.", "info")

    else:
        old_status = incident.status

        incident.status = new_status

        audit = AuditLog(
            incident_id=incident.id,
            user_id=current_user.id,
            action="Status Changed",
            details=f"Status changed from '{old_status}' to '{new_status}'."
        )

        db.session.add(audit)
        db.session.commit()

        flash("Incident status updated successfully.", "success")

    return redirect(
        url_for("incidents.incident_details", incident_id=incident.id)
    )
