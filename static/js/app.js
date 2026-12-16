const state = {
  user: null,
  questions: [],
  scoresByIndex: {},
  totalPossible: 60,
  authAction: "login",
  authMode: "email",
};

const $ = (id) => document.getElementById(id);

function escapeHtml(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showToast(message) {
  const toast = $("global-toast");
  if (!toast) return;
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(toast._timer);
  toast._timer = setTimeout(() => toast.classList.add("hidden"), 3500);
}

/* =========================================================
   SCREEN & VIEW ROUTING (LOGIN PAGE <-> HOME <-> WORKSPACES)
   ========================================================= */
function showLoginScreen() {
  $("login-screen").classList.remove("hidden");
  $("app-screen").classList.add("hidden");
}

function showAppScreen(user, initialView = "home") {
  state.user = user;
  $("login-screen").classList.add("hidden");
  $("app-screen").classList.remove("hidden");

  const firstName = (user?.name || "Candidate").split(" ")[0];
  $("home-greeting").textContent = `Hello, ${firstName}! What would you like to do today?`;
  $("user-chip").textContent = `${user?.name || "Candidate"} (${user?.provider || "Session"})`;

  switchView(initialView);
}

function switchView(viewName) {
  document.querySelectorAll(".nav-tab").forEach((tab) => {
    tab.classList.toggle("active", tab.dataset.view === viewName);
  });
  $("view-home").classList.toggle("hidden", viewName !== "home");
  $("view-cv").classList.toggle("hidden", viewName !== "cv");
  $("view-interview").classList.toggle("hidden", viewName !== "interview");
  window.scrollTo({ top: 0, behavior: "smooth" });
}

document.querySelectorAll(".nav-tab").forEach((tab) => {
  tab.addEventListener("click", () => switchView(tab.dataset.view));
});

$("logo-home-btn").addEventListener("click", () => switchView("home"));
$("go-cv-btn").addEventListener("click", () => switchView("cv"));
$("go-interview-btn").addEventListener("click", () => switchView("interview"));
document.querySelectorAll("[data-back-home]").forEach((btn) => {
  btn.addEventListener("click", () => switchView("home"));
});

/* =========================================================
   INIT: CHECK BACKEND HEALTH & EXISTING SESSION
   ========================================================= */
async function bootstrap() {
  try {
    const [healthRes, sessionRes] = await Promise.all([
      fetch("/api/health"),
      fetch("/api/auth/session"),
    ]);

    if (healthRes.ok) {
  await healthRes.json();
  ["login-health-pill", "health-pill"].forEach((id) => {
    const el = $(id);
    if (el) {
      el.textContent = "";
      el.classList.add("hidden");
    }
  });
}

    if (sessionRes.ok) {
      const s = await sessionRes.json();
      if (s.user) {
        showAppScreen(s.user, "home");
        return;
      }
    }
 } catch {
  const loginPill = $("login-health-pill");
  if (loginPill) {
    loginPill.textContent = "";
    loginPill.classList.add("hidden");
  }
}

  syncAuthFormUI();
  showLoginScreen();
}

/* =========================================================
   LOGIN / REGISTER / MOBILE OTP / GOOGLE AUTH
   ========================================================= */
function syncAuthFormUI() {
  const isRegister = state.authAction === "register";
  const isPhone = state.authMode === "phone";

  $("auth-heading").textContent = isRegister ? "Create your account" : "Welcome back";
  $("auth-subtext").textContent = isRegister
    ? "Register with Email, +91 Mobile OTP, or Google"
    : "Sign in using your Email, +91 Mobile Number, or Google";

  $("auth-name-wrap").classList.toggle("hidden", !isRegister);
  $("auth-confirm-wrap").classList.toggle("hidden", !isRegister);
  $("pwd-rule-hint").classList.toggle("hidden", !isRegister);

  $("auth-email-wrap").classList.toggle("hidden", isPhone);
  $("auth-phone-wrap").classList.toggle("hidden", !isPhone);
  $("send-otp-btn").classList.toggle("hidden", !(isRegister && isPhone));
  $("otp-input-wrap").classList.toggle("hidden", !(isRegister && isPhone));

  $("auth-submit-btn").textContent = isRegister ? "Create Account & Continue" : "Sign In";
  $("auth-error").classList.add("hidden");
}

document.querySelectorAll("[data-auth-action]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-auth-action]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.authAction = btn.dataset.authAction;
    syncAuthFormUI();
  });
});

