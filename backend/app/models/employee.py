
from sqlalchemy import Column, Integer, String, Boolean, Date, ForeignKey
from backend.app.database.connection import Base
class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)

    employee_code = Column(String(20), unique=True, nullable=False)

    full_name = Column(String(100), nullable=False)

    email = Column(String(150), unique=True, nullable=False)

    department = Column(String(100), nullable=False)

    designation = Column(String(100), nullable=False)

    is_active = Column(Boolean, default=True)

    joining_date = Column(Date, nullable=False)

    shift_id = Column(
        Integer,
        ForeignKey("shifts.id"),
        nullable=True
    )
