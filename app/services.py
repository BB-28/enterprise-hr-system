from sqlalchemy import func, select
from sqlalchemy.orm import Session
from .models import Department, Employee, Room

def report_counts(db: Session) -> dict[str, int]:
    return {
        "employees": db.scalar(select(func.count(Employee.id))) or 0,
        "departments": db.scalar(select(func.count(Department.id))) or 0,
        "rooms": db.scalar(select(func.count(Room.id))) or 0,
    }

def get_employees(db: Session):
    return db.scalars(select(Employee).order_by(Employee.last_name, Employee.first_name)).all()

def get_departments(db: Session):
    return db.scalars(select(Department).order_by(Department.name)).all()

def get_rooms(db: Session):
    return db.scalars(select(Room).order_by(Room.number)).all()
