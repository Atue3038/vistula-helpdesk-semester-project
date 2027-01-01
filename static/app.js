"use strict";
const $ = id => document.getElementById(id);
let tickets = [], editing = null;

async function request(path, options = {}) {
  const response = await fetch(path, { ...options, headers: { "Content-Type": "application/json", ...options.headers } });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : "Invalid input or request failed.");
  }
  return response.status === 204 ? null : response.json();
}
function textElement(tag, value, className = "") {
  const el = document.createElement(tag);
  el.textContent = value;
  el.className = className;
  return el;
}
function notice(message = "", error = false) {
  $("notice").textContent = message;
  $("notice").className = error ? "error" : "";
}
function pill(value) {
  return textElement("span", value, "pill " + value.toLowerCase().replaceAll(" ", "-"));
}
function render() {
  const query = $("search").value.trim().toLowerCase();
  const status = $("filter").value;
  $("total").textContent = tickets.length;
  for (const [label, id] of [["Open", "open"], ["In progress", "progress"], ["Resolved", "resolved"]]) {
    $(id).textContent = tickets.filter(t => t.status === label).length;
  }
  const visible = tickets.filter(t =>
    (!status || t.status === status) &&
    (!query || (t.title + " " + t.description).toLowerCase().includes(query)));
  const tbody = $("tickets");
  tbody.replaceChildren();
  $("empty").hidden = visible.length !== 0;
  for (const t of visible) {
    const tr = document.createElement("tr");
    const detail = document.createElement("td");
    detail.append(textElement("span", t.title, "ticket-title"),
      textElement("p", t.description, "ticket-description"),
      textElement("span", "#" + t.id + " · " + t.created_at.slice(0, 10), "ticket-id"));
    const category = textElement("td", t.category);
    const priority = document.createElement("td"); priority.append(pill(t.priority));
    const state = document.createElement("td"); state.append(pill(t.status));
    const actions = document.createElement("td");
    const buttons = document.createElement("div"); buttons.className = "actions";
    const edit = textElement("button", "Edit", "secondary"); edit.type = "button";
    edit.setAttribute("aria-label", "Edit ticket " + t.id);
    edit.addEventListener("click", () => openForm(t));
    const remove = textElement("button", "Delete", "danger"); remove.type = "button";
    remove.setAttribute("aria-label", "Delete ticket " + t.id);
    remove.addEventListener("click", async () => {
      if (!confirm("Delete ticket #" + t.id + "?")) return;
      remove.disabled = true;
      try { await request("/api/tickets/" + t.id, { method: "DELETE" }); await load("Ticket deleted."); }
      catch (e) { notice(e.message, true); remove.disabled = false; }
    });
    buttons.append(edit, remove); actions.append(buttons);
    tr.append(detail, category, priority, state, actions); tbody.append(tr);
  }
}
async function load(message = "") {
  try { tickets = await request("/api/tickets"); render(); notice(message); }
  catch (e) { notice("Could not load tickets: " + e.message, true); }
}
function openForm(ticket = null) {
  editing = ticket ? ticket.id : null;
  $("form").reset();
  $("formTitle").textContent = ticket ? "Edit ticket #" + ticket.id : "New ticket";
  $("formError").textContent = "";
  if (ticket) for (const field of ["title", "description", "category", "priority", "status"]) {
    $("form").elements[field].value = ticket[field];
  }
  $("dialog").showModal();
}
$("new").addEventListener("click", () => openForm());
$("cancel").addEventListener("click", () => $("dialog").close());
$("search").addEventListener("input", render);
$("filter").addEventListener("change", render);
$("form").addEventListener("submit", async event => {
  event.preventDefault();
  $("save").disabled = true;
  $("formError").textContent = "";
  const data = Object.fromEntries(new FormData($("form")));
  const isEdit = editing !== null;
  try {
    await request("/api/tickets" + (isEdit ? "/" + editing : ""), {
      method: isEdit ? "PUT" : "POST", body: JSON.stringify(data)
    });
    $("dialog").close();
    await load(isEdit ? "Ticket updated." : "Ticket created.");
  } catch (e) { $("formError").textContent = e.message; }
  finally { $("save").disabled = false; }
});
load();
