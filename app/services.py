from sqlalchemy import func, select
from sqlalchemy.orm import Session
from calendar import monthrange
from datetime import date, datetime, time
from sqlalchemy import extract
from .models import WorkTime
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

def get_monthly_work_report(db: Session, year: int, month: int):
    start_date = date(year, month, 1)
    end_date = date(year, month, monthrange(year, month)[1])

    records = db.execute(
        select(WorkTime, Employee)
        .join(Employee, WorkTime.employee_id == Employee.id)
        .where(
            WorkTime.work_date >= start_date,
            WorkTime.work_date <= end_date,
        )
        .order_by(Employee.last_name, Employee.first_name, WorkTime.work_date)
    ).all()

    totals = {}
    for entry, employee in records:
        start = datetime.combine(entry.work_date, entry.started_at)
        end = datetime.combine(entry.work_date, entry.ended_at)
        hours = (end - start).total_seconds() / 3600
        hours -= entry.break_minutes / 60

        name = f"{employee.last_name} {employee.first_name} {employee.middle_name}"
        row = totals.setdefault(name, {"hours": 0, "days": 0})
        row["hours"] += max(hours, 0)
        row["days"] += 1

    return totals