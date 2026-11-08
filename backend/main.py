from pathlib import Path
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from .database import get_db
from .services import get_departments, get_employees, get_rooms, report_counts
from fastapi.staticfiles import StaticFiles
from backend.models import *
from backend.services import *

ROOT_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(title="Enterprise HR System")

templates = Jinja2Templates(
    directory=str(ROOT_DIR / "frontend" / "templates")
)

app.mount(
    "/static",
    StaticFiles(directory=ROOT_DIR / "frontend" / "static"),
    name="static"
)
@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"counts": report_counts(db)},
    )

@app.get("/employees", response_class=HTMLResponse)
def employees(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request=request, name="employees.html",
        context={"employees": get_employees(db)},
    )

@app.get("/departments", response_class=HTMLResponse)
def departments(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request=request, name="departments.html",
        context={"departments": get_departments(db)},
    )

@app.get("/rooms", response_class=HTMLResponse)
def rooms(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request=request, name="rooms.html",
        context={"rooms": get_rooms(db)},
    )

@app.get("/health")
def health():
    return {"status": "ok"}
