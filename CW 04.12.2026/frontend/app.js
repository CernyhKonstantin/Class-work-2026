const API_BASE = "";
let state = { departments: [], teachers: [], students: [], courses: [], enrollments: [], stats: {} };

function showToast(message, type = "success") {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.className = `toast ${type}`;
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => { toast.className = "toast hidden"; }, 4000);
}

async function apiFetch(url, options = {}) {
  const res = await fetch(`${API_BASE}${url}`, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) {
    let errMsg = `Fehler (${res.status})`;
    try {
      const data = await res.json();
      if (data.detail) errMsg = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch (_) {}
    throw new Error(errMsg);
  }
  if (res.status === 204) return null;
  return res.json();
}

function escapeHtml(val) {
  if (val === null || val === undefined) return "";
  return String(val).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
}

const tabTitles = {
  dashboard: ["Dashboard", "Übersicht über Studierende, Kurse, Fachbereiche und Leistungen"],
  students: ["Studierende", "Studierende verwalten, suchen und bearbeiten"],
  teachers: ["Dozierende", "Dozierende und Fachbereichs-Zuordnungen verwalten"],
  departments: ["Fachbereiche", "Universitäts-Fachbereiche und Gebäude verwalten"],
  courses: ["Kurse", "Kurse anlegen, filtern und Dozierenden zuweisen"],
  enrollments: ["Einschreibungen & Noten", "Studierende einschreiben, Noten vergeben und Kursstatus aktualisieren"]
};

document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.tab;
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${tab}`).classList.add("active");
    document.getElementById("pageTitle").textContent = tabTitles[tab][0];
    document.getElementById("pageSubtitle").textContent = tabTitles[tab][1];
  });
});

async function loadAllData() {
  try {
    const [stats, departments, teachers, students, courses, enrollments] = await Promise.all([
      apiFetch("/stats/"), apiFetch("/departments/"), apiFetch("/teachers/"),
      apiFetch("/students/"), apiFetch("/courses/"), apiFetch("/enrollments/")
    ]);
    state = { stats, departments, teachers, students, courses, enrollments };
    renderAll();
  } catch (err) { showToast(err.message, "error"); }
}

function renderAll() {
  renderStats(); populateSelects(); renderStudents(); renderTeachers(); renderDepartments(); renderCourses(); renderEnrollments();
}

function renderStats() {
  const s = state.stats;
  const items = [
    ["Studierende", s.students ?? 0], ["Dozierende", s.teachers ?? 0], ["Fachbereiche", s.departments ?? 0],
    ["Kurse", s.courses ?? 0], ["Einschreibungen", s.enrollments ?? 0], ["Abgeschlossen", s.completed_enrollments ?? 0],
    ["Ø Note (Gesamt)", s.overall_average_grade !== null && s.overall_average_grade !== undefined ? s.overall_average_grade : "—"]
  ];
  document.getElementById("statsGrid").innerHTML = items.map(([label, val]) =>
    `<div class="stat-card"><div class="label">${label}</div><div class="value">${val}</div></div>`
  ).join("");
}

function populateSelects() {
  const deptOptions = state.departments.map((d) => `<option value="${d.id}">${escapeHtml(d.name)} (${escapeHtml(d.building)})</option>`).join("");
  document.getElementById("teacherDeptId").innerHTML = `<option value="">-- Fachbereich (optional) --</option>${deptOptions}`;
  document.getElementById("courseDeptId").innerHTML = `<option value="">-- Fachbereich wählen * --</option>${deptOptions}`;
  document.getElementById("courseDeptFilter").innerHTML = `<option value="">Alle Fachbereiche</option>${deptOptions}`;

  const teacherOptions = state.teachers.map((t) => `<option value="${t.id}">${escapeHtml(t.first_name)} ${escapeHtml(t.last_name)}</option>`).join("");
  document.getElementById("courseTeacherId").innerHTML = `<option value="">-- Dozierende/r (optional) --</option>${teacherOptions}`;

  const studentOptions = state.students.map((s) => `<option value="${s.id}">#${s.id} – ${escapeHtml(s.first_name)} ${escapeHtml(s.last_name)}</option>`).join("");
  document.getElementById("enrollStudentId").innerHTML = `<option value="">-- Studierende/n wählen * --</option>${studentOptions}`;
  document.getElementById("perfStudentSelect").innerHTML = `<option value="">-- Studierende/n auswählen --</option>${studentOptions}`;

  const courseOptions = state.courses.map((c) => `<option value="${c.id}">#${c.id} – ${escapeHtml(c.name)} (${c.credits} CP)</option>`).join("");
  document.getElementById("enrollCourseId").innerHTML = `<option value="">-- Kurs wählen * --</option>${courseOptions}`;
}

