
from datetime import datetime, timezone

from app import db


class Evidence(db.Model):
    __tablename__ = "evidence"

    id = db.Column(db.Integer, primary_key=True)

    incident_id = db.Column(
        db.Integer,
        db.ForeignKey("incidents.id"),
        nullable=False
    )

    uploaded_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    original_filename = db.Column(
        db.String(255),
        nullable=False
    )

    stored_filename = db.Column(
        db.String(255),
        nullable=False,
        unique=True
    )

    file_size = db.Column(
        db.Integer,
        nullable=False
    )

    content_type = db.Column(
        db.String(100),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    incident = db.relationship(
        "Incident",
        backref=db.backref(
            "evidence_files",
            lazy=True,
            cascade="all, delete-orphan"
        )
    )

    uploader = db.relationship(
        "User",
        backref="uploaded_evidence"
    )

    def __repr__(self):
        return f"<Evidence {self.id}: {self.original_filename}>"
