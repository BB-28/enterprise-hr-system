import {choices, element, referenceLabel, request} from "./api.js";

function dialogForm(dialog, save) {
  const form = dialog.querySelector("form");
  const error = form.querySelector("[data-error]");
  const submit = form.querySelector('[type="submit"]');
  const close = form.querySelector("[data-close]");
  close.onclick = () => dialog.close();
  dialog.addEventListener("cancel", event => {
    if (submit.disabled) event.preventDefault();
  });
  form.addEventListener("input", event => {
    if (event.target.required) event.target.setCustomValidity("");
  });
  form.onsubmit = async event => {
    event.preventDefault();
    const values = new FormData(form);
    for (const field of form.querySelectorAll("[required]")) {
      if (!field.value.trim()) {
        field.setCustomValidity("Заполните это поле.");
        field.reportValidity();
        return;
      }
    }
    const controls = [...form.querySelectorAll("fieldset, button")];
    controls.forEach(control => control.disabled = true);
    error.textContent = "";
    try {
      const afterClose = await save(values);
      dialog.close();
      await afterClose();
    } catch (err) {
      error.textContent = err.message;
    } finally {
      controls.forEach(control => control.disabled = false);
    }
  };
  return {
    form,
    open() {
      error.textContent = "";
      for (const field of form.querySelectorAll("[required]")) field.setCustomValidity("");
      dialog.showModal();
    },
  };
}

function groupChildren(items, parentField) {
  const groups = new Map();
  for (const item of items) {
    const parent = item[parentField];
    if (!groups.has(parent)) groups.set(parent, []);
    groups.get(parent).push(item);
  }
  return groups;
}

function excludedRelations(items, parentField, id) {
  const excluded = new Set();
  if (id == null) return excluded;
  const groups = groupChildren(items, parentField);
  const pending = [id];
  while (pending.length) {
    const current = pending.pop();
    if (excluded.has(current)) continue;
    excluded.add(current);
    for (const child of groups.get(current) ?? []) pending.push(child.id);
  }
  return excluded;
}

function setOptions(select, items, placeholder) {
  select.replaceChildren(new Option(placeholder, ""));
  for (const item of items) select.add(new Option(referenceLabel(item), item.id));
}

function action(text, run, className = "secondary") {
  const button = element("button", text);
  button.type = "button";
  button.className = className;
  button.onclick = run;
  return button;
}

function deletionNote(resource, item) {
  if (resource === "rooms" && (item.employee_count || item.authorized_employee_count)) {
    return "\nРабочих мест в помещении: " + item.employee_count +
      ". Выдано допусков: " + item.authorized_employee_count + ". Эти связи будут удалены.";
  }
  if (resource === "employees") return "\nСвязи и записи рабочего времени сотрудника будут удалены.";
  if (resource === "departments") return "\nСвязи с сотрудниками и дочерними подразделениями будут сняты.";
  return "";
}