document.getElementById("loadPerfBtn").addEventListener("click", async () => {
  const id = document.getElementById("perfStudentSelect").value;
  if (!id) return showToast("Bitte zuerst einen Studierenden auswählen.", "error");
  try {
    const p = await apiFetch(`/students/${id}/performance`);
    const rows = p.courses.length
      ? p.courses.map((c) => `<li><strong>${escapeHtml(c.course_name)}</strong> (${c.credits} CP) — Status: <strong>${escapeHtml(c.status)}</strong>, Note: <strong>${c.grade ?? "offen"}</strong></li>`).join("")
      : "<li>Keine Kurse eingeschrieben.</li>";
    document.getElementById("performanceBox").innerHTML = `
      <div class="perf-metrics">
        <div class="perf-metric"><div class="muted">Erworbene Credits</div><strong>${p.total_credits_earned}</strong></div>
        <div class="perf-metric"><div class="muted">Durchschnittsnote</div><strong>${p.average_grade ?? "—"}</strong></div>
        <div class="perf-metric"><div class="muted">Kurse (Abg. / Aktiv)</div><strong>${p.completed_courses} / ${p.in_progress_courses}</strong></div>
      </div><ul class="info-list">${rows}</ul>`;
  } catch (err) { showToast(err.message, "error"); }
});

function renderStudents() {
  const q = document.getElementById("studentSearch").value.trim().toLowerCase();
  const list = state.students.filter((s) => !q || s.first_name.toLowerCase().includes(q) || s.last_name.toLowerCase().includes(q) || s.email.toLowerCase().includes(q));
  document.getElementById("studentsTableBody").innerHTML = list.map((s) => `
    <tr>
      <td>${s.id}</td><td>${escapeHtml(s.first_name)} ${escapeHtml(s.last_name)}</td><td>${escapeHtml(s.email)}</td>
      <td>${escapeHtml(s.date_of_birth)}</td><td>${escapeHtml(s.enrollment_date)}</td>
      <td class="row-gap">
        <button class="btn btn-outline btn-sm" onclick="editStudent(${s.id})">Bearbeiten</button>
        <button class="btn btn-danger btn-sm" onclick="deleteStudent(${s.id})">Löschen</button>
      </td>
    </tr>`).join("") || `<tr><td colspan="6" class="muted">Keine Studierenden gefunden.</td></tr>`;
}
document.getElementById("studentSearch").addEventListener("input", renderStudents);

document.getElementById("studentForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("studentId").value;
  const payload = {
    first_name: document.getElementById("studentFirstName").value.trim(),
    last_name: document.getElementById("studentLastName").value.trim(),
    email: document.getElementById("studentEmail").value.trim(),
    date_of_birth: document.getElementById("studentDob").value
  };
  const enrollDate = document.getElementById("studentEnrollDate").value;
  if (enrollDate) payload.enrollment_date = enrollDate;
  try {
    if (id) { await apiFetch(`/students/${id}`, { method: "PUT", body: JSON.stringify(payload) }); showToast("Studierender aktualisiert."); }
    else { await apiFetch("/students/", { method: "POST", body: JSON.stringify(payload) }); showToast("Studierender angelegt."); }
    resetStudentForm(); await loadAllData();
  } catch (err) { showToast(err.message, "error"); }
});

