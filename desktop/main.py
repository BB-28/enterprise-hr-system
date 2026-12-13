"""Native PyQt client for the monolithic HR application REST API."""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from PyQt6.QtCore import Qt, QUrl, QDate, QObject
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDateEdit, QDialog, QDialogButtonBox,
    QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QSpinBox,
    QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QInputDialog,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


class ApiClient(QObject):
    """Asynchronous JSON client. It has no database dependencies."""
    def __init__(self, base_url: str):
        super().__init__()
        self.server_url = base_url.rstrip("/")
        self.base_url = self.server_url + "/api/v1/"
        self.manager = QNetworkAccessManager(self)

    def request(self, method: str, path: str, data=None, callback=None):
        url = QUrl(self.base_url + path.lstrip("/"))
        req = QNetworkRequest(url)
        req.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
        body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else b""
        if method == "GET":
            reply = self.manager.get(req)
        elif method == "POST":
            reply = self.manager.post(req, body)
        elif method == "PUT":
            reply = self.manager.put(req, body)
        elif method == "DELETE":
            reply = self.manager.deleteResource(req)
        else:
            reply = self.manager.sendCustomRequest(req, method.encode("ascii"), body)
        reply.finished.connect(lambda: self._finished(reply, callback))

    def get(self, path, callback=None): self.request("GET", path, callback=callback)
    def post(self, path, data, callback=None): self.request("POST", path, data, callback)
    def patch(self, path, data, callback=None): self.request("PATCH", path, data, callback)
    def put(self, path, data, callback=None): self.request("PUT", path, data, callback)
    def delete(self, path, callback=None): self.request("DELETE", path, callback=callback)

    def _finished(self, reply, callback=None):
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        raw = bytes(reply.readAll())
        try:
            data = json.loads(raw.decode("utf-8")) if raw else None
        except (UnicodeDecodeError, json.JSONDecodeError):
            data = None
        http_status = int(status) if status is not None else None
        http_error = http_status is not None and not 200 <= http_status < 300
        if http_error or (http_status is None and reply.error()):
            message = data.get("detail") if isinstance(data, dict) else None
            if isinstance(message, list):
                message = "; ".join(str(x.get("msg", x)) for x in message)
            if http_status is None and reply.error():
                error = f"Не удалось подключиться к FastAPI по адресу {self.server_url}. Проверьте, что сервер запущен. Детали: {reply.errorString()}"
            else:
                error = str(message or reply.errorString() or f"Ошибка сервера ({http_status})")
            if reply.error():
                reply_url = getattr(reply, "url", None)
                if reply_url:
                    error = f"{error} [{reply_url().toString()}]"
            if http_status is not None and http_status >= 500:
                error = f"Ошибка сервера ({http_status}). {error}"
            if callback: callback(None, error)
        else:
            if callback: callback(data, None)
        reply.deleteLater()


def label_name(row):
    return row.get("full_name") or " ".join(str(row.get(k) or "") for k in ("last_name", "first_name", "middle_name")).strip() or row.get("name") or row.get("number") or str(row.get("id", ""))


def get_web_url() -> QUrl:
    raw_port = os.getenv("APP_PORT", "8000")
    try:
        port = int(raw_port)
    except ValueError:
        port = 8000
    url = QUrl(os.getenv("WEB_URL", f"http://127.0.0.1:{port}").strip())
    if url.scheme() not in {"http", "https"} or not url.host():
        raise ValueError("WEB_URL должен быть полным HTTP(S) адресом.")
    return url


class MultiCheckList(QWidget):
    def __init__(self, rows=(), selected=()):
        super().__init__()
        self.list = QListWidget()
        self.list.setMaximumHeight(130)
        layout = QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0); layout.addWidget(self.list)
        self.set_rows(rows, selected)

    def set_rows(self, rows, selected=()):
        selected = {int(x) for x in selected}
        self.list.clear()
        for row in rows:
            item = QListWidgetItem(label_name(row)); item.setData(Qt.ItemDataRole.UserRole, row["id"])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if int(row["id"]) in selected else Qt.CheckState.Unchecked)
            self.list.addItem(item)

    def values(self):
        return [self.list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.list.count()) if self.list.item(i).checkState() == Qt.CheckState.Checked]


