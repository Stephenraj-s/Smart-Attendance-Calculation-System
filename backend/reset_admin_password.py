
from getpass import getpass

from backend.app.database.connection import SessionLocal
from backend.app.models.employee import Employee
from backend.app.models.user import User
from backend.app.models.shift import Shift
from backend.app.models.attendance import Attendance
from backend.app.models.attendance_break import AttendanceBreak
from backend.app.models.leave import Leave
from backend.app.core.security import hash_password

from backend.app.database.connection import SessionLocal
from backend.app.models.employee import Employee
from backend.app.models.user import User
from backend.app.models.shift import Shift
from backend.app.models.attendance import Attendance
from backend.app.models.attendance_break import AttendanceBreak
from backend.app.models.leave import Leave
from backend.app.core.security import hash_password


def reset_admin_password():
    db = SessionLocal()

    try:
        admin = db.query(User).filter(
            User.username == "admin",
            User.role == "Admin"
        ).first()

        if not admin:
            print("Admin account not found!")
            return

        print("\n=== ADMIN PASSWORD RESET ===")

        password = getpass("Enter new password: ")
        confirm_password = getpass("Confirm new password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirm_password:
            print("Passwords do not match.")
            return

        admin.hashed_password = hash_password(password)
        db.commit()

        print("\nAdmin password updated successfully!")

    except Exception as error:
        db.rollback()
        print("Password reset failed:", error)

    finally:
        db.close()


if __name__ == "__main__":
    reset_admin_password()
