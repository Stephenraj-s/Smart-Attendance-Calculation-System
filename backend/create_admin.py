
from getpass import getpass

from backend.app.database.connection import SessionLocal
from backend.app.models.employee import Employee
from backend.app.models.user import User
from backend.app.core.security import hash_password


def create_admin():

    db = SessionLocal()

    try:
        print("=== ADMIN ACCOUNT SETUP ===")

        employee_id = int(input("Enter Admin Employee ID: "))

        employee = db.query(Employee).filter(
            Employee.id == employee_id
        ).first()

        if not employee:
            print("Employee not found.")
            return

        if not employee.is_active:
            print("Employee account is inactive.")
            return

        existing_admin = db.query(User).filter(
            User.role == "Admin"
        ).first()

        if existing_admin:
            print("An Admin account already exists.")
            return

        existing_user = db.query(User).filter(
            User.employee_id == employee_id
        ).first()

        if existing_user:
            print("This employee already has a login account.")
            return

        username = input("Enter Admin username: ").strip()
        email = input("Enter Admin email: ").strip()

        password = getpass("Enter Admin password: ")
        confirm_password = getpass("Confirm Admin password: ")

        if not username or not email:
            print("Username and email are required.")
            return

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        existing_details = db.query(User).filter(
            (User.username == username) |
            (User.email == email)
        ).first()

        if existing_details:
            print("Username or email already exists.")
            return

        admin = User(
            employee_id=employee_id,
            username=username,
            email=email,
            hashed_password=hash_password(password),
            role="Admin",
            is_active=True
        )

        db.add(admin)
        db.commit()

        print("Admin account created successfully!")

    except ValueError:
        print("Employee ID must be a number.")

    except Exception as error:
        db.rollback()
        print("Admin setup failed:", error)

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
