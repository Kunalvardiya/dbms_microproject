"use strict";

const $ = (selector) => document.querySelector(selector);
const all = (selector) => [...document.querySelectorAll(selector)];
const titles = {
  student_id: "Student ID", course_id: "Course ID", result_id: "Result ID",
  _id: "ID", name: "Student", title: "Course", dept: "Department", instructor_name: "Instructor",
  duration_weeks: "Weeks", enroll_date: "Enrollment date", status: "Status",
  marks: "Marks", enrolled_students: "Enrollments", average_marks: "Average marks", score_rank: "Rank",
};
let queryName = "directory";
let recordPage = 1;
let queryRequest = 0;
let tableRequest = 0;
let schemaRequest = 0;
let constraintsRequest = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "The request failed.");
  return data;
}

function notice(selector, message, failed = false) {
  const node = $(selector);
  node.textContent = message;
  node.className = failed ? "notice error" : "notice";
  node.hidden = !message;
}

function markDatabaseConnected() {
  const connection = $("#connection");
  connection.textContent = "MySQL connected";
  connection.className = "connection online";
}

function showTable(selector, {columns, rows}) {
  const container = $(selector);
  if (!rows.length) {
    container.replaceChildren(element("p", "No matching records.", "empty"));
    return;
  }

  const table = element("table");
  const header = table.createTHead().insertRow();
  for (const field of columns) {
    const cell = element("th", titles[field] || field.replaceAll("_", " "));
    cell.scope = "col";
    header.append(cell);
  }
  const body = table.createTBody();
  for (const row of rows) {
    const tr = body.insertRow();
    for (const field of columns) {
      const cell = tr.insertCell();
      if (row[field] instanceof HTMLElement) cell.append(row[field]);
      else cell.textContent = row[field] ?? "—";
    }
  }
  container.replaceChildren(table);
}

async function overview() {
  const connection = $("#connection");
  try {
    const data = await api("/api/dashboard");
    Object.entries(data.counts).forEach(([key, value]) => { $("#metric-" + key).textContent = value; });
    showTable("#recent-results", {columns: ["name", "title", "marks"], rows: data.results});
    const courses = data.courses.map((course) => {
      const row = element("div", undefined, "course-row");
      const info = element("div");
      info.append(element("strong", course.title), element("small", course.instructor_name + " · " + course.duration_weeks + " weeks"));
      row.append(info, element("span", course.enrolled_students + " enrolled", "tag"));
      return row;
    });
    $("#course-roster").replaceChildren(...(courses.length ? courses : [element("p", "No courses yet.", "empty")]));
    markDatabaseConnected();
    notice("#overview-error", "");
  } catch (error) {
    connection.textContent = "MySQL unavailable";
    connection.className = "connection offline";
    notice("#overview-error", error.message, true);
    $("#course-roster").replaceChildren(element("p", "Course data is unavailable.", "empty"));
    $("#recent-results").replaceChildren(element("p", "Exam results are unavailable.", "empty"));
  }
}

function fillSelect(selector, data, value, label, preferred = "") {
  const select = $(selector);
  const choice = select.value || preferred;
  const empty = new Option(data.length ? "Choose a record" : "No records available", "");
  empty.disabled = true;
  select.replaceChildren(empty, ...data.map((row) => new Option(label(row), value(row))));
  select.value = data.some((row) => String(value(row)) === String(choice)) ? choice : "";
}

async function loadOptions() {
  const data = await api("/api/options");
  fillSelect("#form-student [name=dept]", data.departments, (d) => d.dept_code, (d) => d.dept_code + " · " + d.department_name);
  fillSelect("#form-enrollment [name=student_id]", data.students, (s) => s.student_id, (s) => s.name + " · " + s.student_id);
  const courseTitle = (c) => c.title + " · " + c.course_id;
  fillSelect("#form-enrollment [name=course_id]", data.courses, (c) => c.course_id, courseTitle);
  fillSelect("#query-course", data.courses, (c) => c.course_id, courseTitle, data.courses[0]?.course_id);
  fillSelect("#query-student", data.students, (s) => s.student_id, (s) => s.name + " · " + s.student_id, data.students[0]?.student_id);
  const pair = (e) => e.student_id + ":" + e.course_id;
  const description = (e) => e.name + " · " + e.title + " (" + e.status + ")";
  fillSelect("#form-result [name=pair]", data.enrollments.filter((e) => !e.graded), pair, description);
  fillSelect("#form-status [name=pair]", data.enrollments, pair, description);
  fillSelect("#form-remove [name=pair]", data.enrollments.filter((e) => !e.graded), pair, description);
  const date = $("#form-enrollment [name=enroll_date]");
  if (!date.value) date.value = data.today;
}