class EntityDialog(QDialog):
    def __init__(self, kind, references, item=None, parent=None):
        super().__init__(parent)
        self.kind, self.item, self.references = kind, item or {}, references
        self.setWindowTitle(("Изменить" if item else "Добавить") + ": " + {"employees":"сотрудника", "departments":"подразделение", "rooms":"помещение"}[kind])
        self.resize(520, 620)
        self.form = QFormLayout(self)
        self.fields = {}
        self._build()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); self.form.addRow(buttons)

    def _line(self, key, title, maxlen=200):
        w = QLineEdit(str(self.item.get(key) or "")); w.setMaxLength(maxlen); self.fields[key] = w; self.form.addRow(title, w)

    def _combo(self, key, title, rows, selected=None, nullable=True):
        w = QComboBox(); w.addItem("—", None) if nullable else None
        for row in rows: w.addItem(label_name(row), row["id"])
        idx = w.findData(selected); w.setCurrentIndex(max(0, idx)); self.fields[key] = w; self.form.addRow(title, w)

    def _build(self):
        r, i = self.references, self.item
        if self.kind == "employees":
            for key, title, length in (("last_name","Фамилия",100),("first_name","Имя",100),("middle_name","Отчество",100),("position","Должность",200),("email","E-mail",200),("phone","Телефон",50)): self._line(key,title,length)
            self._combo("employee_type_id","Тип сотрудника",r["employee_types"],i.get("employee_type_id"))
            self._combo("department_id","Подразделение",r["departments"],i.get("department_id"))
            self._combo("work_room_id","Рабочий кабинет",r["rooms"],i.get("work_room_id"))
            self._combo("manager_id","Руководитель",[e for e in r["employees"] if e["id"] != i.get("id")],i.get("manager_id"))
            checked = [x["id"] for x in i.get("authorized_rooms", [])]
            self.fields["room_ids"] = MultiCheckList(r["rooms"], checked); self.form.addRow("Доступ в помещения",self.fields["room_ids"])
        elif self.kind == "departments":
            self._line("name","Наименование",200)
            self._line("description","Описание",2000)
            self._combo("department_type_id","Тип подразделения",r["department_types"],i.get("department_type_id"))
            self._combo("head_id","Руководитель",r["employees"],i.get("head_id"))
            self._combo("parent_id","Родительское подразделение",[d for d in r["departments"] if d["id"] != i.get("id")],i.get("parent_id"))
        else:
            self._line("number","Номер",50); self._line("name","Наименование",200)
            floor=QSpinBox(); floor.setRange(-10,300); floor.setSpecialValueText("—"); floor.setValue(i.get("floor") if i.get("floor") is not None else -10); self.fields["floor"]=floor; self.form.addRow("Этаж",floor)
            self._line("description","Описание",2000)

    def payload(self):
        result={}
        for key,w in self.fields.items():
            if key == "room_ids": continue
            if isinstance(w,QLineEdit): result[key]=w.text().strip() or None
            elif isinstance(w,QComboBox): result[key]=w.currentData()
            elif isinstance(w,QSpinBox): result[key]=None if w.value()==-10 else w.value()
        if self.kind == "employees":
            result["last_name"] = result.get("last_name") or ""
            result["first_name"] = result.get("first_name") or ""
        return result