document.querySelectorAll("[data-auth-mode]").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("[data-auth-mode]").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    state.authMode = btn.dataset.authMode;
    syncAuthFormUI();
  });
});

$("send-otp-btn").addEventListener("click", async () => {
  $("auth-error").classList.add("hidden");
  const res = await fetch("/api/auth/send-otp", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phone: $("auth-phone").value }),
  });
  const data = await res.json();
  if (res.ok && data.ok) {
    $("otp-demo-hint").textContent = `OTP sent to ${data.phone} (Demo code: ${data.otp})`;
  } else {
    $("auth-error").textContent = data.error || "Could not send OTP.";
    $("auth-error").classList.remove("hidden");
  }
});

$("auth-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("auth-error").classList.add("hidden");
  const submitBtn = $("auth-submit-btn");
  submitBtn.disabled = true;

  try {
    const endpoint = state.authAction === "register" ? "/api/auth/register" : "/api/auth/login";
    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        mode: state.authMode,
        name: $("auth-name").value,
        email: $("auth-email").value,
        phone: $("auth-phone").value,
        otp: $("auth-otp").value,
        password: $("auth-password").value,
        confirmPassword: $("auth-confirm").value,
      }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      throw new Error(data.error || "Authentication failed.");
    }
    showAppScreen(data.user, "home");
  } catch (err) {
    $("auth-error").textContent = err.message;
    $("auth-error").classList.remove("hidden");
  } finally {
    submitBtn.disabled = false;
  }
});

$("google-signin-btn").addEventListener("click", async () => {
  $("auth-error").classList.add("hidden");
  const btn = $("google-signin-btn");
  btn.disabled = true;
  try {
    const res = await fetch("/api/auth/google", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        email: "candidate.india@gmail.com",
        name: "Demo Candidate",
      }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || "Google Sign-In failed.");
    showAppScreen(data.user, "home");
  } catch (err) {
    $("auth-error").textContent = err.message;
    $("auth-error").classList.remove("hidden");
  } finally {
    btn.disabled = false;
  }
});

$("logout-btn").addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" });
  state.user = null;
  showLoginScreen();
});

/* =========================================================
   WORKSPACE 1: CV ASSESSMENT & JOB MATCHER
   ========================================================= */
async function loadSample(key) {
  const res = await fetch(`/api/cv/sample/${key}`);
  const data = await res.json();
  if (res.ok && data.ok) {
    $("cv-text").value = data.text;
    $("uploaded-file-badge").textContent = `Loaded sample: ${key.toUpperCase()}`;
    $("uploaded-file-badge").classList.remove("hidden");
    showToast("Sample CV loaded.");
  } else {
    showToast(data.error || "Could not load sample.");
  }
}

$("sample-aiml-btn").addEventListener("click", () => loadSample("aiml"));
$("sample-sde-btn").addEventListener("click", () => loadSample("sde"));

async function handleFileUpload(file) {
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch("/api/cv/upload", { method: "POST", body: formData });
  const data = await res.json();
  if (res.ok && data.ok) {
    $("cv-text").value = data.text;
    $("uploaded-file-badge").textContent = `Uploaded: ${data.filename}`;
    $("uploaded-file-badge").classList.remove("hidden");
    showToast(`Extracted text from ${data.filename}`);
  } else {
    showToast(data.error || "Could not extract resume text.");
  }
}

$("cv-file-input").addEventListener("change", (e) => handleFileUpload(e.target.files?.[0]));

const dropzone = $("dropzone");
["dragenter", "dragover"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  })
);
["dragleave", "drop"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
  })
);
dropzone.addEventListener("drop", (e) => handleFileUpload(e.dataTransfer?.files?.[0]));

