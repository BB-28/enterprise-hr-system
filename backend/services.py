from __future__ import annotations

from calendar import monthrange
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from typing import Any, Iterable

from sqlalchemy import Integer, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from .models import (
    AttendanceRecord,
    Department,
    DepartmentType,
    Employee,
    EmployeeRoom,
    EmployeeType,
    Room,
)

APP_TIMEZONE = ZoneInfo("Europe/Moscow")


def _month_bounds_utc(reference_date: date) -> tuple[datetime, datetime]:
    first_this_month = reference_date.replace(day=1)
    last_previous_month = first_this_month - timedelta(days=1)
    first_previous_month = last_previous_month.replace(day=1)
    start_local = datetime.combine(first_previous_month, time.min, APP_TIMEZONE)
    end_local = datetime.combine(first_this_month, time.min, APP_TIMEZONE)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    """Naive timestamp считаем локальным временем предприятия (Europe/Moscow)."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=APP_TIMEZONE)
    return value.astimezone(timezone.utc)


def _save(db: Session, instance: Any) -> Any:
    try:
        db.add(instance)
        db.commit()
        db.refresh(instance)
        return instance
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "Не удалось сохранить запись: нарушено ограничение целостности "
            "(возможно, дублируется уникальное значение или указана несуществующая связь)."
        ) from exc


def report_counts(db: Session) -> dict[str, int]:
    return {
        "employees": db.scalar(select(func.count(Employee.id))) or 0,
        "departments": db.scalar(select(func.count(Department.id))) or 0,
        "rooms": db.scalar(select(func.count(Room.id))) or 0,
    }


def get_employees(db: Session) -> list[Employee]:
    return db.scalars(
        select(Employee)
        .options(selectinload(Employee.department), selectinload(Employee.employee_type))
        .order_by(Employee.last_name, Employee.first_name, Employee.middle_name)
    ).all()


def get_departments(db: Session) -> list[Department]:
    return db.scalars(
        select(Department)
        .options(selectinload(Department.department_type), selectinload(Department.head))
        .order_by(Department.name)
    ).all()


def get_rooms(db: Session) -> list[Room]:
    return db.scalars(select(Room).order_by(Room.number)).all()


def get_reference_data(db: Session) -> dict[str, list[Any]]:
    """Возвращает справочники для использования вызывающим приложением."""
    return {
        "employee_types": db.scalars(select(EmployeeType).order_by(EmployeeType.name)).all(),
        "department_types": db.scalars(select(DepartmentType).order_by(DepartmentType.name)).all(),
        "rooms": get_rooms(db),
        "departments": get_departments(db),
    }


def create_employee(db: Session, **fields: Any) -> Employee:
    allowed = {
        "employee_type_id", "department_id", "work_room_id", "manager_id",
        "last_name", "first_name", "middle_name", "position", "email", "phone",
    }
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"Недопустимые поля сотрудника: {', '.join(sorted(unknown))}")
    if not fields.get("last_name") or not fields.get("first_name"):
        raise ValueError("Фамилия и имя сотрудника обязательны.")
    return _save(db, Employee(**fields))


def update_employee(db: Session, employee_id: int, **fields: Any) -> Employee:
    allowed = {
        "employee_type_id", "department_id", "work_room_id", "manager_id",
        "last_name", "first_name", "middle_name", "position", "email", "phone",
    }
    if set(fields) - allowed:
        raise ValueError("Переданы недопустимые поля сотрудника.")
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise ValueError("Сотрудник не найден.")
    if "manager_id" in fields and fields["manager_id"] is not None:
        if fields["manager_id"] == employee_id:
            raise ValueError("Сотрудник не может быть руководителем самого себя.")
        current = db.get(Employee, fields["manager_id"])
        visited = {employee_id}
        while current is not None:
            if current.id in visited:
                raise ValueError("Назначение создаёт цикл в иерархии сотрудников.")
            visited.add(current.id)
            current = current.manager
    for key, value in fields.items():
        setattr(employee, key, value)
    if not employee.last_name or not employee.first_name:
        raise ValueError("Фамилия и имя сотрудника обязательны.")
    return _save(db, employee)


def delete_employee(db: Session, employee_id: int) -> None:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise ValueError("Сотрудник не найден.")
    db.delete(employee)
    db.commit()


def create_department(db: Session, **fields: Any) -> Department:
    allowed = {"department_type_id", "head_id", "parent_id", "name", "description"}
    if set(fields) - allowed:
        raise ValueError("Переданы недопустимые поля подразделения.")
    if not fields.get("name"):
        raise ValueError("Наименование подразделения обязательно.")
    return _save(db, Department(**fields))


def update_department(db: Session, department_id: int, **fields: Any) -> Department:
    allowed = {"department_type_id", "head_id", "parent_id", "name", "description"}
    if set(fields) - allowed:
        raise ValueError("Переданы недопустимые поля подразделения.")
    department = db.get(Department, department_id)
    if department is None:
        raise ValueError("Подразделение не найдено.")
    if fields.get("parent_id") == department_id:
        raise ValueError("Подразделение не может быть родителем самого себя.")
    if fields.get("parent_id") is not None:
        current = db.get(Department, fields["parent_id"])
        visited = {department_id}
        while current is not None:
            if current.id in visited:
                raise ValueError("Назначение создаёт цикл в иерархии подразделений.")
            visited.add(current.id)
            current = current.parent
    for key, value in fields.items():
        setattr(department, key, value)
    if not department.name:
        raise ValueError("Наименование подразделения обязательно.")
    return _save(db, department)


def delete_department(db: Session, department_id: int) -> None:
    department = db.get(Department, department_id)
    if department is None:
        raise ValueError("Подразделение не найдено.")
    db.delete(department)
    db.commit()


def create_room(db: Session, **fields: Any) -> Room:
    allowed = {"number", "name", "floor", "description"}
    if set(fields) - allowed:
        raise ValueError("Переданы недопустимые поля помещения.")
    if not fields.get("number") or not fields.get("name"):
        raise ValueError("Номер и наименование помещения обязательны.")
    return _save(db, Room(**fields))


def update_room(db: Session, room_id: int, **fields: Any) -> Room:
    allowed = {"number", "name", "floor", "description"}
    if set(fields) - allowed:
        raise ValueError("Переданы недопустимые поля помещения.")
    room = db.get(Room, room_id)
    if room is None:
        raise ValueError("Помещение не найдено.")
    for key, value in fields.items():
        setattr(room, key, value)
    if not room.number or not room.name:
        raise ValueError("Номер и наименование помещения обязательны.")
    return _save(db, room)


def delete_room(db: Session, room_id: int) -> None:
    room = db.get(Room, room_id)
    if room is None:
        raise ValueError("Помещение не найдено.")
    db.delete(room)
    db.commit()


def set_employee_authorized_rooms(
    db: Session, employee_id: int, room_ids: Iterable[int]
) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise ValueError("Сотрудник не найден.")
    ids = list(dict.fromkeys(int(value) for value in room_ids))
    rooms = db.scalars(select(Room).where(Room.id.in_(ids))).all() if ids else []
    if len(rooms) != len(ids):
        raise ValueError("Список содержит несуществующие помещения.")
    employee.authorized_rooms = rooms
    return _save(db, employee)


def start_workday(
    db: Session, employee_id: int, started_at: datetime | None = None
) -> AttendanceRecord:
    employee = db.scalar(
        select(Employee).where(Employee.id == employee_id).with_for_update()
    )
    if employee is None:
        raise ValueError("Сотрудник не найден.")
    opened = db.scalar(
        select(AttendanceRecord).where(
            AttendanceRecord.employee_id == employee_id,
            AttendanceRecord.ended_at.is_(None),
        )
    )
    if opened is not None:
        raise ValueError("У сотрудника уже есть незакрытая запись рабочего времени.")
    started_at = _as_utc(started_at or datetime.now(timezone.utc))
    overlap = db.scalar(
        select(AttendanceRecord.id).where(
            AttendanceRecord.employee_id == employee_id,
            AttendanceRecord.started_at <= started_at,
            (AttendanceRecord.ended_at.is_(None)) | (AttendanceRecord.ended_at > started_at),
        ).limit(1)
    )
    if overlap is not None:
        raise ValueError("Время начала пересекается с существующей записью.")
    return _save(
        db,
        AttendanceRecord(employee_id=employee_id, started_at=started_at),
    )


def end_workday(
    db: Session, employee_id: int, ended_at: datetime | None = None
) -> AttendanceRecord:
    employee = db.scalar(
        select(Employee).where(Employee.id == employee_id).with_for_update()
    )
    if employee is None:
        raise ValueError("Сотрудник не найден.")
    record = db.scalar(
        select(AttendanceRecord).where(
            AttendanceRecord.employee_id == employee_id,
            AttendanceRecord.ended_at.is_(None),
        )
    )
    if record is None:
        raise ValueError("Для сотрудника не найдена открытая запись рабочего времени.")
    ended_at = ended_at or datetime.now(timezone.utc)
    ended_at = _as_utc(ended_at)
    if ended_at < _as_utc(record.started_at):
        raise ValueError("Время окончания не может быть раньше времени начала.")
    overlap = db.scalar(
        select(AttendanceRecord.id).where(
            AttendanceRecord.employee_id == employee_id,
            AttendanceRecord.id != record.id,
            AttendanceRecord.started_at < ended_at,
            (AttendanceRecord.ended_at.is_(None)) | (AttendanceRecord.ended_at > record.started_at),
        ).limit(1)
    )
    if overlap is not None:
        raise ValueError("Интервал пересекается с другой записью рабочего времени.")
    record.ended_at = ended_at
    return _save(db, record)


def get_attendance_records(
    db: Session,
    employee_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[AttendanceRecord]:
    query = select(AttendanceRecord).order_by(AttendanceRecord.started_at.desc())
    if employee_id is not None:
        query = query.where(AttendanceRecord.employee_id == employee_id)
    if date_from is not None:
        query = query.where(
            func.coalesce(AttendanceRecord.ended_at, datetime.now(timezone.utc)) >= datetime.combine(date_from, time.min, APP_TIMEZONE).astimezone(timezone.utc)
        )
    if date_to is not None:
        query = query.where(
            AttendanceRecord.started_at < datetime.combine(date_to + timedelta(days=1), time.min, APP_TIMEZONE).astimezone(timezone.utc)
        )
    return db.scalars(query).all()


def get_employee_report(
    db: Session,
    *,
    room_ids: Iterable[int],
    department_ids: Iterable[int],
    min_subordinates: int = 3,
    min_authorized_rooms: int = 2,
    min_hours_last_month: float | None = None,
    reference_date: date | None = None,
) -> list[dict[str, Any]]:
    """Return filtered employee rows with previous-month attendance totals."""
    if min_subordinates < 0 or min_authorized_rooms < 0:
        raise ValueError("Пороговые количества не могут быть отрицательными.")
    if min_hours_last_month is not None and min_hours_last_month < 0:
        raise ValueError("Количество часов не может быть отрицательным.")
    rooms = list(dict.fromkeys(int(v) for v in room_ids))
    departments = list(dict.fromkeys(int(v) for v in department_ids))
    reference_date = reference_date or datetime.now(APP_TIMEZONE).date()
    period_start, period_end = _month_bounds_utc(reference_date)

    from sqlalchemy.orm import aliased
    subordinate = aliased(Employee)
    subordinate_count = (select(func.count(subordinate.id))
        .where(subordinate.manager_id == Employee.id).correlate(Employee).scalar_subquery())
    selected_room_count = (select(func.count(EmployeeRoom.room_id))
        .where(EmployeeRoom.employee_id == Employee.id, EmployeeRoom.room_id.in_(rooms))
        .correlate(Employee).scalar_subquery()) if rooms else select(func.cast(0, Integer)).scalar_subquery()
    clipped_end = func.least(AttendanceRecord.ended_at, period_end)
    clipped_start = func.greatest(AttendanceRecord.started_at, period_start)
    hours_expr = (select(func.coalesce(func.sum(func.extract("epoch", clipped_end - clipped_start)), 0) / 3600.0)
        .where(AttendanceRecord.employee_id == Employee.id,
               AttendanceRecord.ended_at.is_not(None),
               AttendanceRecord.started_at < period_end,
               AttendanceRecord.ended_at > period_start)
        .correlate(Employee).scalar_subquery())

    query = select(Employee, subordinate_count, selected_room_count, hours_expr).where(
        subordinate_count >= min_subordinates
    )
    if departments:
        query = query.where(Employee.department_id.in_(departments))
    if rooms:
        query = query.where(selected_room_count >= min_authorized_rooms)
    if min_hours_last_month is not None:
        query = query.where(hours_expr >= min_hours_last_month)

    rows = db.execute(query.options(
        selectinload(Employee.department), selectinload(Employee.manager),
        selectinload(Employee.subordinates),
    ).order_by(Employee.last_name, Employee.first_name)).all()
    return [{
        "employee": employee,
        "subordinate_count": int(subordinates),
        "selected_room_count": int(room_count),
        "hours_last_month": float(hours or 0),
    } for employee, subordinates, room_count, hours in rows]
