import {choices, element, request} from "./api.js";

const form = document.querySelector("#report-filters");
const status = document.querySelector("#report-status");
const retry = document.querySelector("#retry-filters");
const results = document.querySelector("#report-results");
const rows = results.querySelector("tbody");
const controls = form.querySelectorAll('fieldset, button[type="submit"]');
const hoursFormat = new Intl.NumberFormat("ru-RU", {maximumFractionDigits: 2});

async function loadFilters() {
  retry.hidden = true;
  status.textContent = "Загрузка списков…";
  try {
    const [departments, rooms] = await Promise.all([request("departments"), request("rooms")]);
    choices(form.querySelector("[data-departments]"), departments, "department_ids");
    choices(form.querySelector("[data-rooms]"), rooms, "room_ids");
    controls.forEach(control => control.disabled = false);
    status.textContent = "";
  } catch (err) {
    status.textContent = err.message;
    retry.hidden = false;
  }
}

form.addEventListener("input", () => {
  results.hidden = true;
  status.textContent = "Фильтры изменились. Сформируйте отчёт заново.";
});

form.onsubmit = async event => {
  event.preventDefault();
  const values = new FormData(form);
  const hours = values.get("min_hours_last_month");
  const filters = {
    department_ids: values.getAll("department_ids").map(Number),
    room_ids: values.getAll("room_ids").map(Number),
    min_subordinates: Number(values.get("min_subordinates")),
    min_authorized_rooms: Number(values.get("min_authorized_rooms")),
    min_hours_last_month: hours === "" ? null : Number(hours),
  };

  controls.forEach(control => control.disabled = true);
  results.hidden = true;
  rows.replaceChildren();
  status.textContent = "Формирование отчёта…";
  try {
    const result = await request("reports/employees", "POST", filters);
    for (const item of result.items) {
      const row = element("tr");
      const values = [item.full_name, item.position, item.department, item.manager_name,
        item.subordinate_count, item.selected_room_count, hoursFormat.format(item.hours_last_month)];
      for (const value of values) row.append(element("td", value ?? "—"));
      rows.append(row);
    }
    results.hidden = result.items.length === 0;
    status.textContent = result.count ? "Найдено сотрудников: " + result.count : "Сотрудники по заданным условиям не найдены.";
  } catch (err) {
    status.textContent = err.message;
  } finally {
    controls.forEach(control => control.disabled = false);
  }
};

retry.onclick = loadFilters;
loadFilters();
