const API_BASE = "https://smart-job-tracker-2-cv8u.onrender.com/api";

const authSection = document.querySelector("#authSection");
const dashboardSection = document.querySelector("#dashboardSection");
const authMessage = document.querySelector("#authMessage");
const userName = document.querySelector("#userName");

const loginTab = document.querySelector("#loginTab");
const registerTab = document.querySelector("#registerTab");
const loginForm = document.querySelector("#loginForm");
const registerForm = document.querySelector("#registerForm");

const jobForm = document.querySelector("#jobForm");
const jobFormTitle = document.querySelector("#jobFormTitle");
const jobIdInput = document.querySelector("#jobId");
const companyInput = document.querySelector("#company");
const roleInput = document.querySelector("#role");
const dateInput = document.querySelector("#date");
const statusInput = document.querySelector("#status");
const cancelEditButton = document.querySelector("#cancelEditButton");
const jobsTableBody = document.querySelector("#jobsTableBody");
const emptyState = document.querySelector("#emptyState");
const searchInput = document.querySelector("#searchInput");
const statusFilter = document.querySelector("#statusFilter");
const feedbackResult = document.querySelector("#feedbackResult");

let jobs = [];

// All frontend API calls go through this helper so credentials and errors are handled once.
async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const isCsv = response.headers.get("content-type")?.includes("text/csv");
  const data = isCsv ? await response.text() : await response.json();

  if (!response.ok) {
    throw new Error(data.error || "Something went wrong.");
  }

  return data;
}

function showAuthMessage(message) {
  authMessage.textContent = message;
}

function showLoginForm() {
  loginTab.classList.add("active");
  registerTab.classList.remove("active");
  loginForm.classList.remove("hidden");
  registerForm.classList.add("hidden");
  showAuthMessage("");
}

function showRegisterForm() {
  registerTab.classList.add("active");
  loginTab.classList.remove("active");
  registerForm.classList.remove("hidden");
  loginForm.classList.add("hidden");
  showAuthMessage("");
}

function showDashboard(user) {
  userName.textContent = user ? `Hi, ${user.name}` : "";
  authSection.classList.add("hidden");
  dashboardSection.classList.remove("hidden");
}

function showAuth() {
  dashboardSection.classList.add("hidden");
  authSection.classList.remove("hidden");
}

function resetJobForm() {
  jobForm.reset();
  jobIdInput.value = "";
  jobFormTitle.textContent = "Add Application";
  cancelEditButton.classList.add("hidden");
}

function renderJobs() {
  jobsTableBody.innerHTML = "";
  emptyState.classList.toggle("hidden", jobs.length > 0);

  jobs.forEach((job) => {
    // Use textContent for user-entered values so they are displayed safely.
    const row = document.createElement("tr");
    const companyCell = document.createElement("td");
    const roleCell = document.createElement("td");
    const dateCell = document.createElement("td");
    const statusCell = document.createElement("td");
    const actionsCell = document.createElement("td");
    const statusPill = document.createElement("span");
    const actions = document.createElement("div");
    const editButton = document.createElement("button");
    const deleteButton = document.createElement("button");

    companyCell.textContent = job.company;
    roleCell.textContent = job.role;
    dateCell.textContent = job.date;
    statusPill.textContent = job.status;
    statusPill.className = "status-pill";

    actions.className = "row-actions";
    editButton.className = "secondary-button";
    editButton.type = "button";
    editButton.dataset.action = "edit";
    editButton.dataset.id = job.id;
    editButton.textContent = "Edit";

    deleteButton.className = "danger-button";
    deleteButton.type = "button";
    deleteButton.dataset.action = "delete";
    deleteButton.dataset.id = job.id;
    deleteButton.textContent = "Delete";

    statusCell.appendChild(statusPill);
    actions.append(editButton, deleteButton);
    actionsCell.appendChild(actions);
    row.append(companyCell, roleCell, dateCell, statusCell, actionsCell);
    jobsTableBody.appendChild(row);
  });
}

function updateStats(stats) {
  document.querySelector("#totalApplications").textContent = stats.total;
  document.querySelector("#appliedCount").textContent = stats.counts.Applied || 0;
  document.querySelector("#interviewCount").textContent = stats.counts.Interview || 0;
  document.querySelector("#selectedCount").textContent = stats.counts.Selected || 0;
  document.querySelector("#rejectedCount").textContent = stats.counts.Rejected || 0;
}