window.editStudent = (id) => {
  const s = state.students.find((x) => x.id === id); if (!s) return;
  document.getElementById("studentId").value = s.id;
  document.getElementById("studentFirstName").value = s.first_name;
  document.getElementById("studentLastName").value = s.last_name;
  document.getElementById("studentEmail").value = s.email;
  document.getElementById("studentDob").value = s.date_of_birth;
  document.getElementById("studentEnrollDate").value = s.enrollment_date || "";
  document.getElementById("studentFormTitle").textContent = `Studierenden #${s.id} bearbeiten`;
  document.getElementById("cancelStudentEdit").classList.remove("hidden");
};
function resetStudentForm() {
  document.getElementById("studentForm").reset(); document.getElementById("studentId").value = "";
  document.getElementById("studentFormTitle").textContent = "Neuen Studierenden anlegen";
  document.getElementById("cancelStudentEdit").classList.add("hidden");
}
document.getElementById("cancelStudentEdit").addEventListener("click", resetStudentForm);
window.deleteStudent = async (id) => {
  if (!confirm(`Studierenden #${id} wirklich löschen?`)) return;
  try { await apiFetch(`/students/${id}`, { method: "DELETE" }); showToast("Studierender gelöscht."); await loadAllData(); }
  catch (err) { showToast(err.message, "error"); }
};