class CrudPage(QWidget):
    def __init__(self, api, kind, title, columns, parent=None):
        super().__init__(parent); self.api,self.kind,self.columns=api,kind,columns; self.rows=[]
        layout=QVBoxLayout(self); top=QHBoxLayout(); self.title=QLabel(title); self.title.setStyleSheet("font-size:22px;font-weight:600")
        self.status=QLabel(); top.addWidget(self.title); top.addStretch(); top.addWidget(self.status); layout.addLayout(top)
        self.table=QTableWidget(0,len(columns)); self.table.setHorizontalHeaderLabels([x[1] for x in columns]); self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows); self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers); self.table.horizontalHeader().setStretchLastSection(True); self.table.setWordWrap(False); layout.addWidget(self.table)
        bar=QHBoxLayout(); self.add_btn=QPushButton("Добавить"); self.edit_btn=QPushButton("Изменить"); self.del_btn=QPushButton("Удалить"); self.refresh_btn=QPushButton("Обновить")
        for b in (self.add_btn,self.edit_btn,self.del_btn,self.refresh_btn): bar.addWidget(b)
        bar.addStretch(); layout.addLayout(bar)
        self.add_btn.clicked.connect(self.add); self.edit_btn.clicked.connect(self.edit); self.del_btn.clicked.connect(self.delete); self.refresh_btn.clicked.connect(self.load)
        self.table.doubleClicked.connect(self.edit)

    def load(self): self.status.setText("Загрузка…"); self.api.get(self.kind, self.populate_result)
    def populate_result(self, rows, err):
        if err: self.show_error(err)
        else: self.populate(rows)
    def populate(self, rows):
        self.rows=rows or []; self.status.setText(f"Записей: {len(self.rows)}"); self.table.setRowCount(len(self.rows))
        for ri,row in enumerate(self.rows):
            for ci,(key,_) in enumerate(self.columns):
                value=row.get(key)
                if key=="full_name": value=label_name(row)
                if key=="subordinate_names":
                    value=", ".join(label_name(person) for person in self.rows if person.get("manager_id")==row.get("id"))
                if isinstance(value,list): value=", ".join(label_name(x) for x in value)
                self.table.setItem(ri,ci,QTableWidgetItem("—" if value is None or value=="" else str(value)))
            self.table.item(ri,0).setData(Qt.ItemDataRole.UserRole,row)
        self.table.resizeColumnsToContents()
    def selected(self):
        row=self.table.currentRow(); return self.rows[row] if 0<=row<len(self.rows) else None
    def add(self): self.open_form(None)
    def edit(self):
        item=self.selected()
        if item: self.open_form(item)
        else: self.status.setText("Выберите строку.")
    def open_form(self,item):
        def got(refs,err):
            if err: self.show_error(err); return
            dlg=EntityDialog(self.kind,refs,item,self)
            if dlg.exec()!=QDialog.DialogCode.Accepted: return
            payload=dlg.payload(); path=self.kind if item is None else f"{self.kind}/{item['id']}"
            action=self.api.post if item is None else self.api.patch
            def saved(result,error):
                if error: self.show_error(error); return
                if self.kind=="employees":
                    emp_id=result["id"]
                    self.api.put(f"employees/{emp_id}/authorized-rooms",{"room_ids":dlg.fields["room_ids"].values()},lambda data,error:self.load() if not error else self.show_error(error))
                else:self.load()
            action(path,payload,saved)
        self.api.get("references",got)
    def delete(self):
        item=self.selected()
        if not item: self.status.setText("Выберите строку."); return
        if QMessageBox.question(self,"Подтверждение",f"Удалить запись «{label_name(item)}»?")!=QMessageBox.StandardButton.Yes:return
        def done(data,err):
            if err:self.show_error(err)
            else:self.load()
        self.api.delete(f"{self.kind}/{item['id']}",done)
    def show_error(self,message): self.status.setText(message); QMessageBox.warning(self,"Ошибка",message)


