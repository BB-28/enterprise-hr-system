from desktop.main import CrudPage, EntityDialog


def test_employee_form_serializes_linked_ids_and_room_access():
    references = {
        "employee_types": [{"id": 2, "name": "Специалист"}],
        "departments": [{"id": 4, "name": "Технический отдел"}],
        "rooms": [{"id": 6, "number": "301", "name": "Технический кабинет"}],
        "employees": [{"id": 7, "full_name": "Иванов Иван"}],
    }
    dialog = EntityDialog("employees", references)
    dialog.fields["last_name"].setText("Петров")
    dialog.fields["first_name"].setText("Пётр")
    dialog.fields["department_id"].setCurrentIndex(1)
    dialog.fields["room_ids"].list.item(0).setCheckState(__import__("PyQt6.QtCore", fromlist=["Qt"]).Qt.CheckState.Checked)

    payload = dialog.payload()
    assert payload["department_id"] == 4
    assert payload["first_name"] == "Пётр"
    assert dialog.fields["room_ids"].values() == [6]


def test_employee_table_shows_manager_hierarchy():
    page = CrudPage(
        api=None,
        kind="employees",
        title="Сотрудники",
        columns=[("full_name", "ФИО"), ("manager_name", "Руководитель"), ("subordinate_count", "Подчинённые"), ("subordinate_names", "Имена подчинённых")],
    )

    page.populate([
        {"id": 1, "full_name": "Иванов Иван", "manager_id": None, "manager_name": None, "subordinate_count": 1},
        {"id": 2, "full_name": "Петров Пётр", "manager_id": 1, "manager_name": "Иванов Иван", "subordinate_count": 0},
    ])

    assert page.table.item(0, 3).text() == "Петров Пётр"
    assert page.table.item(1, 1).text() == "Иванов Иван"