function renderTeachers() {
  const q = document.getElementById("teacherSearch").value.trim().toLowerCase();
  const deptMap = Object.fromEntries(state.departments.map((d) => [d.id, d.name]));
  const list = state.teachers.filter((t) => !q || t.first_name.toLowerCase().includes(q) || t.last_name.toLowerCase().includes(q) || t.specialization.toLowerCase().includes(q));
  document.getElementById("teachersTableBody").innerHTML = list.map((t) => `
    <tr>
      <td>${t.id}</td><td>${escapeHtml(t.first_name)} ${escapeHtml(t.last_name)}</td><td>${escapeHtml(t.email)}</td>
      <td>${escapeHtml(t.specialization)}</td><td>${t.experience} Jahre</td>
      <td>${t.department_id ? escapeHtml(deptMap[t.department_id] || `#${t.department_id}`) : "—"}</td>
      <td class="row-gap">
        <button class="btn btn-outline btn-sm" onclick="editTeacher(${t.id})">Bearbeiten</button>
        <button class="btn btn-danger btn-sm" onclick="deleteTeacher(${t.id})">Löschen</button>
      </td>
    </tr>`).join("") || `<tr><td colspan="7" class="muted">Keine Dozierenden gefunden.</td></tr>`;
}
document.getElementById("teacherSearch").addEventListener("input", renderTeachers);

document.getElementById("teacherForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("teacherId").value;
  const deptVal = document.getElementById("teacherDeptId").value;
  const payload = {
    first_name: document.getElementById("teacherFirstName").value.trim(),
    last_name: document.getElementById("teacherLastName").value.trim(),
    email: document.getElementById("teacherEmail").value.trim(),
    specialization: document.getElementById("teacherSpec").value.trim(),
    experience: parseInt(document.getElementById("teacherExp").value, 10),
    department_id: deptVal ? parseInt(deptVal, 10) : null
  };
  try {
    if (id) { await apiFetch(`/teachers/${id}`, { method: "PUT", body: JSON.stringify(payload) }); showToast("Dozierende/r aktualisiert."); }
    else { await apiFetch("/teachers/", { method: "POST", body: JSON.stringify(payload) }); showToast("Dozierende/r angelegt."); }
    resetTeacherForm(); await loadAllData();
  } catch (err) { showToast(err.message, "error"); }
});

window.editTeacher = (id) => {
  const t = state.teachers.find((x) => x.id === id); if (!t) return;
  document.getElementById("teacherId").value = t.id;
  document.getElementById("teacherFirstName").value = t.first_name;
  document.getElementById("teacherLastName").value = t.last_name;
  document.getElementById("teacherEmail").value = t.email;
  document.getElementById("teacherSpec").value = t.specialization;
  document.getElementById("teacherExp").value = t.experience;
  document.getElementById("teacherDeptId").value = t.department_id ?? "";
  document.getElementById("teacherFormTitle").textContent = `Dozierende/n #${t.id} bearbeiten`;
  document.getElementById("cancelTeacherEdit").classList.remove("hidden");
};
function resetTeacherForm() {
  document.getElementById("teacherForm").reset(); document.getElementById("teacherId").value = "";
  document.getElementById("teacherFormTitle").textContent = "Neuen Dozierenden anlegen";
  document.getElementById("cancelTeacherEdit").classList.add("hidden");
}
document.getElementById("cancelTeacherEdit").addEventListener("click", resetTeacherForm);
window.deleteTeacher = async (id) => {
  if (!confirm(`Dozierende/n #${id} wirklich löschen?`)) return;
  try { await apiFetch(`/teachers/${id}`, { method: "DELETE" }); showToast("Dozierende/r gelöscht."); await loadAllData(); }
  catch (err) { showToast(err.message, "error"); }
};

function renderDepartments() {
  document.getElementById("departmentsTableBody").innerHTML = state.departments.map((d) => `
    <tr>
      <td>${d.id}</td><td>${escapeHtml(d.name)}</td><td>${escapeHtml(d.building)}</td><td>${escapeHtml(d.description || "—")}</td>
      <td class="row-gap">
        <button class="btn btn-outline btn-sm" onclick="editDept(${d.id})">Bearbeiten</button>
        <button class="btn btn-danger btn-sm" onclick="deleteDept(${d.id})">Löschen</button>
      </td>
    </tr>`).join("") || `<tr><td colspan="5" class="muted">Keine Fachbereiche vorhanden.</td></tr>`;
}

document.getElementById("deptForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("deptId").value;
  const payload = {
    name: document.getElementById("deptName").value.trim(),
    building: document.getElementById("deptBuilding").value.trim(),
    description: document.getElementById("deptDesc").value.trim() || null
  };
  try {
    if (id) { await apiFetch(`/departments/${id}`, { method: "PUT", body: JSON.stringify(payload) }); showToast("Fachbereich aktualisiert."); }
    else { await apiFetch("/departments/", { method: "POST", body: JSON.stringify(payload) }); showToast("Fachbereich angelegt."); }
    resetDeptForm(); await loadAllData();
  } catch (err) { showToast(err.message, "error"); }
});

window.editDept = (id) => {
  const d = state.departments.find((x) => x.id === id); if (!d) return;
  document.getElementById("deptId").value = d.id;
  document.getElementById("deptName").value = d.name;
  document.getElementById("deptBuilding").value = d.building;
  document.getElementById("deptDesc").value = d.description || "";
  document.getElementById("deptFormTitle").textContent = `Fachbereich #${d.id} bearbeiten`;
  document.getElementById("cancelDeptEdit").classList.remove("hidden");
};
function resetDeptForm() {
  document.getElementById("deptForm").reset(); document.getElementById("deptId").value = "";
  document.getElementById("deptFormTitle").textContent = "Neuen Fachbereich anlegen";
  document.getElementById("cancelDeptEdit").classList.add("hidden");
}
document.getElementById("cancelDeptEdit").addEventListener("click", resetDeptForm);
window.deleteDept = async (id) => {
  if (!confirm(`Fachbereich #${id} wirklich löschen? Zugehörige Kurse werden ebenfalls entfernt.`)) return;
  try { await apiFetch(`/departments/${id}`, { method: "DELETE" }); showToast("Fachbereich gelöscht."); await loadAllData(); }
  catch (err) { showToast(err.message, "error"); }
};

