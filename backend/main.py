from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from .database import get_db
from .services import get_employees, report_counts
from .api import router as api_router

ROOT_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(
    title="Enterprise HR System",
    description="Веб-интерфейс и REST API системы учёта кадров предприятия.",
    version="1.0.0",
)

# REST API подключается дополнительно; существующие HTML-маршруты сохраняются
# для совместимости с текущим web-интерфейсом и PyQt desktop-клиентом.
app.include_router(api_router)

templates = Jinja2Templates(directory=str(ROOT_DIR / "frontend" / "templates"))
app.mount(
    "/static",
    StaticFiles(directory=ROOT_DIR / "frontend" / "static"),
    name="static",
)


@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"counts": report_counts(db)},
    )


@app.get("/employees", response_class=HTMLResponse)
def employees(request: Request):
    return templates.TemplateResponse(request=request, name="employees.html")


@app.get("/departments", response_class=HTMLResponse)
def departments(request: Request):
    return templates.TemplateResponse(request=request, name="departments.html")


@app.get("/rooms", response_class=HTMLResponse)
def rooms(request: Request):
    return templates.TemplateResponse(request=request, name="rooms.html")


@app.get("/references", response_class=HTMLResponse)
def references_page(request: Request):
    return templates.TemplateResponse(request=request, name="references.html")


@app.get("/attendance", response_class=HTMLResponse)
def attendance_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(request=request, name="attendance.html", context={"employees": get_employees(db)})


@app.get("/reports/employees", response_class=HTMLResponse)
def employee_report_page(request: Request):
    return templates.TemplateResponse(request=request, name="report.html")


@app.get("/health")
def health():
    return {"status": "ok"}