function setupRegistry(section) {
  const {resource, source} = section.dataset;
  const key = resource.replaceAll("-", "_");
  const list = section.querySelector("[data-list]");
  const status = section.querySelector("[data-status]");
  const add = section.querySelector("[data-add]");
  const retry = section.querySelector("[data-retry]");
  const content = section.querySelector("[data-content]");
  const title = section.querySelector("[data-editor-title]");
  const search = section.querySelector("[data-search]");
  const departmentFilter = section.querySelector("[data-department-filter]");
  const columns = [...section.querySelectorAll("th[data-field]")].map(th => th.dataset.field);
  let references = {};
  let items = [];
  let edited = null;
  let originalValues;
  let accessEmployee;

  const editor = dialogForm(section.querySelector("[data-editor]"), async values => {
    const data = {};
    for (const [name, rawValue] of values) {
      if (edited && rawValue === originalValues.get(name)) continue;
      const field = editor.form.elements.namedItem(name);
      const value = rawValue.trim();
      const numeric = field.tagName === "SELECT" || field.type === "number";
      data[name] = value === "" ? null : (numeric ? Number(value) : value);
    }
    if (Object.keys(data).length) {
      const path = edited ? resource + "/" + edited.id : resource;
      await request(path, edited ? "PATCH" : "POST", data);
    }
    const message = edited ? "Изменения сохранены." : "Запись добавлена.";
    const accessHint = resource === "employees" && !edited ? " Допуски настраиваются в карточке сотрудника." : "";
    return () => load(message + accessHint);
  });

  const accessDialog = section.querySelector("[data-access]");
  const access = accessDialog && dialogForm(accessDialog, async values => {
    await request("employees/" + accessEmployee.id + "/authorized-rooms", "PUT", {
      room_ids: values.getAll("room_ids").map(Number),
    });
    return () => load("Допуски сохранены.");
  });

  function openEditor(item = null) {
    edited = item;
    title.textContent = item ? title.dataset.editLabel : title.dataset.createLabel;
    editor.form.reset();
    for (const field of editor.form.elements) {
      if (!field.name) continue;
      const relation = field.dataset.source;
      if (relation) {
        const candidates = references[relation];
        const parentField = {manager_id: "manager_id", parent_id: "parent_id"}[field.name];
        const excluded = parentField ? excludedRelations(candidates, parentField, item?.id) : new Set();
        const options = candidates.filter(candidate => !excluded.has(candidate.id));
        setOptions(field, options, "Не указано");
      }
      field.value = item?.[field.name] ?? "";
    }
    originalValues = new FormData(editor.form);
    editor.open();
  }

  function openAccess(item) {
    accessEmployee = item;
    accessDialog.querySelector("[data-employee-name]").textContent = item.full_name;
    choices(accessDialog.querySelector("[data-room-choices]"), references.rooms, "room_ids",
      item.authorized_rooms.map(room => room.id));
    access.open();
  }

  async function remove(item) {
    const name = referenceLabel(item);
    if (!window.confirm("Удалить запись «" + name + "»?" + deletionNote(resource, item))) return;
    content.inert = true;
    add.disabled = true;
    status.textContent = "Удаление…";
    try {
      await request(resource + "/" + item.id, "DELETE");
      await load("Запись удалена.");
    } catch (err) {
      status.textContent = err.message;
      add.disabled = false;
    } finally {
      content.inert = false;
    }
  }

  function rowActions(item) {
    const controls = element("div");
    controls.className = "actions";
    if (resource === "employees") {
      controls.append(action("Карточка", () => openEmployee(item)));
    }
    controls.append(action("Редактировать", () => openEditor(item)));
    controls.append(action("Удалить", () => remove(item), "danger"));
    return controls;
  }

  function openEmployee(item) {
    const dialog = section.querySelector("[data-profile]");
    dialog.querySelector("h3").textContent = item.full_name;
    const facts = [
      ["Подразделение", item.department],
      ["Непосредственный руководитель", item.manager_name],
      ["Рабочий кабинет", item.work_room],
      ["Прямые подчинённые", items.filter(person => person.manager_id === item.id).map(referenceLabel).join(", ")],
      ["Доступные помещения", item.authorized_rooms.map(referenceLabel).join(", ")],
    ];
    const details = dialog.querySelector("dl");
    details.replaceChildren();
    for (const [label, value] of facts) details.append(element("dt", label), element("dd", value || "—"));
    dialog.querySelector("[data-edit-access]").onclick = () => {
      dialog.close();
      openAccess(item);
    };
    dialog.showModal();
  }

  function renderTree() {
    const groups = groupChildren(items, "parent_id");
    const byId = new Map(items.map(item => [item.id, item]));
    const visited = new Set();
    function addBranch(container, item) {
      if (visited.has(item.id)) return;
      visited.add(item.id);
      const branch = element("details");
      branch.open = true;
      branch.append(element("summary", item.name));
      const details = element("div");
      details.className = "department-details";
      details.append(element("p", [item.department_type, item.head_name && "Руководитель: " + item.head_name]
        .filter(Boolean).join(" · ") || "Тип и руководитель не указаны"));
      if (item.description) details.append(element("p", item.description));
      details.append(rowActions(item));
      branch.append(details);
      for (const child of groups.get(item.id) ?? []) addBranch(branch, child);
      container.append(branch);
    }
    for (const item of items.filter(item => !byId.has(item.parent_id))) addBranch(list, item);
    for (const item of items) addBranch(list, item);
    if (!items.length) list.append(element("p", "Подразделений пока нет."));
  }

  function render() {
    list.replaceChildren();
    if (resource === "departments") {
      renderTree();
      return;
    }
    const term = search?.value.trim().toLocaleLowerCase("ru") ?? "";
    const searchFields = resource === "employees" ? ["full_name", "position"] : ["number", "name"];
    const filtered = items.filter(item =>
      (!departmentFilter?.value || item.department_id === Number(departmentFilter.value)) &&
      (!term || searchFields.some(field => item[field]?.toLocaleLowerCase("ru").includes(term)))
    );
    for (const item of filtered) {
      const row = element("tr");
      for (const field of columns) row.append(element("td", item[field] ?? "—"));
      const controls = element("td");
      controls.append(rowActions(item));
      row.append(controls);
      list.append(row);
    }
    if (!filtered.length) {
      const row = element("tr");
      const cell = element("td", items.length ? "По фильтрам ничего не найдено." : "Записей пока нет.");
      cell.colSpan = columns.length + 1;
      row.append(cell);
      list.append(row);
    }
  }

  async function load(message = "") {
    add.disabled = true;
    content.hidden = true;
    retry.hidden = true;
    status.textContent = "Загрузка…";
    try {
      const data = await request(source || resource);
      references = source ? data : {};
      items = source ? data[key] : data;
      if (departmentFilter) {
        const selected = departmentFilter.value;
        setOptions(departmentFilter, references.departments, "Все подразделения");
        if (references.departments.some(item => String(item.id) === selected)) departmentFilter.value = selected;
      }
      render();
      content.hidden = false;
      add.disabled = false;
      status.textContent = message;
    } catch (err) {
      status.textContent = [message, err.message].filter(Boolean).join(" ");
      retry.hidden = false;
    }
  }

  add.onclick = () => openEditor();
  retry.onclick = () => load();
  search?.addEventListener("input", render);
  departmentFilter?.addEventListener("change", render);
  load();
}

document.querySelectorAll(".registry").forEach(setupRegistry);
