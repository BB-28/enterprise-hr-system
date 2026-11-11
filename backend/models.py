from datetime import datetime

from sqlalchemy import (
    CheckConstraint, DateTime, ForeignKey, Index, String, Integer, Text, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

class DepartmentType(Base):
    __tablename__ = "department_type"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    departments: Mapped[list["Department"]] = relationship("Department", back_populates="department_type")

class EmployeeType(Base):
    __tablename__ = "employee_type"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    employees: Mapped[list["Employee"]] = relationship("Employee", back_populates="employee_type")

class Room(Base):
    __tablename__ = "room"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    floor: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(Text)
    employees: Mapped[list["Employee"]] = relationship("Employee", back_populates="work_room", foreign_keys="Employee.work_room_id")
    authorized_employees: Mapped[list["Employee"]] = relationship("Employee", secondary="employee_room", back_populates="authorized_rooms")

class Employee(Base):
    __tablename__ = "employee"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_type_id: Mapped[int | None] = mapped_column(ForeignKey("employee_type.id"))
    department_id: Mapped[int | None] = mapped_column(ForeignKey("department.id"))
    work_room_id: Mapped[int | None] = mapped_column(ForeignKey("room.id"))
    manager_id: Mapped[int | None] = mapped_column(ForeignKey("employee.id"))
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    middle_name: Mapped[str | None] = mapped_column(String(100))
    position: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(200))
    phone: Mapped[str | None] = mapped_column(String(50))
    employee_type: Mapped["EmployeeType | None"] = relationship("EmployeeType", back_populates="employees")
    department: Mapped["Department | None"] = relationship("Department", back_populates="employees", foreign_keys=[department_id])
    work_room: Mapped["Room | None"] = relationship("Room", back_populates="employees", foreign_keys=[work_room_id])
    manager: Mapped["Employee | None"] = relationship("Employee", remote_side=[id], back_populates="subordinates", foreign_keys=[manager_id])
    subordinates: Mapped[list["Employee"]] = relationship("Employee", back_populates="manager", foreign_keys=[manager_id])
    authorized_rooms: Mapped[list["Room"]] = relationship("Room", secondary="employee_room", back_populates="authorized_employees")
    headed_departments: Mapped[list["Department"]] = relationship("Department", back_populates="head", foreign_keys="Department.head_id")
    attendance_records: Mapped[list["AttendanceRecord"]] = relationship(
        "AttendanceRecord", back_populates="employee", cascade="all, delete-orphan"
    )

class Department(Base):
    __tablename__ = "department"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    department_type_id: Mapped[int | None] = mapped_column(ForeignKey("department_type.id"))
    head_id: Mapped[int | None] = mapped_column(ForeignKey("employee.id"))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("department.id"))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    department_type: Mapped["DepartmentType | None"] = relationship("DepartmentType", back_populates="departments")
    employees: Mapped[list["Employee"]] = relationship("Employee", back_populates="department", foreign_keys="Employee.department_id")
    head: Mapped["Employee | None"] = relationship("Employee", back_populates="headed_departments", foreign_keys=[head_id], post_update=True)
    parent: Mapped["Department | None"] = relationship("Department", remote_side=[id], back_populates="children", foreign_keys=[parent_id])
    children: Mapped[list["Department"]] = relationship("Department", back_populates="parent", foreign_keys=[parent_id])

class EmployeeRoom(Base):
    __tablename__ = "employee_room"
    employee_id: Mapped[int] = mapped_column(ForeignKey("employee.id"), primary_key=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("room.id"), primary_key=True)


class AttendanceRecord(Base):
    """Интервал присутствия сотрудника на рабочем месте."""

    __tablename__ = "attendance_record"
    __table_args__ = (
        CheckConstraint(
            "ended_at IS NULL OR ended_at >= started_at",
            name="ck_attendance_valid_interval",
        ),
        Index("idx_attendance_employee_started", "employee_id", "started_at"),
        Index(
            "uq_attendance_one_open_per_employee",
            "employee_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employee.id", ondelete="CASCADE"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    employee: Mapped["Employee"] = relationship(
        "Employee", back_populates="attendance_records"
    )