$("assess-btn").addEventListener("click", async () => {
  const btn = $("assess-btn");
  btn.disabled = true;
  btn.textContent = "Assessing CV...";
  try {
    const res = await fetch("/api/cv/assess", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cvText: $("cv-text").value,
        preferredCity: $("city-select").value,
        experienceFilter: $("exp-select").value,
      }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || "CV assessment failed.");
    renderAssessment(data.assessment);
    showToast("CV assessment & job matches ready.");
  } catch (err) {
    showToast(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Assess CV & Recommend Jobs";
  }
});

function renderAssessment(report) {
  $("assessment-results").classList.remove("hidden");
  $("res-score").textContent = report.score;
  $("res-score-bar").style.width = `${Math.min(100, Math.max(0, report.score))}%`;
  $("res-role").textContent = report.detectedRole;
  $("res-exp").textContent = report.experienceLevel;
  $("res-ctc").textContent = report.ctcRange;

  if (report.detectedRole) {
    $("target-role").value = report.detectedRole;
    $("interview-role").value = report.detectedRole;
  }
  if (Array.isArray(report.detectedSkills) && report.detectedSkills.length) {
    $("interview-skills").value = report.detectedSkills.join(", ");
  }

  $("res-skills").innerHTML = (report.detectedSkills || [])
    .map((s) => `<span class="pill">${escapeHtml(s)}</span>`)
    .join("");

  $("res-strengths").innerHTML = (report.strengths || [])
    .map((item) => `<li>${escapeHtml(item)}</li>`)
    .join("");

  $("res-improvements").innerHTML = (report.improvements || [])
    .map((item) => `<li>${escapeHtml(item)}</li>`)
    .join("");

  $("jobs-grid").innerHTML = (report.matchedJobs || [])
    .map(
      (job) => `
      <article class="job-card">
        <div>
          <div class="job-top">
            <div>
              <h4 class="job-title">${escapeHtml(job.title)}</h4>
              <p class="job-company">${escapeHtml(job.company)} · ${escapeHtml(job.location)}</p>
            </div>
            <span class="match-badge">${job.matchScore}% Match</span>
          </div>
          <div class="mt-8 job-ctc">${escapeHtml(job.ctc)} <span class="muted small">(${escapeHtml(job.exp)})</span></div>
          <div class="tag-cloud mt-8">
            ${(job.matchedSkills || []).map((t) => `<span class="pill">${escapeHtml(t)}</span>`).join("")}
          </div>
        </div>
        <div class="row-compact" style="justify-content:space-between; margin-top:6px;">
          <span class="muted small">Via ${escapeHtml(job.portal)}</span>
          <a class="job-link" href="${escapeHtml(job.applyUrl)}" target="_blank" rel="noopener noreferrer">Open Listing ↗</a>
        </div>
      </article>
    `
    )
    .join("");

  $("assessment-results").scrollIntoView({ behavior: "smooth", block: "start" });
}

/* =========================================================
   WORKSPACE 2: PRACTICE INTERVIEW QUESTIONS
   ========================================================= */
function syncRoleAndOpenInterview(autoGenerate) {
  const role = $("target-role").value.trim();
  if (role) $("interview-role").value = role;
  switchView("interview");
  if (autoGenerate) $("generate-questions-btn").click();
}

$("quick-interview-btn").addEventListener("click", () => syncRoleAndOpenInterview(false));
$("proceed-interview-btn").addEventListener("click", () => syncRoleAndOpenInterview(true));