function pickForm(name) {
  all("[data-form]").forEach((node) => node.setAttribute("aria-pressed", String(node.dataset.form === name)));
  all("form[data-operation]").forEach((form) => { form.hidden = form.dataset.operation !== name; });
  notice("#form-message", "");
}

async function submit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button");
  if (form.dataset.operation === "remove" && !window.confirm("Remove this enrollment?")) return;
  button.disabled = true;
  const fields = Object.fromEntries(new FormData(form));
  if (fields.pair) {
    [fields.student_id, fields.course_id] = fields.pair.split(":");
    delete fields.pair;
  }
  try {
    await api("/api/operations/" + form.dataset.operation, {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(fields),
    });
  } catch (error) {
    notice("#form-message", error.message, true);
    return;
  } finally {
    button.disabled = false;
  }
  form.reset();
  notice("#form-message", "Saved to MySQL.");
  try {
    await loadOptions();
  } catch {
    notice("#form-message", "Saved to MySQL. The form choices could not be refreshed.");
  }
}

async function records() {
  const current = ++tableRequest;
  $("#prev").disabled = $("#next").disabled = true;
  $("#record-table").replaceChildren(element("p", "Loading records…", "empty"));
  try {
    const output = await api("/api/tables/" + encodeURIComponent($("#table-picker").value) + "?page=" + recordPage);
    if (current !== tableRequest) return;
    showTable("#record-table", output);
    $("#page").textContent = "Page " + output.page;
    $("#prev").disabled = output.page === 1;
    $("#next").disabled = !output.has_next;
  } catch (error) {
    if (current === tableRequest) $("#record-table").replaceChildren(element("p", error.message, "empty"));
  }
}

async function schema() {
  const current = ++schemaRequest;
  const name = $("#schema-picker").value;
  $("#schema-definition").hidden = true;
  $("#schema-output").replaceChildren(element("p", "Loading table definition…", "empty"));
  try {
    const data = await api("/api/schema/" + encodeURIComponent(name));
    if (current !== schemaRequest) return;
    const rows = data.columns.map((col) => {
      const targets = data.references.filter((fk) => fk.name === col.name);
      const keys = element("span");
      if (col.primary_key) keys.append(element("span", "PK", "schema-key"));
      if (targets.length) keys.append(element("span", "FK", "schema-key"));
      return {
        Column: col.name, Type: col.data_type, Required: col.nullable === "NO" ? "Yes" : "No",
        Keys: keys.children.length ? keys : null,
        References: targets.map((fk) => fk.target_table + "." + fk.target_column).join(", ") || null,
      };
    });
    showTable("#schema-output", {columns: ["Column", "Type", "Required", "Keys", "References"], rows});
    const table = $("#schema-output");
    table.classList.add("table-wrap");
    if (name === "Enrollment") table.append(element("p", "Composite primary key: (student_id, course_id). Each column is also a separate foreign key.", "schema-info"));
    if (name === "ExamResult") table.append(element("p", "The pair (student_id, course_id) is one composite foreign key to Enrollment. The UNIQUE constraint allows one result per enrollment.", "schema-info"));
    $("#schema-ddl").textContent = data.ddl;
    $("#schema-definition").hidden = false;
  } catch (error) {
    if (current === schemaRequest) $("#schema-output").replaceChildren(element("p", error.message, "empty"));
  }
}

async function constraints() {
  const current = ++constraintsRequest;
  const name = $("#constraints-picker").value;
  const container = $("#constraints-output");
  container.replaceChildren(element("p", "Loading constraints…", "empty"));
  try {
    const data = await api("/api/constraints/" + encodeURIComponent(name));
    if (current !== constraintsRequest) return;
    markDatabaseConnected();
    showTable("#constraints-output", {
      columns: ["Type", "Name", "Columns", "Rule"],
      rows: data.constraints.map(({kind, name: label, columns, rule}) => ({
        Type: element("span", kind, "schema-key"), Name: label, Columns: columns,
        Rule: kind === "CHECK" ? element("code", rule) : rule,
      })),
    });
  } catch (error) {
    if (current === constraintsRequest) container.replaceChildren(element("p", error.message, "empty"));
  }
}

