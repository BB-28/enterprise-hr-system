from __future__ import annotations

from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .models import DepartmentType, EmployeeType, Employee, Department, Room, AttendanceRecord
from . import services

router = APIRouter(prefix="/api/v1", tags=["REST API v1"])


# ---------- Входные схемы ----------
class EmployeeCreate(BaseModel):
    employee_type_id: int | None = None
    department_id: int | None = None
    work_room_id: int | None = None
    manager_id: int | None = None
    last_name: str = Field(min_length=1, max_length=100)
    first_name: str = Field(min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    position: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)


class EmployeeUpdate(BaseModel):
    employee_type_id: int | None = None
    department_id: int | None = None
    work_room_id: int | None = None
    manager_id: int | None = None
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    middle_name: str | None = Field(default=None, max_length=100)
    position: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)


class DepartmentCreate(BaseModel):
    department_type_id: int | None = None
    head_id: int | None = None
    parent_id: int | None = None
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None


class DepartmentUpdate(BaseModel):
    department_type_id: int | None = None
    head_id: int | None = None
    parent_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class RoomCreate(BaseModel):
    number: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    floor: int | None = None
    description: str | None = None


class RoomUpdate(BaseModel):
    number: str | None = Field(default=None, min_length=1, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    floor: int | None = None
    description: str | None = None


class RoomAccessUpdate(BaseModel):
    room_ids: list[int] = Field(default_factory=list)


class TypeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class TypeUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class AttendanceAction(BaseModel):
    timestamp: datetime | None = None


class EmployeeReportRequest(BaseModel):
    room_ids: list[int] = Field(default_factory=list)
    department_ids: list[int] = Field(default_factory=list)
    min_subordinates: int = Field(default=3, ge=0)
    min_authorized_rooms: int = Field(default=2, ge=0)
    min_hours_last_month: float | None = Field(default=None, ge=0)
    reference_date: date | None = None


# ---------- Сериализация ----------
def _employee_out(e: Employee) -> dict[str, Any]:
    return {
        "id": e.id,
        "last_name": e.last_name,
        "first_name": e.first_name,
        "middle_name": e.middle_name,
        "full_name": " ".join(x for x in [e.last_name, e.first_name, e.middle_name] if x),
        "position": e.position,
        "email": e.email,
        "phone": e.phone,
        "employee_type_id": e.employee_type_id,
        "employee_type": e.employee_type.name if e.employee_type else None,
        "department_id": e.department_id,
        "department": e.department.name if e.department else None,
        "work_room_id": e.work_room_id,
        "work_room": e.work_room.number if e.work_room else None,
        "manager_id": e.manager_id,
        "manager_name": _full_name(e.manager) if e.manager else None,
        "subordinate_count": len(e.subordinates),
        "authorized_rooms": [
            {"id": r.id, "number": r.number, "name": r.name}
            for r in sorted(e.authorized_rooms, key=lambda x: x.number)
        ],
    }


def _full_name(e: Employee) -> str:
    return " ".join(x for x in [e.last_name, e.first_name, e.middle_name] if x)


def _department_out(d: Department) -> dict[str, Any]:
    return {
        "id": d.id,
        "name": d.name,
        "description": d.description,
        "department_type_id": d.department_type_id,
        "department_type": d.department_type.name if d.department_type else None,
        "head_id": d.head_id,
        "head_name": _full_name(d.head) if d.head else None,
        "parent_id": d.parent_id,
        "parent_name": d.parent.name if d.parent else None,
        "employee_count": len(d.employees),
        "children": [{"id": child.id, "name": child.name} for child in d.children],
    }


def _room_out(r: Room) -> dict[str, Any]:
    return {
        "id": r.id,
        "number": r.number,
        "name": r.name,
        "floor": r.floor,
        "description": r.description,
        "employee_count": len(r.employees),
        "authorized_employee_count": len(r.authorized_employees),
    }


def _attendance_out(a: AttendanceRecord) -> dict[str, Any]:
    return {
        "id": a.id,
        "employee_id": a.employee_id,
        "employee_name": _full_name(a.employee) if a.employee else None,
        "started_at": a.started_at,
        "ended_at": a.ended_at,
        "duration_seconds": (
            (a.ended_at - a.started_at).total_seconds() if a.ended_at else None
        ),
    }


def _service_call(call, *args, **kwargs):
    try:
        return call(*args, **kwargs)
    except ValueError as exc:
        message = str(exc)
        code = status.HTTP_404_NOT_FOUND if message.endswith("не найден.") else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=message) from exc