class MainWindow(QMainWindow):
    def __init__(self, base_url):
        super().__init__(); self.setWindowTitle("Система учёта кадров — Desktop"); self.resize(1400,850)
        self.api=ApiClient(base_url); self.nav=QListWidget(); self.stack=QStackedWidget(); self.pages=[]
        root=QWidget(); box=QHBoxLayout(root); self.nav.setFixedWidth(210); box.addWidget(self.nav); box.addWidget(self.stack,1); self.setCentralWidget(root)
        specs=[("Главная","dashboard",[("employees","Сотрудники"),("departments","Подразделения"),("rooms","Помещения")]),("Сотрудники","employees",[("full_name","ФИО"),("position","Должность"),("department","Подразделение"),("manager_name","Руководитель"),("subordinate_count","Подчинённые"),("subordinate_names","Имена подчинённых"),("work_room","Кабинет"),("email","E-mail")]),("Подразделения","departments",[("name","Наименование"),("department_type","Тип"),("head_name","Руководитель"),("parent_name","Вышестоящее")]),("Помещения","rooms",[("number","Номер"),("name","Наименование"),("floor","Этаж"),("employee_count","Сотрудники"),("authorized_employee_count","Допуски")])]
        self.pages.append(self.dashboard_page())
        for title,kind,cols in specs[1:]: self.pages.append(CrudPage(self.api,kind,title,cols))
        self.pages.append(self.references_page()); self.pages.append(self.attendance_page()); self.pages.append(self.report_page())
        for title,page in zip(["Главная","Сотрудники","Подразделения","Помещения","Типы справочников","Рабочее время","Отчёт"],self.pages): self.nav.addItem(title); self.stack.addWidget(page)
        self.nav.currentRowChanged.connect(self.navigate); self.nav.setCurrentRow(0); self.navigate(0)

    def navigate(self,index):
        if index<0:return
        self.stack.setCurrentIndex(index); page=self.pages[index]
        if isinstance(page,CrudPage):page.load()
        elif index==0:self.load_dashboard()
        elif index==4:self.load_references()
        elif index==5:self.load_attendance_employees()
        elif index==6:self.load_report_refs()

    def dashboard_page(self):
        w=QWidget(); l=QVBoxLayout(w); title=QLabel("Обзор предприятия"); title.setStyleSheet("font-size:24px;font-weight:600"); l.addWidget(title); self.dashboard=QLabel("Загрузка сводки…"); self.dashboard.setStyleSheet("font-size:18px;padding:24px"); l.addWidget(self.dashboard); refresh=QPushButton("Обновить"); refresh.clicked.connect(self.load_dashboard); l.addWidget(refresh); l.addStretch(); return w
    def load_dashboard(self):
        def done(data,err):self.dashboard.setText(err or f"Сотрудников: {data.get('employees',0)}\nПодразделений: {data.get('departments',0)}\nПомещений: {data.get('rooms',0)}")
        self.api.get("dashboard",done)

    def references_page(self):
        w=QWidget(); l=QVBoxLayout(w); l.addWidget(QLabel("Типы сотрудников и подразделений")); self.ref_kind=QComboBox();self.ref_kind.addItem("Типы сотрудников","employee-types");self.ref_kind.addItem("Типы подразделений","department-types");l.addWidget(self.ref_kind);self.ref_table=QTableWidget(0,2);self.ref_table.setHorizontalHeaderLabels(["ID","Наименование"]);l.addWidget(self.ref_table);bar=QHBoxLayout();self.ref_add=QPushButton("Добавить");self.ref_edit=QPushButton("Изменить");self.ref_delete=QPushButton("Удалить");self.ref_reload=QPushButton("Обновить");[bar.addWidget(b) for b in (self.ref_add,self.ref_edit,self.ref_delete,self.ref_reload)];l.addLayout(bar);self.ref_status=QLabel();l.addWidget(self.ref_status);self.ref_kind.currentIndexChanged.connect(self.load_references);self.ref_reload.clicked.connect(self.load_references);self.ref_add.clicked.connect(lambda:self.edit_reference(None));self.ref_edit.clicked.connect(self.edit_reference_selected);self.ref_delete.clicked.connect(self.delete_reference);return w
    def load_references(self):
        self.api.get(self.ref_kind.currentData(),self.fill_refs)
    def fill_refs(self,data,err):
        if err:self.ref_status.setText(err);return
        self.ref_table.setRowCount(len(data));
        for n,row in enumerate(data):self.ref_table.setItem(n,0,QTableWidgetItem(str(row["id"])));self.ref_table.setItem(n,1,QTableWidgetItem(row["name"]))
        self.ref_status.setText(f"Записей: {len(data)}")
    def edit_reference_selected(self):
        row=self.ref_table.currentRow()
        if row<0:self.ref_status.setText("Выберите строку.");return
        self.edit_reference({"id":int(self.ref_table.item(row,0).text()),"name":self.ref_table.item(row,1).text()})
    def edit_reference(self,item):
        name,ok=QInputDialog.getText(self,"Тип справочника","Наименование:",text=item["name"] if item else "")
        if not ok or not name.strip():return
        path=self.ref_kind.currentData()+(f"/{item['id']}" if item else "")
        cb=self.api.patch if item else self.api.post
        cb(path,{"name":name.strip()},lambda d,e:(self.ref_status.setText(e or "Сохранено"),self.load_references()))
    def delete_reference(self):
        row=self.ref_table.currentRow()
        if row<0:return
        if QMessageBox.question(self,"Подтверждение","Удалить выбранный тип?")!=QMessageBox.StandardButton.Yes:return
        ident=self.ref_table.item(row,0).text(); self.api.delete(f"{self.ref_kind.currentData()}/{ident}",lambda d,e:(self.ref_status.setText(e or "Удалено"),self.load_references()))

    def attendance_page(self):
        w=QWidget();l=QVBoxLayout(w);t=QLabel("Учёт рабочего времени");t.setStyleSheet("font-size:22px;font-weight:600");l.addWidget(t);self.att_employee=QComboBox();l.addWidget(self.att_employee);bar=QHBoxLayout();self.att_start=QPushButton("Начать рабочий день");self.att_end=QPushButton("Завершить рабочий день");self.att_start.clicked.connect(lambda:self.att_action("start"));self.att_end.clicked.connect(lambda:self.att_action("end"));bar.addWidget(self.att_start);bar.addWidget(self.att_end);l.addLayout(bar);dates=QHBoxLayout();self.date_from=QDateEdit(QDate.currentDate().addMonths(-1));self.date_from.setCalendarPopup(True);self.date_to=QDateEdit(QDate.currentDate());self.date_to.setCalendarPopup(True);dates.addWidget(QLabel("С"));dates.addWidget(self.date_from);dates.addWidget(QLabel("По"));dates.addWidget(self.date_to);load=QPushButton("Показать историю");load.clicked.connect(self.load_attendance);dates.addWidget(load);l.addLayout(dates);self.att_status=QLabel();l.addWidget(self.att_status);self.att_table=QTableWidget(0,4);self.att_table.setHorizontalHeaderLabels(["Сотрудник","Начало","Окончание","Часы"]);self.att_table.horizontalHeader().setStretchLastSection(True);l.addWidget(self.att_table);return w
    def load_attendance_employees(self):
        self.api.get("employees",self.fill_att_employees)
    def fill_att_employees(self,data,err):
        if err:self.att_status.setText(err);return
        self.att_employee.clear()
        for row in data:self.att_employee.addItem(label_name(row),row["id"])
        self.load_attendance()
    def att_action(self,action):
        ident=self.att_employee.currentData()
        if ident is None:return
        def done(data,err):self.att_status.setText(err or ("Рабочий день начат." if action=="start" else "Рабочий день завершён."));self.load_attendance()
        self.api.post(f"employees/{ident}/attendance/{action}",{},done)
    def load_attendance(self):
        ident=self.att_employee.currentData()
        if ident is None:return
        path=f"attendance?employee_id={ident}&date_from={self.date_from.date().toString('yyyy-MM-dd')}&date_to={self.date_to.date().toString('yyyy-MM-dd')}"
        def done(data,err):
            if err:self.att_status.setText(err);return
            self.att_table.setRowCount(len(data))
            for n,row in enumerate(data):
                vals=[row.get("employee_name") or "—",row.get("started_at",""),row.get("ended_at") or "Идёт",f"{row['duration_seconds']/3600:.2f}" if row.get("duration_seconds") is not None else "—"]
                for c,v in enumerate(vals):self.att_table.setItem(n,c,QTableWidgetItem(str(v)))
        self.api.get(path,done)

    def report_page(self):
        w=QWidget();l=QVBoxLayout(w);title=QLabel("Отчёт по сотрудникам за предыдущий месяц");title.setStyleSheet("font-size:22px;font-weight:600");l.addWidget(title);f=QFormLayout();self.min_sub=QSpinBox();self.min_sub.setRange(0,100000);self.min_sub.setValue(3);self.min_rooms=QSpinBox();self.min_rooms.setRange(0,100000);self.min_rooms.setValue(2);self.min_hours=QDoubleSpinBox();self.min_hours.setRange(0,100000);self.min_hours.setDecimals(2);self.min_hours.setSpecialValueText("Не фильтровать");self.min_hours.setValue(0);f.addRow("Минимум подчинённых",self.min_sub);f.addRow("Минимум помещений",self.min_rooms);f.addRow("Минимум часов (0 — без порога)",self.min_hours);l.addLayout(f);self.rep_depts=MultiCheckList();self.rep_rooms=MultiCheckList();f.addRow("Подразделения (пусто — все)",self.rep_depts);f.addRow("Помещения (пусто — любой доступ)",self.rep_rooms);self.rep_status=QLabel();l.addWidget(self.rep_status);go=QPushButton("Сформировать отчёт");go.clicked.connect(self.run_report);l.addWidget(go);self.rep_table=QTableWidget(0,7);self.rep_table.setHorizontalHeaderLabels(["ФИО","Должность","Подразделение","Руководитель","Подчинённые","Доступы из списка","Часы прошлого месяца"]);self.rep_table.horizontalHeader().setStretchLastSection(True);l.addWidget(self.rep_table);return w
    def load_report_refs(self):
        self.rep_status.setText("Загрузка справочников…")
        self.api.get("references",self.fill_report_refs)
    def fill_report_refs(self,data,err):
        if err:self.rep_status.setText(err);return
        self.rep_depts.set_rows(data["departments"]);self.rep_rooms.set_rows(data["rooms"])
    def run_report(self):
        rooms=self.rep_rooms.values(); minimum=self.min_rooms.value()
        if rooms and minimum>len(rooms):self.rep_status.setText("Минимум помещений больше числа выбранных.");return
        self.rep_status.setText("Формирование отчёта…")
        payload={"room_ids":rooms,"department_ids":self.rep_depts.values(),"min_subordinates":self.min_sub.value(),"min_authorized_rooms":minimum,"min_hours_last_month":self.min_hours.value() or None}
        def done(result,err):
            if err:self.rep_status.setText(err);return
            rows=result["items"];self.rep_status.setText(f"Найдено: {result['count']}");self.rep_table.setRowCount(len(rows))
            for n,row in enumerate(rows):
                vals=[row.get("full_name"),row.get("position") or "—",row.get("department") or "—",row.get("manager_name") or "—",row.get("subordinate_count",0),row.get("selected_room_count",0),row.get("hours_last_month",0)]
                for c,v in enumerate(vals):self.rep_table.setItem(n,c,QTableWidgetItem(f"{v:.2f}" if isinstance(v,float) else str(v)))
        self.api.post("reports/employees",payload,done)


def main():
    app=QApplication(sys.argv)
    try:
        url=get_web_url()
    except ValueError as exc:
        QMessageBox.critical(None,"Настройка desktop",str(exc));raise SystemExit(2) from exc
    window=MainWindow(url.toString());window.show();sys.exit(app.exec())


if __name__ == "__main__":
    main()
