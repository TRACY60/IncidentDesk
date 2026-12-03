
from datetime import datetime, timezone

from app import db


class UserAuditLog(db.Model):
    __tablename__ = "user_audit_logs"

    id = db.Column(db.Integer, primary_key=True)

    admin_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    target_user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    action = db.Column(
        db.String(100),
        nullable=False
    )

    details = db.Column(
        db.Text,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    administrator = db.relationship(
        "User",
        foreign_keys=[admin_id],
        backref="user_management_actions"
    )

    target_user = db.relationship(
        "User",
        foreign_keys=[target_user_id],
        backref="account_audit_history"
    )

    def __repr__(self):
        return f"<UserAuditLog {self.id}: {self.action}>"