function pickQuery(name) {
  queryName = name;
  queryRequest += 1;
  const selected = all("[data-query]").find((button) => button.dataset.query === name);
  const {title, about, sql, parameter, formTarget, type} = selected.dataset;
  all("[data-query]").forEach((button) => button.setAttribute("aria-pressed", String(button === selected)));
  $("#query-title").textContent = title;
  $("#query-about").textContent = about;
  $("#query-type").textContent = type || (sql.startsWith("CALL ") ? "Procedure call" : "Normal SQL");
  $("#query-sql").textContent = sql.replaceAll("%s", "?") + ";";
  $("#query-parameters").hidden = !sql.includes("%s");
  $("#query-write").hidden = !formTarget;
  $("#open-operation").dataset.openForm = formTarget || "";
  $("#query-form").hidden = Boolean(formTarget);
  all("#query-form input, #query-form select").forEach((field) => {
    field.disabled = field.name !== parameter;
    field.closest("label").hidden = field.disabled;
  });
  $("#query-output").replaceChildren();
}

async function loadMongo() {
  const targets = ["#mongo-students", "#mongo-courses"];
  targets.forEach((selector) => $(selector).replaceChildren(element("p", "Connecting to MongoDB…", "empty")));
  notice("#mongo-error", "");
  try {
    const data = await api("/api/mongodb");
    showTable("#mongo-students", {columns: ["_id", "name", "dept"], rows: data.students});
    showTable("#mongo-courses", {columns: ["_id", "title", "enrolled"], rows: data.courses});
  } catch (error) {
    notice("#mongo-error", error.message, true);
    targets.forEach((selector) => $(selector).replaceChildren());
  }
}

async function runQuery(event) {
  event.preventDefault();
  const current = ++queryRequest;
  const field = $("#query-form input:not(:disabled), #query-form select:not(:disabled)");
  const params = new URLSearchParams(field ? {value: field.value} : {});
  $("#query-output").replaceChildren(element("p", "Running query…", "empty"));
  try {
    const output = await api("/api/queries/" + queryName + "?" + params);
    if (current === queryRequest) showTable("#query-output", output);
  } catch (error) {
    if (current === queryRequest) $("#query-output").replaceChildren(element("p", error.message, "empty"));
  }
}

async function navigate() {
  const hash = location.hash.slice(1);
  const screen = ["overview", "manage", "data", "er", "schema", "constraints", "sql", "mongo"].includes(hash) ? hash : "overview";
  all(".screen").forEach((section) => { section.hidden = section.id !== screen; });
  all("nav a").forEach((link) => {
    if (link.getAttribute("href") === "#" + screen) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  window.scrollTo(0, 0);
  if (screen === "overview") overview();
  if (screen === "data") records();
  if (screen === "schema") schema();
  if (screen === "constraints") constraints();
  if (screen === "mongo") loadMongo();
  if (screen === "sql") pickQuery(queryName);
  if (screen === "manage" || screen === "sql") {
    try {
      await loadOptions();
    } catch (error) {
      if (screen === "manage") notice("#form-message", error.message, true);
    }
  }
}

all("[data-form]").forEach((button) => button.addEventListener("click", () => pickForm(button.dataset.form)));
all("[data-open-form]").forEach((link) => link.addEventListener("click", () => pickForm(link.dataset.openForm)));
all("[data-open-query]").forEach((link) => link.addEventListener("click", () => pickQuery(link.dataset.openQuery)));
all("[data-query]").forEach((button) => button.addEventListener("click", () => pickQuery(button.dataset.query)));
all("form[data-operation]").forEach((form) => form.addEventListener("submit", submit));
$("#table-picker").addEventListener("change", () => { recordPage = 1; records(); });
$("#prev").addEventListener("click", () => { recordPage -= 1; records(); });
$("#next").addEventListener("click", () => { recordPage += 1; records(); });
$("#schema-picker").addEventListener("change", schema);
$("#constraints-picker").addEventListener("change", constraints);
$("#view-table-constraints").addEventListener("click", () => {
  $("#constraints-picker").value = $("#schema-picker").value;
});
$("#query-form").addEventListener("submit", runQuery);
window.addEventListener("hashchange", navigate);
navigate();
