
from sqlalchemy import inspect, text

from app import create_app, db

app = create_app()

with app.app_context():

    inspector = inspect(db.engine)

    columns = [
        column["name"]
        for column in inspector.get_columns("users")
    ]

    if "must_change_password" not in columns:

        db.session.execute(
            text(
                "ALTER TABLE users "
                "ADD COLUMN must_change_password "
                "BOOLEAN NOT NULL DEFAULT 0"
            )
        )

        db.session.commit()

        print("Password management database update successful.")

    else:
        print("Password management column already exists.")