def _save_type(db: Session, model, name: str, item_id: int | None = None):
    try:
        if item_id is None:
            item = model(name=name)
            db.add(item)
        else:
            item = db.get(model, item_id)
            if item is None:
                raise HTTPException(status_code=404, detail="Тип не найден.")
            item.name = name
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Тип с таким названием уже существует.") from exc


@router.get("/health")
def api_health():
    return {"status": "ok", "api_version": "1.0"}


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    return services.report_counts(db)


# ---------- Справочные данные ----------
@router.get("/references")
def references(db: Session = Depends(get_db)):
    return {
        "employee_types": [{"id": x.id, "name": x.name} for x in db.scalars(select(EmployeeType).order_by(EmployeeType.name))],
        "department_types": [{"id": x.id, "name": x.name} for x in db.scalars(select(DepartmentType).order_by(DepartmentType.name))],
        "departments": [_department_out(x) for x in services.get_departments(db)],
        "rooms": [_room_out(x) for x in services.get_rooms(db)],
        "employees": [_employee_out(x) for x in services.get_employees(db)],
    }


@router.get("/employee-types")
def list_employee_types(db: Session = Depends(get_db)):
    return [{"id": x.id, "name": x.name} for x in db.scalars(select(EmployeeType).order_by(EmployeeType.name))]


@router.post("/employee-types", status_code=201)
def create_employee_type(data: TypeCreate, db: Session = Depends(get_db)):
    x = _save_type(db, EmployeeType, data.name.strip())
    return {"id": x.id, "name": x.name}


@router.patch("/employee-types/{item_id}")
def update_employee_type(item_id: int, data: TypeUpdate, db: Session = Depends(get_db)):
    x = _save_type(db, EmployeeType, data.name.strip(), item_id)
    return {"id": x.id, "name": x.name}


@router.delete("/employee-types/{item_id}", status_code=204)
def delete_employee_type(item_id: int, db: Session = Depends(get_db)):
    _delete_type(db, EmployeeType, item_id)
    return Response(status_code=204)


@router.get("/department-types")
def list_department_types(db: Session = Depends(get_db)):
    return [{"id": x.id, "name": x.name} for x in db.scalars(select(DepartmentType).order_by(DepartmentType.name))]


@router.post("/department-types", status_code=201)
def create_department_type(data: TypeCreate, db: Session = Depends(get_db)):
    x = _save_type(db, DepartmentType, data.name.strip())
    return {"id": x.id, "name": x.name}


@router.patch("/department-types/{item_id}")
def update_department_type(item_id: int, data: TypeUpdate, db: Session = Depends(get_db)):
    x = _save_type(db, DepartmentType, data.name.strip(), item_id)
    return {"id": x.id, "name": x.name}


@router.delete("/department-types/{item_id}", status_code=204)
def delete_department_type(item_id: int, db: Session = Depends(get_db)):
    _delete_type(db, DepartmentType, item_id)
    return Response(status_code=204)


