
from datetime import datetime, timezone

from app import db


class Incident(db.Model):
    __tablename__ = "incidents"

    id = db.Column(db.Integer, primary_key=True)

    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)

    category = db.Column(db.String(50), nullable=False)
    severity = db.Column(db.String(20), nullable=False)

    status = db.Column(
        db.String(30),
        nullable=False,
        default="Open"
    )

    reported_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    assigned_to_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    reporter = db.relationship(
        "User",
        foreign_keys=[reported_by_id],
        backref="reported_incidents"
    )

    assigned_analyst = db.relationship(
        "User",
        foreign_keys=[assigned_to_id],
        backref="assigned_incidents"
    )

    def __repr__(self):
        return f"<Incident {self.title}>"