function appendFeedbackLine(label, value) {
  const paragraph = document.createElement("p");
  const strong = document.createElement("strong");
  strong.textContent = `${label}: `;
  paragraph.append(strong, value);
  feedbackResult.appendChild(paragraph);
}

async function loadDashboard() {
  // Search and filter values are sent as query parameters to the Flask API.
  const params = new URLSearchParams();
  if (searchInput.value.trim()) params.append("search", searchInput.value.trim());
  if (statusFilter.value) params.append("status", statusFilter.value);

  const jobData = await apiRequest(`/jobs?${params.toString()}`);
  const stats = await apiRequest("/dashboard");
  jobs = jobData.jobs;
  renderJobs();
  updateStats(stats);
}

async function checkSession() {
  const data = await apiRequest("/auth/me");
  if (data.user) {
    showDashboard(data.user);
    await loadDashboard();
  } else {
    showAuth();
  }
}

loginTab.addEventListener("click", showLoginForm);
registerTab.addEventListener("click", showRegisterForm);

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const data = await apiRequest("/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: document.querySelector("#loginEmail").value,
        password: document.querySelector("#loginPassword").value,
      }),
    });
    showDashboard(data.user);
    await loadDashboard();
  } catch (error) {
    showAuthMessage(error.message);
  }
});

registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const data = await apiRequest("/auth/register", {
      method: "POST",
      body: JSON.stringify({
        name: document.querySelector("#registerName").value,
        email: document.querySelector("#registerEmail").value,
        password: document.querySelector("#registerPassword").value,
      }),
    });
    showDashboard(data.user);
    await loadDashboard();
  } catch (error) {
    showAuthMessage(error.message);
  }
});

document.querySelector("#logoutButton").addEventListener("click", async () => {
  await apiRequest("/auth/logout", { method: "POST" });
  showAuth();
});

jobForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  // The same form is used for adding and editing. A hidden id means edit mode.
  const payload = {
    company: companyInput.value,
    role: roleInput.value,
    date: dateInput.value,
    status: statusInput.value,
  };

  try {
    if (jobIdInput.value) {
      await apiRequest(`/jobs/${jobIdInput.value}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
    } else {
      await apiRequest("/jobs", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    }

    resetJobForm();
    await loadDashboard();
  } catch (error) {
    alert(error.message);
  }
});

jobsTableBody.addEventListener("click", async (event) => {
  const button = event.target.closest("button");
  if (!button) return;

  const job = jobs.find((item) => item.id === button.dataset.id);
  if (!job) return;

  if (button.dataset.action === "edit") {
    jobIdInput.value = job.id;
    companyInput.value = job.company;
    roleInput.value = job.role;
    dateInput.value = job.date;
    statusInput.value = job.status;
    jobFormTitle.textContent = "Edit Application";
    cancelEditButton.classList.remove("hidden");
  }

  if (button.dataset.action === "delete") {
    const confirmed = confirm(`Delete ${job.company} - ${job.role}?`);
    if (!confirmed) return;
    try {
      await apiRequest(`/jobs/${job.id}`, { method: "DELETE" });
      await loadDashboard();
    } catch (error) {
      alert(error.message);
    }
  }
});

cancelEditButton.addEventListener("click", resetJobForm);
searchInput.addEventListener("input", loadDashboard);
statusFilter.addEventListener("change", loadDashboard);

document.querySelector("#exportButton").addEventListener("click", () => {
  window.location.href = `${API_BASE}/jobs/export`;
});

document.querySelector("#feedbackButton").addEventListener("click", async () => {
  feedbackResult.classList.add("hidden");

  try {
    const data = await apiRequest("/resume-feedback", {
      method: "POST",
      body: JSON.stringify({
        resume_text: document.querySelector("#resumeText").value,
        job_description: document.querySelector("#jobDescription").value,
      }),
    });

    feedbackResult.replaceChildren();
    const score = document.createElement("strong");
    const tip = document.createElement("p");
    score.textContent = `Keyword Score: ${data.score}%`;
    tip.textContent = data.tip;
    feedbackResult.append(score, tip);
    appendFeedbackLine("Matched", data.matched_keywords.join(", ") || "None yet");
    appendFeedbackLine("Missing", data.missing_keywords.join(", ") || "None");
    feedbackResult.classList.remove("hidden");
  } catch (error) {
    feedbackResult.textContent = error.message;
    feedbackResult.classList.remove("hidden");
  }
});

checkSession().catch(() => showAuth());