def _delete_type(db: Session, model, item_id: int):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Тип не найден.")
    db.delete(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Невозможно удалить используемый тип.") from exc


# ---------- Сотрудники ----------
@router.get("/employees")
def list_employees(db: Session = Depends(get_db)):
    return [_employee_out(x) for x in services.get_employees(db)]


@router.get("/employees/{employee_id}")
def read_employee(employee_id: int, db: Session = Depends(get_db)):
    item = db.get(Employee, employee_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Сотрудник не найден.")
    return _employee_out(item)


@router.post("/employees", status_code=201)
def create_employee(data: EmployeeCreate, db: Session = Depends(get_db)):
    item = _service_call(services.create_employee, db, **data.model_dump())
    return _employee_out(item)


@router.patch("/employees/{employee_id}")
def update_employee(employee_id: int, data: EmployeeUpdate, db: Session = Depends(get_db)):
    item = _service_call(services.update_employee, db, employee_id, **data.model_dump(exclude_unset=True))
    return _employee_out(item)


@router.delete("/employees/{employee_id}", status_code=204)
def delete_employee(employee_id: int, db: Session = Depends(get_db)):
    _service_call(services.delete_employee, db, employee_id)
    return Response(status_code=204)


@router.put("/employees/{employee_id}/authorized-rooms")
def update_employee_rooms(employee_id: int, data: RoomAccessUpdate, db: Session = Depends(get_db)):
    item = _service_call(services.set_employee_authorized_rooms, db, employee_id, data.room_ids)
    return _employee_out(item)


# ---------- Подразделения ----------
@router.get("/departments")
def list_departments(db: Session = Depends(get_db)):
    return [_department_out(x) for x in services.get_departments(db)]


@router.get("/departments/{department_id}")
def read_department(department_id: int, db: Session = Depends(get_db)):
    item = db.get(Department, department_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Подразделение не найдено.")
    return _department_out(item)


@router.post("/departments", status_code=201)
def create_department(data: DepartmentCreate, db: Session = Depends(get_db)):
    item = _service_call(services.create_department, db, **data.model_dump())
    return _department_out(item)


@router.patch("/departments/{department_id}")
def update_department(department_id: int, data: DepartmentUpdate, db: Session = Depends(get_db)):
    item = _service_call(services.update_department, db, department_id, **data.model_dump(exclude_unset=True))
    return _department_out(item)


@router.delete("/departments/{department_id}", status_code=204)
def delete_department(department_id: int, db: Session = Depends(get_db)):
    _service_call(services.delete_department, db, department_id)
    return Response(status_code=204)


# ---------- Помещения ----------
@router.get("/rooms")
def list_rooms(db: Session = Depends(get_db)):
    return [_room_out(x) for x in services.get_rooms(db)]


@router.get("/rooms/{room_id}")
def read_room(room_id: int, db: Session = Depends(get_db)):
    item = db.get(Room, room_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Помещение не найдено.")
    return _room_out(item)


@router.post("/rooms", status_code=201)
def create_room(data: RoomCreate, db: Session = Depends(get_db)):
    item = _service_call(services.create_room, db, **data.model_dump())
    return _room_out(item)


@router.patch("/rooms/{room_id}")
def update_room(room_id: int, data: RoomUpdate, db: Session = Depends(get_db)):
    item = _service_call(services.update_room, db, room_id, **data.model_dump(exclude_unset=True))
    return _room_out(item)


@router.delete("/rooms/{room_id}", status_code=204)
def delete_room(room_id: int, db: Session = Depends(get_db)):
    _service_call(services.delete_room, db, room_id)
    return Response(status_code=204)


# ---------- Учёт рабочего времени ----------
@router.get("/attendance")
def list_attendance(
    employee_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="date_from не может быть позже date_to.")
    records = services.get_attendance_records(db, employee_id, date_from, date_to)
    return [_attendance_out(x) for x in records]


@router.post("/employees/{employee_id}/attendance/start", status_code=201)
def start_attendance(employee_id: int, data: AttendanceAction | None = None, db: Session = Depends(get_db)):
    item = _service_call(services.start_workday, db, employee_id, data.timestamp if data else None)
    return _attendance_out(item)


@router.post("/employees/{employee_id}/attendance/end")
def end_attendance(employee_id: int, data: AttendanceAction | None = None, db: Session = Depends(get_db)):
    item = _service_call(services.end_workday, db, employee_id, data.timestamp if data else None)
    return _attendance_out(item)


# ---------- Отчёт ----------
@router.post("/reports/employees")
def employee_report(data: EmployeeReportRequest, db: Session = Depends(get_db)):
    items = _service_call(
        services.get_employee_report,
        db,
        room_ids=data.room_ids,
        department_ids=data.department_ids,
        min_subordinates=data.min_subordinates,
        min_authorized_rooms=data.min_authorized_rooms,
        min_hours_last_month=data.min_hours_last_month,
        reference_date=data.reference_date,
    )
    result = []
    for row in items:
        item = row["employee"]
        out = _employee_out(item)
        out["subordinate_count"] = row["subordinate_count"]
        out["selected_room_count"] = row["selected_room_count"]
        out["hours_last_month"] = round(row["hours_last_month"], 2)
        result.append(out)
    return {"count": len(result), "items": result}
