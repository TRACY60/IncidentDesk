
from getpass import getpass

from app import create_app, db
from app.models import User

app = create_app()

with app.app_context():

    existing_admin = User.query.filter_by(role="admin").first()

    if existing_admin:
        print("An administrator account already exists.")
    else:
        print("\n=== IncidentDesk Administrator Setup ===\n")

        full_name = input("Enter administrator's full name: ").strip()
        email = input("Enter administrator's email: ").strip().lower()

        if not full_name or not email:
            print("Name and email cannot be empty.")
        elif User.query.filter_by(email=email).first():
            print("An account with this email already exists.")
        else:
            password = getpass("Create administrator password: ")
            confirm_password = getpass("Confirm administrator password: ")

            if len(password) < 8:
                print("Password must contain at least 8 characters.")
            elif password != confirm_password:
                print("Passwords do not match.")
            else:
                admin = User(
                    full_name=full_name,
                    email=email,
                    role="admin",
                    is_active=True
                )

                admin.set_password(password)

                db.session.add(admin)
                db.session.commit()

                print("\nAdministrator account created successfully!")
                print(f"Name: {admin.full_name}")
                print(f"Email: {admin.email}")
                print("Role: Administrator")
