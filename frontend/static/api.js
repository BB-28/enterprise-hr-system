export async function request(path, method = "GET", data) {
  let response;
  try {
    response = await fetch("/api/v1/" + path, {
      method,
      headers: data === undefined ? undefined : {"Content-Type": "application/json"},
      body: data === undefined ? undefined : JSON.stringify(data),
    });
  } catch {
    throw new Error("Не удалось связаться с сервером. Проверьте подключение и повторите попытку.");
  }

  if (response.status === 204) return;
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    if (typeof result?.detail === "string") throw new Error(result.detail);
    if (Array.isArray(result?.detail)) throw new Error("Проверьте значения в полях формы.");
    throw new Error("Ошибка сервера (" + response.status + "). Повторите попытку.");
  }
  if (result === null) throw new Error("Сервер вернул некорректный ответ.");
  return result;
}

export function element(tag, value) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  return node;
}

export function referenceLabel(item) {
  if (item.number != null) return item.number + " — " + item.name;
  return item.full_name ?? item.name;
}

export function choices(container, items, name, selected = []) {
  container.replaceChildren();
  if (!items.length) {
    container.append(element("span", "Список пуст"));
    return;
  }
  for (const item of items) {
    const label = element("label");
    const input = element("input");
    input.type = "checkbox";
    input.name = name;
    input.value = item.id;
    input.checked = selected.includes(item.id);
    label.append(input, element("span", referenceLabel(item)));
    container.append(label);
  }
}