$("generate-questions-btn").addEventListener("click", async () => {
  const btn = $("generate-questions-btn");
  btn.disabled = true;
  btn.textContent = "Generating Questions...";
  try {
    const role = $("interview-role").value.trim() || "Software Development Engineer";
    const skills = $("interview-skills")
      .value.split(",")
      .map((s) => s.trim())
      .filter(Boolean);

    const res = await fetch("/api/interview/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ targetRole: role, detectedSkills: skills }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || "Could not generate questions.");
    renderInterviewSet(data.interviewSet);
  } catch (err) {
    showToast(err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Generate Interview Questions";
  }
});

function updateLiveScore() {
  const earned = Object.values(state.scoresByIndex).reduce((sum, n) => sum + n, 0);
  $("live-score-display").textContent = `${earned} / ${state.totalPossible} pts`;
}

function renderInterviewSet(setPayload) {
  state.questions = setPayload.questions || [];
  state.scoresByIndex = {};
  state.totalPossible = setPayload.totalPoints || 60;
  updateLiveScore();

  $("interview-stage").classList.remove("hidden");
  $("stage-title").textContent = `${setPayload.role} — Interview Questions`;

  const warn = $("interview-warning");
  if (setPayload.warning) {
    warn.textContent = setPayload.warning;
    warn.classList.remove("hidden");
  } else {
    warn.classList.add("hidden");
  }

  const list = $("questions-list");
  list.innerHTML = "";

  state.questions.forEach((q, idx) => {
    const card = document.createElement("article");
    card.className = "question-card";

    let answerControl = "";
    if (q.type === "MCQ" && Array.isArray(q.options)) {
      answerControl = q.options
        .map(
          (opt, oIdx) => `
          <label class="mcq-option">
            <input type="radio" name="mcq_${idx}" value="${oIdx}" />
            <span><strong>${String.fromCharCode(65 + oIdx)}.</strong> ${escapeHtml(opt)}</span>
          </label>
        `
        )
        .join("");
    } else if (q.type === "CODING") {
      const starter = q.starterCode || "";
      answerControl = `
        <pre class="code-starter"><code>${escapeHtml(starter)}</code></pre>
        <textarea id="ans_${idx}" class="code-editor" rows="7" placeholder="Write your Python code here...">${escapeHtml(starter)}</textarea>
      `;
    } else {
      answerControl = `<textarea id="ans_${idx}" rows="4" placeholder="Write your answer here..."></textarea>`;
    }

    card.innerHTML = `
      <div class="q-header">
        <div class="row-compact">
          <strong>Question ${idx + 1}</strong>
          <span class="pill">${escapeHtml(q.type)} · ${q.points} pts</span>
        </div>
        <span class="muted small">${escapeHtml(q.topic)}</span>
      </div>
      <p style="margin: 0 0 12px;">${escapeHtml(q.prompt)}</p>
      ${answerControl}
      <div class="action-bar mt-12">
        <button type="button" class="btn btn-primary btn-sm" data-eval-idx="${idx}">Evaluate Answer</button>
      </div>
      <div id="eval_box_${idx}" class="eval-box hidden"></div>
    `;

    card.querySelector(`[data-eval-idx="${idx}"]`).addEventListener("click", () => evaluateQuestion(idx));
    list.appendChild(card);
  });

  $("interview-stage").scrollIntoView({ behavior: "smooth", block: "start" });
}

async function evaluateQuestion(idx) {
  const q = state.questions[idx];
  if (!q) return;

  let userResponse = "";
  if (q.type === "MCQ") {
    const picked = document.querySelector(`input[name="mcq_${idx}"]:checked`);
    userResponse = picked ? picked.value : "";
  } else {
    userResponse = $(`ans_${idx}`)?.value || "";
  }

  const res = await fetch("/api/interview/evaluate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question: q, userResponse }),
  });
  const data = await res.json();
  const box = $(`eval_box_${idx}`);

  if (res.ok && data.ok) {
    const ev = data.evaluation;
    state.scoresByIndex[idx] = ev.earned || 0;
    updateLiveScore();

    const ratio = ev.max ? ev.earned / ev.max : 0;
    box.className = `eval-box ${ratio >= 0.75 ? "pass" : ratio >= 0.4 ? "mid" : "low"}`;
    box.innerHTML = `
      <strong>${escapeHtml(ev.verdict)} (${ev.earned}/${ev.max} pts)</strong>
      <p style="margin: 4px 0 0;">${escapeHtml(ev.feedback)}</p>
    `;
  } else {
    box.className = "eval-box low";
    box.textContent = data.error || "Evaluation failed.";
  }
}

bootstrap();
