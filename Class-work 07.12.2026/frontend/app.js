const API_BASE = "http://localhost:8000";
let accessToken = null;

const outputEl = document.getElementById("output");
const authStatusEl = document.getElementById("authStatus");
const courseListEl = document.getElementById("courseList");

function logOutput(data) {
  outputEl.textContent = typeof data === "string" ? data : JSON.stringify(data, null, 2);
}

document.getElementById("loginBtn").addEventListener("click", async () => {
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  const mfa_code = document.getElementById("mfaCode").value || null;

  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, mfa_code }),
  });
  const data = await res.json();
  if (res.ok) {
    accessToken = data.access_token;
    authStatusEl.textContent = `Authenticated as ${data.full_name} (role: ${data.role})`;
  } else {
    authStatusEl.textContent = `Login failed: ${data.detail}`;
  }
  logOutput(data);
});

document.getElementById("loadCoursesBtn").addEventListener("click", async () => {
  const res = await fetch(`${API_BASE}/courses`, {
    headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
  });
  const data = await res.json();
  courseListEl.innerHTML = "";
  if (res.ok && Array.isArray(data.courses)) {
    for (const c of data.courses) {
      const li = document.createElement("li");
      li.textContent = `${c.title} — ${c.description} (Instructor: ${c.instructor})`;
      courseListEl.appendChild(li);
    }
  }
  logOutput(data);
});

document.getElementById("presignBtn").addEventListener("click", async () => {
  const filename = document.getElementById("fileName").value;
  const res = await fetch(`${API_BASE}/storage/presign-upload`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    },
    body: JSON.stringify({ filename, content_type: "application/pdf", folder: "submissions" }),
  });
  const data = await res.json();
  logOutput(data);
});