function renderCourses() {
  const deptFilter = document.getElementById("courseDeptFilter").value;
  const q = document.getElementById("courseSearch").value.trim().toLowerCase();
  const deptMap = Object.fromEntries(state.departments.map((d) => [d.id, d.name]));
  const teacherMap = Object.fromEntries(state.teachers.map((t) => [t.id, `${t.first_name} ${t.last_name}`]));
  const list = state.courses.filter((c) => (!deptFilter || String(c.department_id) === deptFilter) && (!q || c.name.toLowerCase().includes(q)));
  document.getElementById("coursesTableBody").innerHTML = list.map((c) => `
    <tr>
      <td>${c.id}</td><td>${escapeHtml(c.name)}</td><td>${c.credits}</td>
      <td>${escapeHtml(deptMap[c.department_id] || `#${c.department_id}`)}</td>
      <td>${c.teacher_id ? escapeHtml(teacherMap[c.teacher_id] || `#${c.teacher_id}`) : "—"}</td>
      <td>${escapeHtml(c.description || "—")}</td>
      <td class="row-gap">
        <button class="btn btn-outline btn-sm" onclick="editCourse(${c.id})">Bearbeiten</button>
        <button class="btn btn-danger btn-sm" onclick="deleteCourse(${c.id})">Löschen</button>
      </td>
    </tr>`).join("") || `<tr><td colspan="7" class="muted">Keine Kurse gefunden.</td></tr>`;
}
document.getElementById("courseDeptFilter").addEventListener("change", renderCourses);
document.getElementById("courseSearch").addEventListener("input", renderCourses);

document.getElementById("courseForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("courseId").value;
  const teacherVal = document.getElementById("courseTeacherId").value;
  const payload = {
    name: document.getElementById("courseName").value.trim(),
    credits: parseInt(document.getElementById("courseCredits").value, 10),
    department_id: parseInt(document.getElementById("courseDeptId").value, 10),
    teacher_id: teacherVal ? parseInt(teacherVal, 10) : null,
    description: document.getElementById("courseDesc").value.trim() || null
  };
  try {
    if (id) { await apiFetch(`/courses/${id}`, { method: "PUT", body: JSON.stringify(payload) }); showToast("Kurs aktualisiert."); }
    else { await apiFetch("/courses/", { method: "POST", body: JSON.stringify(payload) }); showToast("Kurs angelegt."); }
    resetCourseForm(); await loadAllData();
  } catch (err) { showToast(err.message, "error"); }
});

window.editCourse = (id) => {
  const c = state.courses.find((x) => x.id === id); if (!c) return;
  document.getElementById("courseId").value = c.id;
  document.getElementById("courseName").value = c.name;
  document.getElementById("courseCredits").value = c.credits;
  document.getElementById("courseDeptId").value = c.department_id;
  document.getElementById("courseTeacherId").value = c.teacher_id ?? "";
  document.getElementById("courseDesc").value = c.description || "";
  document.getElementById("courseFormTitle").textContent = `Kurs #${c.id} bearbeiten`;
  document.getElementById("cancelCourseEdit").classList.remove("hidden");
};
function resetCourseForm() {
  document.getElementById("courseForm").reset(); document.getElementById("courseId").value = "";
  document.getElementById("courseFormTitle").textContent = "Neuen Kurs anlegen";
  document.getElementById("cancelCourseEdit").classList.add("hidden");
}
document.getElementById("cancelCourseEdit").addEventListener("click", resetCourseForm);
window.deleteCourse = async (id) => {
  if (!confirm(`Kurs #${id} wirklich löschen?`)) return;
  try { await apiFetch(`/courses/${id}`, { method: "DELETE" }); showToast("Kurs gelöscht."); await loadAllData(); }
  catch (err) { showToast(err.message, "error"); }
};

function statusBadge(status) {
  if (status === "Completed") return `<span class="badge badge-completed">Completed</span>`;
  if (status === "Failed") return `<span class="badge badge-failed">Failed</span>`;
  return `<span class="badge badge-progress">In Progress</span>`;
}

function renderEnrollments() {
  const studentMap = Object.fromEntries(state.students.map((s) => [s.id, `${s.first_name} ${s.last_name}`]));
  const courseMap = Object.fromEntries(state.courses.map((c) => [c.id, c.name]));
  document.getElementById("enrollmentsTableBody").innerHTML = state.enrollments.map((e) => `
    <tr>
      <td>${e.id}</td><td>${escapeHtml(studentMap[e.student_id] || `#${e.student_id}`)}</td>
      <td>${escapeHtml(courseMap[e.course_id] || `#${e.course_id}`)}</td><td>${escapeHtml(e.enrollment_date)}</td>
      <td>
        <div class="row-gap">
          <input type="number" step="0.1" min="0" max="100" id="grade-input-${e.id}" class="input input-xs" value="${e.grade ?? ""}" placeholder="—" />
          <button class="btn btn-outline btn-sm" onclick="saveGrade(${e.id})">Note</button>
        </div>
      </td>
      <td>
        <div class="row-gap">
          ${statusBadge(e.status)}
          <select id="status-select-${e.id}" class="input input-xs" style="width:125px" onchange="saveStatus(${e.id}, this.value)">
            <option value="In Progress" ${e.status === "In Progress" ? "selected" : ""}>In Progress</option>
            <option value="Completed" ${e.status === "Completed" ? "selected" : ""}>Completed</option>
            <option value="Failed" ${e.status === "Failed" ? "selected" : ""}>Failed</option>
          </select>
        </div>
      </td>
      <td><button class="btn btn-danger btn-sm" onclick="deleteEnrollment(${e.id})">Löschen</button></td>
    </tr>`).join("") || `<tr><td colspan="7" class="muted">Keine Einschreibungen vorhanden.</td></tr>`;
}

document.getElementById("enrollmentForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const gradeVal = document.getElementById("enrollGrade").value;
  const payload = {
    student_id: parseInt(document.getElementById("enrollStudentId").value, 10),
    course_id: parseInt(document.getElementById("enrollCourseId").value, 10),
    grade: gradeVal !== "" ? parseFloat(gradeVal) : null,
    status: document.getElementById("enrollStatus").value
  };
  try {
    await apiFetch("/enrollments/", { method: "POST", body: JSON.stringify(payload) });
    document.getElementById("enrollmentForm").reset(); showToast("Studierender erfolgreich eingeschrieben."); await loadAllData();
  } catch (err) { showToast(err.message, "error"); }
});

window.saveGrade = async (id) => {
  const val = document.getElementById(`grade-input-${id}`).value;
  if (val === "") return showToast("Bitte eine Note zwischen 0 und 100 eingeben.", "error");
  try { await apiFetch(`/enrollments/${id}/grade`, { method: "PATCH", body: JSON.stringify({ grade: parseFloat(val) }) }); showToast("Note gespeichert."); await loadAllData(); }
  catch (err) { showToast(err.message, "error"); }
};

window.saveStatus = async (id, status) => {
  try { await apiFetch(`/enrollments/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) }); showToast("Status aktualisiert."); await loadAllData(); }
  catch (err) { showToast(err.message, "error"); }
};

window.deleteEnrollment = async (id) => {
  if (!confirm(`Einschreibung #${id} wirklich löschen?`)) return;
  try { await apiFetch(`/enrollments/${id}`, { method: "DELETE" }); showToast("Einschreibung gelöscht."); await loadAllData(); }
  catch (err) { showToast(err.message, "error"); }
};

document.getElementById("seedBtn").addEventListener("click", async () => {
  try { const res = await apiFetch("/seed/", { method: "POST" }); showToast(res.message); await loadAllData(); }
  catch (err) { showToast(err.message, "error"); }
});

document.getElementById("refreshBtn").addEventListener("click", () => { loadAllData(); showToast("Daten aktualisiert."); });

loadAllData();
