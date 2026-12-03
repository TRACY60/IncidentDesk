
from datetime import datetime, timezone

from app import db


class InvestigationNote(db.Model):
    __tablename__ = "investigation_notes"

    id = db.Column(db.Integer, primary_key=True)

    incident_id = db.Column(
        db.Integer,
        db.ForeignKey("incidents.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    note = db.Column(db.Text, nullable=False)

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    incident = db.relationship(
        "Incident",
        backref=db.backref(
            "investigation_notes",
            lazy=True,
            cascade="all, delete-orphan"
        )
    )

    author = db.relationship(
        "User",
        backref="investigation_notes"
    )

    def __repr__(self):
        return f"<InvestigationNote {self.id}>"
