const paths = {
  logo: '<path d="m5 17 7-13 7 13-7-3-7 3Z"/><path d="M12 14v6"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  briefcase:
    '<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12a22 22 0 0 0 18 0M10 12h4v3h-4z"/>',
  spark:
    '<path d="m12 3 2.8 6.2L21 12l-6.2 2.8L12 21l-2.8-6.2L3 12l6.2-2.8L12 3Z"/>',
  inbox: '<path d="M4 4h16l2 12v4H2v-4L4 4Z"/><path d="M2 15h6l2 3h4l2-3h6"/>',
  file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
  linkedin:
    '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M7 10v7M7 7v.1M11 17v-7M11 13a3 3 0 0 1 6 0v4"/>',
  github:
    '<path d="M9 19c-5 1.5-5-2.5-7-3m14 5v-3.8a3.2 3.2 0 0 0-.9-2.5c3-.4 6.1-1.5 6.1-6.9A5.3 5.3 0 0 0 19.7 4a4.9 4.9 0 0 0-.1-3s-1.2-.4-3.6 1.4a12.2 12.2 0 0 0-6.5 0C7.1.6 5.9 1 5.9 1a4.9 4.9 0 0 0-.1 3 5.3 5.3 0 0 0-1.5 3.7c0 5.4 3.1 6.5 6.1 6.9a3.2 3.2 0 0 0-.9 2.5V21"/>',
  settings:
    '<path d="m10 3-.5 2.2-2 .9-2-.7-2 3.4 1.5 1.6v2.2L3.5 14l2 3.5 2.1-.6 1.9 1 .5 2.1h4l.5-2.2 2-.9 2 .6 2-3.5-1.5-1.5v-2.2L21 8.8l-2-3.4-2.1.6-1.9-.9L14 3h-4Z"/><circle cx="12" cy="11.5" r="3"/>',
  chevron: '<path d="m9 5 7 7-7 7"/>',
  arrow: '<path d="M5 12h14m-5-5 5 5-5 5"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4.5 4.5"/>',
  bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/>',
  play: '<path d="m8 4 12 8-12 8V4Z"/>',
  pause: '<path d="M8 4H5v16h3V4Zm11 0h-3v16h3V4Z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  refresh: '<path d="M20 7a8 8 0 1 0 0 10M20 3v5h-5"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  shield:
    '<path d="m12 2 8 4v6c0 5-8 10-8 10S4 17 4 12V6l8-4Z"/><path d="m8 12 3 3 5-6"/>',
  link: '<path d="m10 13 4-4m-6 7-1 1a4 4 0 0 1-6-6l4-4a4 4 0 0 1 6 0m2 1 1-1a4 4 0 0 1 6 6l-4 4a4 4 0 0 1-6 0"/>',
  external:
    '<path d="M14 3h7v7m-10 3L21 3M10 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-5"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  logout: '<path d="M9 5H4v14h5m5-12 5 5-5 5M8 12h11"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 6 9 7 9-7"/>',
  warning: '<path d="m12 3 10 18H2L12 3ZM12 9v5M12 17v.1"/>',
  map: '<path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z"/><circle cx="12" cy="10" r="2.5"/>',
  bolt: '<path d="m13 2-9 12h7l-1 8 10-12h-7l0-8Z"/>',
  upload: '<path d="M12 16V3m-5 5 5-5 5 5M4 15v6h16v-6"/>',
  edit: '<path d="m15 4 5 5M3 21l5-1L21 7a3.5 3.5 0 0 0-5-5L3 15v6Z"/>',
};
const icon = (name, extra = "") =>
  `<svg viewBox="0 0 24 24" aria-hidden="true" ${extra}>${paths[name] || paths.file}</svg>`;
const app = document.querySelector("#app");
const modal = document.querySelector("#modal");
const textNode = document.createElement("span");
function esc(value = "") {
  textNode.textContent = String(value ?? "");
  return textNode.innerHTML.replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}
const arr = (value) => (Array.isArray(value) ? value : []);
const routes = {
  overview: "Overview",
  jobs: "Jobs & internships",
  freelance: "Freelance",
  inbox: "Inbox",
  drafts: "Draft queue",
  linkedin: "LinkedIn",
  github: "GitHub",
  settings: "Settings",
};
const state = {
  token: sessionStorage.getItem("careerpilot_token") || "",
  data: null,
  route: readRoute(),
  filter: "all",
  query: "",
  busy: false,
  error: "",
  fetchedAt: null,
  authBusy: false,
  githubPreview: [],
  mailbox: null,
};
let refreshSequence = 0;
let toastTimer;
let modalTrigger = null;
function readRoute() {
  const route = location.hash.slice(1);
  return Object.hasOwn(routes, route) ? route : "overview";
}
const displayState = (value) => String(value || "draft").replaceAll("_", " ");
const firstName = () =>
  String(state.data?.profile?.display_name || "there").split(" ")[0];
const initials = (value) =>
  String(value || "Your workspace")
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0])
    .join("")
    .toUpperCase();
function dateTime(value, options = {}) {
  if (!value) return "Not yet";
  const date = new Date(value);
  return Number.isNaN(date.valueOf())
    ? "Unknown time"
    : new Intl.DateTimeFormat("en-IN", {
        timeZone: "Asia/Kolkata",
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        ...options,
      }).format(date);
}
function relativeTime(value) {
  if (!value) return "Not yet";
  const minutes = Math.floor((Date.now() - new Date(value).valueOf()) / 60000);
  if (!Number.isFinite(minutes)) return "Unknown time";
  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes}m ago`;
  if (minutes < 1440) return `${Math.floor(minutes / 60)}h ago`;
  return dateTime(value, { hour: undefined, minute: undefined });
}
function safeURL(value) {
  try {
    const url = new URL(String(value));
    return url.protocol === "https:" ||
      (url.protocol === "http:" &&
        ["localhost", "127.0.0.1"].includes(url.hostname))
      ? url.href
      : null;
  } catch {
    return null;
  }
}
function externalLink(url, label = "Open source") {
  const safe = safeURL(url);
  return safe
    ? `<a class="button" href="${esc(safe)}" target="_blank" rel="noopener noreferrer">${icon("external")}${esc(label)}</a>`
    : '<span class="muted">Source link unavailable</span>';
}
function pill(label, color = "") {
  return `<span class="pill ${color}">${esc(label)}</span>`;
}
function button(label, action, type = "", symbol = "", data = "") {
  return `<button class="button ${type}" data-action="${action}" ${data}>${symbol ? icon(symbol) : ""}${esc(label)}</button>`;
}
function toast(message, error = false) {
  const el = document.querySelector("#toast");
  el.textContent = message;
  el.className = `visible${error ? " error" : ""}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(
    () => {
      el.className = "";
    },
    error ? 9000 : 5000,
  );
}
async function api(path, method = "GET", body) {
  const headers = { Authorization: `Bearer ${state.token}` };
  if (body !== undefined)
    headers["Content-Type"] =
      body instanceof Blob ? "application/pdf" : "application/json";
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 25000);
  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body:
        body === undefined
          ? undefined
          : body instanceof Blob
            ? body
            : JSON.stringify(body),
      signal: controller.signal,
      credentials: "same-origin",
      cache: "no-store",
    });
  } catch (error) {
    throw new Error(
      error.name === "AbortError"
        ? "Request timed out. Refresh the workspace to check its latest state before retrying."
        : "Cannot reach your local workspace. Check that CareerPilot is running, then refresh.",
    );
  } finally {
    clearTimeout(timeout);
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) {
      state.token = "";
      sessionStorage.removeItem("careerpilot_token");
      state.data = null;
      if (modal.open) modal.close();
      renderAuth(
        "Access token was not accepted. Enter your configured local API token.",
      );
    }
    let message =
      typeof data.detail === "string"
        ? data.detail
        : data.detail?.error || data.error;
    if (!message && Array.isArray(data.detail))
      message = data.detail
        .map((item) => `${arr(item.loc).slice(1).join(" ")}: ${item.msg}`)
        .join("; ");
    throw new Error(
      message || `Request failed (${response.status}). Refresh and try again.`,
    );
  }
  return data;
}
async function loadWorkspace() {
  const data = await api("/v1/workspace");
  try {
    data.connectors.gmail = await api("/v1/connectors/gmail");
  } catch {
    /* Workspace remains usable without optional connector readiness. */
  }
  if (state.token !== "careerpilot-demo-token") {
    try {
      state.mailbox = await api("/v1/mailbox");
      data.inbox = [
        ...arr(data.inbox),
        ...arr(state.mailbox.messages).map((message) => ({
          ...message,
          is_demo: false,
        })),
      ];
    } catch {
      /* Demo inbox and locally saved work remain usable. */
    }
  }
  return data;
}
async function refresh({ initial = false } = {}) {
  const sequence = ++refreshSequence;
  if (initial && !state.data) renderShell(true);
  try {
    const data = await loadWorkspace();
    if (sequence !== refreshSequence) return false;
    if (
      !data ||
      !Array.isArray(data.leads) ||
      !Array.isArray(data.drafts) ||
      !data.dashboard ||
      !data.session ||
      !data.profile
    )
      throw new Error(
        "Workspace response is incomplete. Restart CareerPilot and refresh.",
      );
    state.data = data;
    state.error = "";
    state.fetchedAt = new Date();
    renderShell();
    if (!modal.open && document.activeElement === document.body)
      document.querySelector("#main")?.focus({ preventScroll: true });
    return true;
  } catch (error) {
    if (sequence !== refreshSequence) return false;
    state.error = error.message;
    if (state.token) renderShell();
    return false;
  }
}
function renderAuth(error = "") {
  app.innerHTML = `<div class="auth-layout"><section class="auth-story"><div class="brand"><span class="brand-mark">${icon("logo")}</span>CareerPilot<span class="brand-dot">.</span></div><div><h1>Your next chapter,<br><em>in motion.</em></h1><p>A little clarity. A little momentum. One thoughtful workspace for the career you are building.</p></div><div class="auth-footer">YOUR AMBITION. YOUR PACE. YOUR PILOT.</div><div class="auth-orbits" aria-hidden="true"></div></section><main class="auth-panel" id="main"><div class="auth-content"><span class="eyebrow">WELCOME TO YOUR WORKSPACE</span><h2>Make room for what’s next.</h2><p>Connect to your local workspace, or take a look around with clearly labeled demo data.</p>${error ? `<div class="modal-error" role="alert">${esc(error)}</div>` : ""}<form id="auth-form"><div class="field"><label for="token">Local API token</label><input id="token" name="token" type="password" autocomplete="off" placeholder="Enter your configured token" required maxlength="512"><small>Your token stays in this browser tab’s session storage.</small></div><button class="button primary" type="submit" ${state.authBusy ? "disabled" : ""}>${state.authBusy ? "Connecting…" : "Open my workspace"}${icon("arrow")}</button></form><div class="auth-separator">OR EXPLORE FIRST</div><button class="button" data-action="demo" ${state.authBusy ? "disabled" : ""}>${icon("spark")}Explore demo workspace</button><p class="auth-note">${icon("shield")}Local first. Live sending is disabled.<br>Demo actions use synthetic data only.</p></div></main></div>`;
}
async function login(token) {
  if (state.authBusy) return;
  state.authBusy = true;
  document.querySelectorAll(".auth-content button").forEach((el) => {
    el.disabled = true;
  });
  state.token = token;
  try {
    const data = await loadWorkspace();
    if (
      !data ||
      !Array.isArray(data.leads) ||
      !Array.isArray(data.drafts) ||
      !data.dashboard ||
      !data.session ||
      !data.profile
    )
      throw new Error(
        "Workspace response is incomplete. Restart CareerPilot and reconnect.",
      );
    sessionStorage.setItem("careerpilot_token", token);
    state.data = data;
    state.error = "";
    state.fetchedAt = new Date();
    renderShell();
  } catch (error) {
    state.authBusy = false;
    state.token = "";
    state.data = null;
    sessionStorage.removeItem("careerpilot_token");
    renderAuth(error.message);
  } finally {
    state.authBusy = false;
    document.querySelectorAll(".auth-content button").forEach((el) => {
      el.disabled = false;
    });
  }
}
function navLink(route, symbol, count) {
  return `<a href="#${route}" class="nav-link ${state.route === route ? "active" : ""}" ${state.route === route ? 'aria-current="page"' : ""}>${icon(symbol)}<span>${routes[route]}</span>${count ? `<span class="nav-count">${count}</span>` : ""}</a>`;
}
function sessionAction(mini = false) {
  const running = state.data?.session?.state === "running";
  return mini
    ? `<button class="mini-button" data-action="${running ? "pause-session" : "start-session"}">${icon(running ? "pause" : "play")}${running ? "Pause session" : "Start work session"}</button>`
    : button(
        running ? "Pause session" : "Start session",
        running ? "pause-session" : "start-session",
        "primary",
        running ? "pause" : "play",
      );
}
function renderShell(loading = false) {
  const data = state.data;
  const drafts = arr(data?.drafts).filter(
    (item) => item.state === "draft",
  ).length;
  const inbox = arr(data?.inbox).filter((item) =>
    [
      "human_reply",
      "human_reply_review",
      "interested",
      "invitation",
      "invitation_review",
    ].includes(item.classification),
  ).length;
  const session = data?.session || {};
  const name = data?.profile?.display_name || "Your workspace";
  app.innerHTML = `<div class="layout"><button class="mobile-scrim" data-action="close-nav" aria-label="Close navigation"></button><aside class="sidebar" aria-label="Workspace sidebar"><a class="brand" href="#overview" aria-label="CareerPilot overview"><span class="brand-mark">${icon("logo")}</span>CareerPilot<span class="brand-dot">.</span></a><div class="workspace-label">WORKSPACE</div><nav aria-label="Main navigation">${navLink("overview", "grid")}${navLink("jobs", "briefcase")}${navLink("freelance", "bolt")}${navLink("inbox", "inbox", inbox)}${navLink("drafts", "file", drafts)}<div class="workspace-label">YOUR PRESENCE</div>${navLink("linkedin", "linkedin")}${navLink("github", "github")}</nav><div class="sidebar-bottom">${navLink("settings", "settings")}<div class="session-mini"><div class="session-mini-top"><span><i class="status-dot ${session.state === "running" ? "running" : ""}"></i>Work session</span><span style="color:#b1c2bf;text-transform:capitalize">${esc(session.state || "idle")}</span></div><p>At your pace. Every ${Number(session.interval_minutes) || 60} minutes.<br>Live sending stays disabled.</p>${sessionAction(true)}</div><div class="owner"><span class="avatar">${esc(initials(name))}</span><div><strong>${esc(name)}</strong><small>Local workspace</small></div><button data-action="logout" aria-label="Disconnect workspace" title="Disconnect">${icon("logout")}</button></div></div></aside><div class="body-wrap"><header class="topbar"><button class="icon-button menu-button" data-action="menu" aria-label="Open navigation" aria-expanded="false">${icon("menu")}</button><div class="breadcrumb"><span>Workspace</span>${icon("chevron")}<strong>${routes[state.route]}</strong></div><div class="top-tools"><form id="global-search" class="search-wrap" role="search">${icon("search")}<input name="search" aria-label="Search opportunities" placeholder="Find an opportunity…"><span class="keycap" aria-hidden="true">/</span></form><span class="top-divider"></span><span class="mode-chip"><span></span>${data?.settings?.mode === "live" ? "Live sends disabled" : "Demo workspace"}</span><button class="icon-button" data-action="activity" aria-label="View run activity">${icon("bell")}${arr(data?.runs).length ? '<span class="notification-dot"></span>' : ""}</button><a class="avatar" href="#settings" aria-label="Profile settings">${esc(initials(name))}</a></div></header><main id="main" tabindex="-1">${loading ? loadingView() : pageView()}</main></div></div>`;
  syncNav();
  if (state.busy)
    app.querySelectorAll("[data-action],button[type=submit]").forEach((el) => {
      if (el.tagName === "BUTTON") el.disabled = true;
    });
}
function syncNav() {
  const sidebar = document.querySelector(".sidebar");
  if (!sidebar) return;
  const mobile = matchMedia("(max-width:720px)").matches;
  const open = sidebar.classList.contains("open");
  sidebar.inert = mobile && !open;
  sidebar.setAttribute("aria-hidden", String(mobile && !open));
  if (!mobile)
    document.querySelector(".mobile-scrim")?.classList.remove("visible");
}
window.addEventListener("resize", syncNav);
function loadingView() {
  return (
    '<div class="loading-page" role="status" aria-live="polite"><div class="skeleton skeleton-title"></div><div class="skeleton skeleton-hero"></div><div class="skeleton-grid">' +
    '<div class="skeleton skeleton-card"></div>'.repeat(4) +
    '</div><p class="loading-label">Opening your workspace…</p></div>'
  );
}
function heading(title, description, actions = "", date = false) {
  return `<div class="page-heading"><div>${date ? `<div class="date-label">${esc(new Intl.DateTimeFormat("en-IN", { timeZone: "Asia/Kolkata", weekday: "long", day: "numeric", month: "long", year: "numeric" }).format(new Date()))} · IST</div>` : `<div class="date-label">YOUR CAREER WORKSPACE</div>`}<h1>${esc(title)}</h1><p>${esc(description)}</p></div>${actions ? `<div class="button-group">${actions}</div>` : ""}</div>`;
}
function pageView() {
  if (!state.data)
    return `${heading("Let’s get you reconnected.", "Your workspace is waiting right where you left it.")}<div class="banner error" role="alert">${icon("warning")}<span>${esc(state.error || "Workspace unavailable.")}</span>${button("Try again", "refresh", "", "refresh")}</div>`;
  const error = state.error
    ? `<div class="banner error" role="alert">${icon("warning")}<span>${esc(state.error)} Showing your last loaded data.</span>${button("Refresh", "refresh", "", "refresh")}</div>`
    : "";
  const view = {
    overview: overviewView,
    jobs: leadView,
    freelance: leadView,
    inbox: inboxView,
    drafts: draftsView,
    linkedin: linkedinView,
    github: githubView,
    settings: settingsView,
  }[state.route];
  return error + view();
}
function overviewView() {
  const d = state.data.dashboard;
  const session = state.data.session;
  const list = arr(state.data.leads)
    .filter(
      (item) =>
        item.pipeline ===
          (state.filter === "freelance" ? "freelance" : "jobs") &&
        !["excluded", "expired"].includes(item.status),
    )
    .slice(0, 4);
  const draftCount = arr(state.data.drafts).filter(
    (item) => item.state === "draft",
  ).length;
  const metrics = [
    {
      label: "Jobs & internships",
      value: d.jobs_found ?? 0,
      foot: "Qualified & ready to explore",
      icon: "briefcase",
      route: "jobs",
    },
    {
      label: "Freelance matches",
      value: d.freelance_qualified ?? 0,
      foot: "Opportunities that fit your skills",
      icon: "bolt",
      route: "freelance",
    },
    {
      label: "Drafts to review",
      value: d.draft_count ?? draftCount,
      foot: "Your words. Your final say.",
      icon: "file",
      route: "drafts",
    },
    {
      label: "Replies & invitations",
      value: arr(state.data.inbox).filter((item) =>
        [
          "human_reply",
          "human_reply_review",
          "interested",
          "invitation",
          "invitation_review",
        ].includes(item.classification),
      ).length,
      foot: "Conversations worth continuing",
      icon: "inbox",
      route: "inbox",
    },
  ];
  return `${heading(`Good ${new Date().toLocaleString("en-US", { timeZone: "Asia/Kolkata", hour: "numeric", hour12: false }) < 12 ? "morning" : "afternoon"}, ${firstName()}.`, "A fresh perspective on your next big move.", button("Refresh", "refresh", "", "refresh"), true)}
  <div class="pulse-layout"><section class="pulse" aria-labelledby="pulse-title"><div><div class="eyebrow">YOUR CAREER PULSE</div><h2 id="pulse-title">Small steps.<br>Meaningful momentum.</h2><p>Your opportunities, conversations, and next steps — all coming together.</p></div><div class="pulse-foot"><span></span>${state.data.settings.mode === "demo" ? "Demo signals, real possibilities to explore" : "Your workspace is ready for a thoughtful next step"}</div><div class="pulse-art" aria-hidden="true"><div class="orbit"></div><div class="orbit"></div><div class="orbit"></div><div class="orbit"></div><div class="spark">${icon("spark")}</div><i class="orbit-dot"></i><i class="orbit-dot two"></i></div></section><section class="work-card" aria-labelledby="work-title"><div class="card-top"><span class="eyebrow">YOUR WORK SESSION</span><span class="session-state ${session.state === "running" ? "running" : ""}"><i class="status-dot ${session.state === "running" ? "running" : ""}"></i>${esc(session.state)}</span></div><h3 id="work-title">A rhythm that works for you.</h3><p>${session.state === "running" ? `Next check: ${esc(dateTime(session.next_run_at))} IST` : "Discover matches. Prepare drafts. Stay in control."}<br>Live sends disabled · Gmail read-only</p><div class="session-control">${sessionAction()}<label class="interval">Every <select aria-label="Work session interval" id="interval-select">${[15, 30, 60, 120, 240].includes(Number(session.interval_minutes)) ? "" : `<option value="${Number(session.interval_minutes) || 60}" selected>${Number(session.interval_minutes) || 60} min</option>`}${[15, 30, 60, 120, 240].map((value) => `<option value="${value}" ${Number(session.interval_minutes) === value ? "selected" : ""}>${value} min</option>`).join("")}</select></label></div></section></div>
  <div class="section-heading"><h2>A little progress, at a glance</h2><small>Workspace totals · ${state.data.settings.mode === "demo" ? "demo data" : "local data"}</small></div><div class="metrics">${metrics.map((item) => `<button class="metric" data-action="navigate" data-route="${item.route}"><div class="metric-top"><span class="metric-label">${item.label}</span><span class="metric-icon">${icon(item.icon)}</span></div><div class="metric-value mono">${Number(item.value)}</div><div class="metric-foot">${icon("arrow")}${item.foot}</div></button>`).join("")}</div>
  <div class="lower-grid"><section class="panel"><div class="panel-head"><div><h2>Your next possibilities</h2><p>Thoughtfully matched. Ready when you are.</p></div>${button("View all", "navigate", "ghost", "arrow", `data-route="${state.filter === "freelance" ? "freelance" : "jobs"}"`)}</div><div class="tabs" role="tablist" aria-label="Opportunity pipeline"><button class="tab ${state.filter !== "freelance" ? "active" : ""}" role="tab" aria-selected="${state.filter !== "freelance"}" data-action="overview-tab" data-value="jobs">Jobs & internships <span class="tab-count">${Number(d.jobs_found) || 0}</span></button><button class="tab ${state.filter === "freelance" ? "active" : ""}" role="tab" aria-selected="${state.filter === "freelance"}" data-action="overview-tab" data-value="freelance">Freelance <span class="tab-count">${Number(d.freelance_qualified) || 0}</span></button></div><div role="tabpanel" aria-label="Matched opportunities">${list.length ? list.map(leadRow).join("") : '<div class="empty" style="border:0;padding:35px"><h2>A little space for possibility.</h2><p>Run a discovery check or add an opportunity.</p></div>'}</div><div class="panel-footer"><span>${icon("shield")}Demo sources · Review every opportunity</span>${button("Discover matches", "run", "ghost", "spark", `data-pipeline="${state.filter === "freelance" ? "freelance" : "jobs"}"`)}</div></section><section class="panel"><div class="panel-head"><div><h2>Along the way</h2><p>Your workspace, keeping things moving.</p></div>${button("All activity", "activity", "ghost")}</div><div class="activity">${activityItems()}</div><div class="review-nudge">${icon("file")}<div><h3>${draftCount ? `${draftCount} ${draftCount === 1 ? "draft needs" : "drafts need"} your personal touch` : "Good things start with a draft"}</h3><p>Review, refine, and make it yours.</p>${button("Open draft queue", "navigate", "ghost", "arrow", 'data-route="drafts"')}</div></div></section></div>
  <div class="bottom-note"><span>${icon("shield")}Designed to assist. You make the decisions.</span><span>${Number(d.live_sends) || 0} live sends · ${Number(d.accepted_demo) || 0} demo sends · ${Number(d.draft_count) || 0} drafts</span></div>`;
}
function leadRow(lead, index) {
  const shades = ["", "lilac", "blue", "green"];
  return `<button class="opportunity" data-action="lead-detail" data-id="${esc(lead.id)}"><span class="company-logo ${shades[index % shades.length]}">${esc(initials(lead.employer || lead.title).slice(0, 1))}</span><span class="opportunity-info"><h3>${esc(lead.title)}</h3><p>${esc(lead.employer || "Independent opportunity")} <span aria-hidden="true">·</span> ${esc(lead.geography || "Location to confirm")}</p></span><span class="score">${icon("spark")}${Number(lead.score) || 0}% match</span>${icon("chevron", 'class="row-chevron"')}</button>`;
}
function activityItems() {
  const items = arr(state.data.runs).slice(0, 3);
  if (!items.length)
    return `<div class="activity-item"><i class="activity-dot"></i><h3>Your workspace is ready</h3><p>Start a session to discover demo matches.</p><time>No runs yet</time></div><div class="activity-item"><i class="activity-dot"></i><h3>Human judgment, always</h3><p>Drafts wait for your review.</p><time>Live sending disabled</time></div>`;
  return items
    .map(
      (run) =>
        `<div class="activity-item"><i class="activity-dot"></i><h3>${esc(run.pipeline === "jobs" ? "Job discovery" : run.pipeline === "freelance" ? "Freelance discovery" : "Inbox check")} ${run.state === "completed" ? "complete" : esc(displayState(run.state))}</h3><p>${Number(run.eligible_count) || 0} eligible · ${Number(run.fetched_count) || 0} checked · demo run</p><time datetime="${esc(run.finished_at || run.started_at)}">${esc(relativeTime(run.finished_at || run.started_at))}</time></div>`,
    )
    .join("");
}
function filters(items) {
  return `<div class="filter-bar" aria-label="Filter results">${items.map(([value, label]) => `<button class="filter ${state.filter === value ? "active" : ""}" data-action="filter" data-value="${esc(value)}" aria-pressed="${state.filter === value}">${esc(label)}</button>`).join("")}</div>`;
}
function searchField() {
  return `<label class="local-search">${icon("search")}<input id="list-search" type="search" aria-label="Search this list" value="${esc(state.query)}" placeholder="Search this list…"></label>`;
}
function matchesQuery(item) {
  return (
    !state.query ||
    Object.values(item)
      .filter((value) => typeof value === "string")
      .join(" ")
      .toLowerCase()
      .includes(state.query.toLowerCase())
  );
}
function emptyState(title, description, action = "") {
  return `<div class="empty"><div class="empty-icon">${icon("spark")}</div><h2>${esc(title)}</h2><p>${esc(description)}</p>${action}</div>`;
}
function leadView() {
  const freelance = state.route === "freelance";
  const leads = arr(state.data.leads).filter(
    (item) =>
      item.pipeline === (freelance ? "freelance" : "jobs") &&
      (state.filter === "all"
        ? !["excluded", "expired"].includes(item.status)
        : item.status === state.filter) &&
      matchesQuery(item),
  );
  return `${heading(freelance ? "Good work finds its people." : "Your next role is out there.", freelance ? "Projects that fit your skills. Connections worth making." : "Explore roles and internships with a little more intention.", button("Add opportunity", "add-lead", "", "plus") + button("Discover matches", "run", "primary", "spark", `data-pipeline="${freelance ? "freelance" : "jobs"}"`))}<div class="toolbar">${filters(
    [
      ["all", "All opportunities"],
      ["qualified", "Qualified"],
      ["needs_review", "Needs review"],
      ["excluded", "Excluded"],
    ],
  )}${searchField()}</div><div class="list-count" role="status">${leads.length} ${leads.length === 1 ? "opportunity" : "opportunities"} · ${state.filter === "all" ? "Sorted by match score" : displayState(state.filter)}</div><div class="lead-grid" id="list-results">${leads.length ? leads.map((lead, index) => `<article class="lead-card"><div class="lead-card-top"><span class="company-logo ${["", "lilac", "blue", "green"][index % 4]}">${esc(initials(lead.employer || lead.title).slice(0, 1))}</span><div><h2>${esc(lead.title)}</h2><p class="company">${esc(lead.employer || "Independent opportunity")}</p></div></div><div class="lead-card-tags">${pill(lead.geography || "Location to confirm")}${pill(displayState(lead.status), lead.status === "qualified" ? "green" : "amber")}${pill(lead.source_kind === "manual" ? "Manually added" : "Demo source", "violet")}</div><p class="lead-description">${esc(lead.evidence || lead.buyer_intent || "Review the source and confirm the requirements before reaching out.")}</p><div class="lead-card-footer"><span class="score" style="display:flex">${icon("spark")}${Number(lead.score) || 0}% match</span>${button("View opportunity", "lead-detail", "", "arrow", `data-id="${esc(lead.id)}"`)}</div></article>`).join("") : emptyState(state.query ? "No matching opportunities." : "The next possibility starts here.", state.query ? "Try another search or clear your filters." : "Run a demo discovery check, or add an opportunity you have found.", button("Add opportunity", "add-lead", "", "plus"))}</div>`;
}
function draftsView() {
  const drafts = arr(state.data.drafts).filter(
    (item) =>
      (state.filter === "all" || item.state === state.filter) &&
      matchesQuery(item),
  );
  return `${heading("A thoughtful first impression.", "Refine your message. Review the details. Every approval is yours.", button("Refresh", "refresh", "", "refresh"))}<div class="banner">${icon("shield")}<span>Live sending is disabled. “Send demo” records a synthetic receipt only. Editing clears any previous approval.</span></div><div class="toolbar">${filters(
    [
      ["all", "All drafts"],
      ["draft", "Needs review"],
      ["approved", "Approved"],
      ["sent", "Sent"],
      ["rejected", "Rejected"],
    ],
  )}${searchField()}</div><div class="list-count" role="status">${drafts.length} ${drafts.length === 1 ? "draft" : "drafts"}</div><div id="list-results">${drafts.length ? drafts.map((draft) => `<article class="draft-card"><div class="draft-head"><h2>${esc(draft.subject)}</h2>${pill(displayState(draft.state), draft.state === "approved" ? "green" : draft.state === "draft" ? "violet" : "")}</div><p class="draft-recipient">To: ${esc(draft.recipient)} · ${esc(draft.employer || draft.pipeline)} · revision ${Number(draft.revision) || 1}</p><p class="draft-preview">${esc(draft.body)}</p><div class="draft-footer"><small>${draft.state === "approved" ? "Approved text is locked until you edit it." : "Keep it personal. Keep it accurate."}</small><div class="button-group">${button("Review & edit", "draft-detail", "", "edit", `data-id="${esc(draft.id)}"`)}${draft.state === "draft" ? button("Approve", "approve", "primary", "check", `data-id="${esc(draft.id)}"`) : draft.state === "approved" ? button("Send demo", "demo-send", "primary", "play", `data-id="${esc(draft.id)}"`) : ""}</div></div></article>`).join("") : emptyState("A little space for the right words.", "Discover opportunities, then prepare a draft from a verified contact.", button("Explore opportunities", "navigate", "", "arrow", 'data-route="jobs"'))}</div>`;
}
function inboxView() {
  const messages = arr(state.data.inbox).filter(
    (item) =>
      (state.filter === "all" ||
        (state.filter === "replies"
          ? ["human_reply", "human_reply_review", "interested"].includes(
              item.classification,
            )
          : state.filter === "invitation"
            ? ["invitation", "invitation_review"].includes(item.classification)
            : item.classification === state.filter)) &&
      matchesQuery(item),
  );
  const gmail = state.data.connectors?.gmail || {};
  return `${heading("Conversations, with context.", "A quieter place to notice what deserves your attention.", button("Gmail read tools", "mailbox", "", "mail") + button("Check demo inbox", "run", "primary", "refresh", 'data-pipeline="inbox"'))}<div class="banner">${icon("shield")}<span>Gmail is read-only. ${esc(gmail.reason || "A local Gmail connection is needed to read tracked threads.")} Demo inbox remains labeled separately.</span></div><div class="toolbar">${filters(
    [
      ["all", "All messages"],
      ["replies", "Replies"],
      ["invitation", "Invitations"],
      ["auto_reply", "Automated"],
    ],
  )}${searchField()}</div><div class="list-count" role="status">${messages.length} messages</div><div id="list-results">${messages.length ? messages.map((message) => `<button class="message-row" data-action="message-detail" data-id="${esc(message.id)}"><span class="company-logo ${message.classification === "invitation" ? "lilac" : "green"}">${icon(message.classification === "invitation" ? "spark" : "mail")}</span><span class="message-info"><h2>${esc(displayState(message.classification))} ${pill(message.source_kind === "gmail" ? "Gmail · read-only" : "Demo message", message.source_kind === "gmail" ? "green" : "violet")}</h2><p>${esc(message.safe_preview)}</p><time datetime="${esc(message.received_at)}">${esc(dateTime(message.received_at))} IST</time></span>${icon("chevron", 'class="row-chevron"')}</button>`).join("") : emptyState("Room for a good conversation.", "Check the demo inbox or use Gmail read tools to sync explicitly tracked threads.")}</div>`;
}
function linkedinView() {
  const posts = arr(state.data.posts).filter(matchesQuery);
  return `${heading("Show up with something to say.", "Save inspiration. Build a point of view that sounds like you.", button("Save a post", "add-post", "primary", "plus"))}<div class="split-grid"><div>${posts.length ? posts.map((post) => `<article class="post-card"><div class="card-top"><div style="display:flex;align-items:center;gap:10px"><span class="company-logo blue">${icon("linkedin")}</span><div><h2>${esc(post.author || "Saved inspiration")}</h2><small class="muted">${esc(dateTime(post.created_at))}</small></div></div>${pill(post.is_demo ? "Demo inspiration" : "Saved manually", "violet")}</div><p>${esc(post.text)}</p><div class="card-actions">${externalLink(post.url, "View original")}${button("Read saved post", "post-detail", "ghost", "arrow", `data-id="${esc(post.id)}"`)}</div></article>`).join("") : emptyState("Good ideas deserve a place.", "Save the URL and text of a post that inspires your next step.", button("Save a post", "add-post", "", "plus"))}</div><aside><div class="info-panel">${icon("spark")}<h2>Your voice is the advantage.</h2><p>Collect ideas worth thinking about. Add your own perspective before posting directly on LinkedIn.</p><p style="margin-top:10px">LinkedIn is manual. CareerPilot does not scrape, connect, comment, or publish on your behalf.</p></div><div class="form-card"><h2>A thoughtful presence</h2><div class="connector"><span class="connector-logo">${icon("linkedin")}</span><div><h3>LinkedIn</h3><p>Saved posts and inspiration.<br>Publishing stays in your hands.</p></div>${pill("Manual")}</div></div></aside></div>`;
}
function githubView() {
  const repos = arr(state.data.portfolio);
  return `${heading("Let your work speak.", "A considered collection of projects, skills, and approved facts.", button("Add a project", "add-repo", "", "plus") + button("Import repositories", "import-github", "primary", "github"))}<div class="split-grid"><div>${state.githubPreview.length ? `<section class="form-card"><h2>Public repositories</h2><p class="muted">Choose projects to save. Only facts you explicitly approve enter your portfolio.</p>${state.githubPreview.map((repo, index) => `<div class="connector"><span class="connector-logo">${icon("github")}</span><div><h3>${esc(repo.name)}</h3><p>${esc(repo.description || "No description available.")}</p></div>${button("Review", "import-repo", "ghost", "plus", `data-index="${index}"`)}</div>`).join("")}</section>` : ""}${
    repos.length
      ? repos
          .map(
            (repo) =>
              `<article class="post-card"><div class="card-top"><h2 class="repo-name">${icon("github")} ${esc(repo.name)}</h2>${pill(repo.is_demo ? "Demo project" : "Approved metadata", "violet")}</div><p>${esc(repo.description || "A project from your portfolio.")}</p><div class="lead-card-tags">${arr(
                repo.languages,
              )
                .map((language) => pill(language))
                .join(
                  "",
                )}</div><div class="detail-section"><h3>Approved facts</h3>${arr(repo.approved_facts).length ? `<ul class="facts">${repo.approved_facts.map((fact) => `<li>${esc(fact)}</li>`).join("")}</ul>` : '<p class="muted">No facts approved yet. Project metadata alone is not a verified claim.</p>'}</div><div class="card-actions">${externalLink(repo.url, "View repository")}${button("Project details", "repo-detail", "ghost", "arrow", `data-id="${esc(repo.id)}"`)}</div></article>`,
          )
          .join("")
      : emptyState(
          "Your work belongs here.",
          "Add a project URL and the facts you are comfortable sharing.",
          button("Add a project", "add-repo", "", "plus"),
        )
  }</div><aside><div class="info-panel">${icon("github")}<h2>Evidence over embellishment.</h2><p>Keep a portfolio grounded in work you can explain. Only your explicitly approved facts are saved.</p><p style="margin-top:10px">GitHub import reads public repository metadata. No code is changed and nothing is published.</p></div><div class="form-card"><h2>Portfolio guidelines</h2><div class="connector"><span class="connector-logo">${icon("check")}</span><div><h3>Stay specific</h3><p>Describe what you built and the tools you used. Verify any outcomes or metrics yourself.</p></div></div><div class="connector"><span class="connector-logo">${icon("shield")}</span><div><h3>Approval comes first</h3><p>Imported descriptions do not automatically become approved portfolio facts.</p></div></div></div></aside></div>`;
}
function field(label, name, value = "", type = "text", help = "", extra = "") {
  return `<div class="field"><label for="${name}">${esc(label)}</label>${type === "textarea" ? `<textarea id="${name}" name="${name}" ${extra}>${esc(value)}</textarea>` : `<input id="${name}" name="${name}" type="${type}" value="${esc(value)}" ${extra}>`}${help ? `<small>${esc(help)}</small>` : ""}</div>`;
}
function settingsView() {
  const p = state.data.profile;
  const prefs = state.data.settings.preferences || {};
  const session = state.data.session;
  const connectors = state.data.connectors || {};
  return `${heading("A workspace that fits you.", "Set your direction. Keep the details in your hands.", button("Disconnect", "logout", "", "logout"))}<div class="split-grid"><div><form class="form-card" id="profile-form"><h2>Your profile</h2><p class="muted">The foundation for more relevant opportunities and more personal drafts.</p><div class="form-grid">${field("Name", "display_name", p.display_name || "", "text", "", 'maxlength="160" required')}${field("Location", "location", p.location || "", "text", "", 'maxlength="160"')}${field("Target roles", "roles", arr(p.roles).join(", "), "text", "Separate roles with commas.", 'maxlength="1000"')}${field("Graduation year", "graduation_year", p.graduation_year || "", "number", "", 'min="1900" max="2100" step="1"')}${field("Preferred geography", "preferred_geography", arr(p.preferred_geography).join(", "), "text", "Separate locations with commas.", 'maxlength="1000"')}${field("Freelance services", "freelance_services", arr(p.freelance_services).join(", "), "text", "Separate services with commas.", 'maxlength="1000"')}</div>${field("Skills", "skills", arr(p.skills).join(", "), "text", "Use skills you can confidently demonstrate.", 'maxlength="2000"')}${field("Work sample URLs", "work_samples", arr(p.work_samples).join("\n"), "textarea", "One URL per line.", 'maxlength="4000"')}<div class="form-actions"><button class="button primary" type="submit">${icon("check")}Save profile</button></div></form><form class="form-card" id="preferences-form"><h2>Discovery preferences</h2><p class="muted">Daily limits are enforced locally. Automatic settings describe your preferences; live sending remains disabled.</p><label class="setting-row"><span><h3>Job daily cap</h3><p>Maximum applications per local day.</p></span><input aria-label="Job daily cap" name="jobs_daily_cap" type="number" min="0" max="15" required value="${Number(prefs.jobs_daily_cap) || 0}"></label><label class="setting-row"><span><h3>Freelance daily cap</h3><p>Maximum outreach attempts per local day.</p></span><input aria-label="Freelance daily cap" name="freelance_daily_cap" type="number" min="0" max="15" required value="${Number(prefs.freelance_daily_cap) || 0}"></label><label class="setting-row"><span><h3>Automatic job preference</h3><p>Requested preference. No live sends are enabled.</p></span><input name="auto_jobs_requested" type="checkbox" ${prefs.auto_jobs_requested ? "checked" : ""}></label><label class="setting-row"><span><h3>Automatic freelance preference</h3><p>Requested preference. No live sends are enabled.</p></span><input name="auto_freelance_requested" type="checkbox" ${prefs.auto_freelance_requested ? "checked" : ""}></label><div class="form-actions"><button type="submit" class="button primary">${icon("check")}Save preferences</button></div></form></div><aside><form class="form-card" id="resume-form"><h2>Your résumé</h2><p class="muted">Stored privately on your local machine. PDF only, up to 10 MiB.</p><div class="field"><label for="resume-file">Choose a PDF</label><input id="resume-file" type="file" name="resume" accept="application/pdf,.pdf" required></div><button type="submit" class="button">${icon("upload")}Upload résumé</button>${arr(p.resumes).length ? `<div class="detail-section">${p.resumes.map((resume) => `<div class="connector"><span class="connector-logo">${icon("file")}</span><div><h3>Résumé · ${Math.ceil(Number(resume.bytes) / 1024)} KB</h3><p>${esc(dateTime(resume.uploaded_at))}</p></div>${resume.active ? pill("Active", "green") : button("Use", "activate-resume", "ghost", "check", `data-id="${esc(resume.id)}"`)}</div>`).join("")}</div>` : ""}</form><div class="form-card"><h2>Your connections</h2><p class="muted">Clear boundaries. No surprises.</p>${[
    ["gmail", "mail", "Gmail", "Read-only"],
    ["linkedin", "linkedin", "LinkedIn", "Manual"],
    ["github", "github", "GitHub", "Read-only"],
  ]
    .map(
      ([key, symbol, name, kind]) =>
        `<div class="connector"><span class="connector-logo">${icon(symbol)}</span><div><h3>${name}</h3><p>${esc(connectors[key]?.reason || "Local metadata tools only.")}</p></div>${pill(kind)}</div>`,
    )
    .join(
      "",
    )}</div><div class="form-card"><h2>Work session</h2><p class="muted">${esc(displayState(session.state))} · every ${Number(session.interval_minutes) || 60} minutes.<br>Last check: ${esc(dateTime(session.last_run_at))} IST</p>${sessionAction()}<div class="read-only-note">Live sending is disabled. Gmail sends, LinkedIn actions, and GitHub writes are unavailable.</div></div></aside></div>`;
}
function openModal(title, body) {
  if (!modal.open) modalTrigger = document.activeElement;
  modal.innerHTML = `<div class="modal-header"><h2 id="modal-title">${esc(title)}</h2><button class="icon-button" data-action="close-modal" aria-label="Close dialog">${icon("close")}</button></div><div class="modal-body">${body}</div>`;
  if (!modal.open) modal.showModal();
  const focusable = modal.querySelector(
    "[autofocus],input:not([type=hidden]),textarea,select",
  );
  if (focusable) focusable.focus();
}
function closeModal() {
  modal.close();
}
function modalError(message) {
  let el = modal.querySelector(".modal-error");
  if (!el) {
    el = document.createElement("div");
    el.className = "modal-error";
    el.setAttribute("role", "alert");
    modal.querySelector(".modal-body").prepend(el);
  }
  el.textContent = message;
}
function leadDetail(id) {
  const lead = arr(state.data.leads).find((item) => item.id === id);
  if (!lead) return;
  const draft = arr(state.data.drafts).find((item) => item.lead_id === lead.id);
  openModal(
    lead.title,
    `<div class="card-top"><h3>${esc(lead.employer || "Independent opportunity")}</h3>${pill(lead.source_kind === "manual" ? "Manual source" : "Demo source", "violet")}</div><div class="detail-meta">${pill(lead.geography || "Location to confirm")}${pill(displayState(lead.status), "green")}${pill(`${Number(lead.score) || 0}% match`)}</div><div class="detail-section"><h3>Source evidence</h3><p class="detail-content">${esc(lead.evidence || "No evidence has been supplied.")}</p></div>${lead.buyer_intent ? `<div class="detail-section"><h3>Project intent</h3><p class="detail-content">${esc(lead.buyer_intent)}</p></div>` : ""}<div class="detail-section"><h3>Contact</h3><p class="detail-content">${esc(lead.contact_email || "No verified contact available.")}</p>${pill(lead.contact_verified ? "Owner verified" : lead.source_kind === "manual" ? "Unverified" : "Synthetic demo contact", lead.contact_verified ? "green" : "amber")}</div>${lead.exclusion_reason ? `<div class="banner">${icon("warning")}Excluded: ${esc(lead.exclusion_reason)}</div>` : ""}<div class="form-actions">${externalLink(lead.source_url)}${draft ? button("Review draft", "draft-detail", "primary", "file", `data-id="${esc(draft.id)}"`) : button("Prepare draft", "prepare-draft", "primary", "file", `data-id="${esc(lead.id)}"`)}</div><p class="read-only-note">Review the source and contact yourself. Preparing a draft never sends a message.</p>`,
  );
}
function draftDetail(id) {
  const draft = arr(state.data.drafts).find((item) => item.id === id);
  if (!draft) return;
  const editable = ["draft", "approved"].includes(draft.state);
  openModal(
    "Make the message yours.",
    `<div class="card-top"><p class="muted" style="font-size:11px">${esc(draft.employer || draft.pipeline)} · revision ${Number(draft.revision) || 1}</p>${pill(displayState(draft.state), "violet")}</div><form id="draft-form" data-id="${esc(draft.id)}" style="margin-top:20px">${field("Recipient", "recipient", draft.recipient, "email", "", 'required maxlength="254" ' + (editable ? "" : "readonly"))}${field("Subject", "subject", draft.subject, "text", "", 'required maxlength="300" ' + (editable ? "" : "readonly"))}${field("Message", "body", draft.body, "textarea", "Editing clears approval. Review your saved text before approving again.", 'required maxlength="20000" rows="10" ' + (editable ? "" : "readonly"))}<div class="form-actions">${editable ? button("Reject draft", "reject", "danger", "close", `data-id="${esc(draft.id)}"`) : ""}${editable ? '<button type="submit" class="button primary">' + icon("check") + "Save changes</button>" : button("Close", "close-modal")}</div></form>${draft.state === "draft" ? `<div class="card-actions"><small class="muted">Approve only the currently saved version.</small>${button("Approve saved draft", "approve", "", "check", `data-id="${esc(draft.id)}"`)}</div>` : draft.state === "approved" ? `<div class="card-actions"><small class="muted">Synthetic demo receipt only.</small>${button("Send demo", "demo-send", "", "play", `data-id="${esc(draft.id)}"`)}</div>` : ""}`,
  );
}
function addLead() {
  openModal(
    "Save a new possibility.",
    `<form id="lead-form"><div class="field"><label for="pipeline">Opportunity type</label><select id="pipeline" name="pipeline"><option value="jobs" ${state.route !== "freelance" ? "selected" : ""}>Job or internship</option><option value="freelance" ${state.route === "freelance" ? "selected" : ""}>Freelance project</option></select></div>${field("Role or project title", "title", "", "text", "", 'required maxlength="200"')}${field("Company or client", "employer", "", "text", "", 'required maxlength="200"')}${field("Source URL", "source_url", "", "url", "Paste the original opportunity URL.", 'required maxlength="2000"')}${field("Location", "geography", "", "text", "", 'maxlength="200"')}${field("What makes this relevant?", "evidence", "", "textarea", "Use source facts you can verify.", 'maxlength="4000"')}${field("Contact email (optional)", "contact_email", "", "email", "", 'maxlength="254"')}<label class="checkbox-field"><input type="checkbox" name="contact_verified"><span>I personally verified this contact and its connection to the opportunity.</span></label><p class="read-only-note">Manually added opportunities never use demo sending. Draft preparation requires a verified contact.</p><div class="form-actions"><button class="button primary" type="submit">${icon("plus")}Save opportunity</button></div></form>`,
  );
}
function addPost() {
  openModal(
    "Keep an idea close.",
    `<form id="post-form">${field("LinkedIn post URL", "url", "", "url", "", 'required maxlength="2000"')}${field("Author (optional)", "author", "", "text", "", 'maxlength="200"')}${field("Post text", "text", "", "textarea", "Paste text you want to save. No content is fetched from LinkedIn.", 'required maxlength="10000" rows="8"')}<div class="form-actions"><button type="submit" class="button primary">${icon("check")}Save inspiration</button></div></form>`,
  );
}
function addRepo(repo = {}) {
  openModal(
    "Give your work some context.",
    `<form id="repo-form">${field("Repository URL", "url", repo.url || "", "url", "", 'required maxlength="2000"')}${field("Project name", "name", repo.name || "", "text", "", 'required maxlength="200"')}${field("Description", "description", repo.description || "", "textarea", "", 'maxlength="4000"')}${field("Languages", "languages", arr(repo.languages).join(", "), "text", "Separate languages with commas.", 'maxlength="1000"')}${field("Approved facts", "approved_facts", arr(repo.approved_facts).join("\n"), "textarea", "One fact per line. Save only claims you personally approve.", 'maxlength="10000"')}<label class="checkbox-field"><input type="checkbox" required name="approved"><span>I reviewed this metadata and approve the facts entered above for my local portfolio.</span></label><div class="form-actions"><button class="button primary" type="submit">${icon("check")}Save project</button></div></form>`,
  );
}
function activityModal() {
  const runs = arr(state.data?.runs);
  openModal(
    "The small steps add up.",
    `<p class="muted" style="font-size:12px">Run receipts reflect local demo processing. They do not represent live job discovery or live messages.</p>${
      runs.length
        ? `<div class="run-list">${runs
            .slice(0, 30)
            .map(
              (run) =>
                `<div class="receipt">${icon(run.state === "completed" ? "check" : "clock")}<div style="flex:1"><div class="card-top"><h3>${esc(displayState(run.pipeline))} · ${esc(displayState(run.state))}</h3>${pill("Demo run", "violet")}</div><p>${Number(run.fetched_count) || 0} checked · ${Number(run.eligible_count) || 0} eligible · ${Number(run.deduped_count) || 0} unique</p><small>${esc(dateTime(run.finished_at || run.started_at))} IST · ${esc(run.trigger)}</small>${run.failure_category ? `<p>${esc(run.failure_category)}</p>` : ""}</div></div>`,
            )
            .join("")}</div>`
        : emptyState(
            "Your first step is ready.",
            "Start a session or discover matches to create your first run receipt.",
          )
    }`,
  );
}
async function mutate(work, success, { close = false } = {}) {
  if (state.busy) return;
  state.busy = true;
  const controls = [
    ...app.querySelectorAll("[data-action],button[type=submit]"),
    ...modal.querySelectorAll("button"),
  ].filter((el) => el.tagName === "BUTTON");
  controls.forEach((el) => {
    el.disabled = true;
  });
  let result;
  try {
    result = await work();
    if (close && modal.open) closeModal();
    const refreshed = await refresh();
    if (success)
      toast(typeof success === "function" ? success(result) : success);
    if (!refreshed && state.token)
      toast(
        "Action completed, but the workspace could not refresh. Refresh before your next action.",
        true,
      );
    return result;
  } catch (error) {
    if (modal.open) modalError(error.message);
    else toast(error.message, true);
  } finally {
    state.busy = false;
    controls.forEach((el) => {
      if (el.isConnected) el.disabled = false;
    });
    app.querySelectorAll("[data-action],button[type=submit]").forEach((el) => {
      if (el.tagName === "BUTTON") el.disabled = false;
    });
  }
}
function navigate(route, filter = "all") {
  if (!Object.hasOwn(routes, route)) return;
  if (modal.open) closeModal();
  state.filter = filter;
  state.query = "";
  if (state.route === route) {
    renderShell();
    document.querySelector("#main")?.focus({ preventScroll: true });
  } else location.hash = route;
}
async function mailboxModal() {
  openModal(
    "Gmail, with clear boundaries.",
    `<p class="detail-content">Read explicitly tracked Gmail threads. Sending is disabled. Demo inbox messages remain separate.</p><form id="mailbox-track-form" style="margin-top:22px">${field("Gmail thread ID", "thread_id", "", "text", "Enter the hexadecimal Gmail thread ID you want to track.", 'required pattern="[a-fA-F0-9]+" maxlength="128"')}${field("Label (optional)", "label", "", "text", "", 'maxlength="200"')}<div class="form-actions"><button class="button" type="submit">${icon("plus")}Track thread</button>${button("Sync tracked threads", "mailbox-sync", "primary", "refresh")}</div></form><div id="tracked-threads" class="detail-section" role="status">Loading tracked threads…</div>`,
  );
  try {
    state.mailbox = await api("/v1/mailbox");
    const el = modal.querySelector("#tracked-threads");
    if (el)
      el.innerHTML = `<h3>Tracked threads</h3>${
        arr(state.mailbox.threads).length
          ? arr(state.mailbox.threads)
              .map(
                (thread) =>
                  `<p class="detail-content">${esc(thread.label || thread.id)}</p>`,
              )
              .join("")
          : '<p class="muted">No tracked threads yet.</p>'
      }`;
  } catch (error) {
    if (modal.open) modalError(error.message);
  }
}
const actionHandlers = {
  demo: () => login("careerpilot-demo-token"),
  refresh: async () => {
    const ok = await refresh();
    if (ok) toast("Workspace refreshed.");
  },
  logout: () => {
    ++refreshSequence;
    state.token = "";
    state.data = null;
    sessionStorage.removeItem("careerpilot_token");
    if (modal.open) closeModal();
    renderAuth();
  },
  navigate: (el) => navigate(el.dataset.route),
  menu: () => {
    document.querySelector(".sidebar")?.classList.add("open");
    document.querySelector(".mobile-scrim")?.classList.add("visible");
    document
      .querySelector(".menu-button")
      ?.setAttribute("aria-expanded", "true");
    syncNav();
    document.querySelector(".sidebar a")?.focus();
  },
  "close-nav": () => {
    document.querySelector(".sidebar")?.classList.remove("open");
    document.querySelector(".mobile-scrim")?.classList.remove("visible");
    document
      .querySelector(".menu-button")
      ?.setAttribute("aria-expanded", "false");
    syncNav();
    document.querySelector(".menu-button")?.focus();
  },
  "start-session": () =>
    mutate(
      () => api("/v1/session/start", "POST"),
      "Work session started. Demo checks run at your chosen interval.",
    ),
  "pause-session": () =>
    mutate(() => api("/v1/session/pause", "POST"), "Work session paused."),
  run: (el) =>
    mutate(
      async () => {
        const result = await api(`/v1/runs/${el.dataset.pipeline}`, "POST", {
          idempotency_key: crypto.randomUUID(),
          trigger: "manual",
        });
        if (result.state !== "completed")
          throw new Error(
            `Pipeline check failed: ${result.failure_category || result.state}. Review activity and retry later.`,
          );
        return result;
      },
      (result) =>
        `Demo check complete: ${Number(result.fetched_count) || 0} checked, ${Number(result.eligible_count) || 0} eligible.`,
    ),
  filter: (el) => {
    state.filter = el.dataset.value;
    renderShell();
  },
  "overview-tab": (el) => {
    state.filter = el.dataset.value;
    renderShell();
  },
  "lead-detail": (el) => leadDetail(el.dataset.id),
  "draft-detail": (el) => draftDetail(el.dataset.id),
  "add-lead": addLead,
  "prepare-draft": (el) =>
    mutate(
      () => api(`/v1/leads/${encodeURIComponent(el.dataset.id)}/draft`, "POST"),
      "Draft prepared. Review it in your draft queue.",
      { close: true },
    ),
  approve: (el) => {
    const draft = arr(state.data.drafts).find(
      (item) => item.id === el.dataset.id,
    );
    if (!draft) return;
    openModal(
      "Approve this exact draft?",
      `<p class="muted" style="font-size:12px">Review the saved version below. Approval never sends a message.</p><div class="detail-section"><h3>To</h3><p class="detail-content">${esc(draft.recipient)}</p></div><div class="detail-section"><h3>${esc(draft.subject)}</h3><p class="detail-content">${esc(draft.body)}</p></div><div class="form-actions">${button("Keep reviewing", "draft-detail", "", "edit", `data-id="${esc(draft.id)}"`)}${button("Approve exact draft", "confirm-approve", "primary", "check", `data-id="${esc(draft.id)}" data-revision="${Number(draft.revision)}"`)}</div>`,
    );
  },
  "confirm-approve": (el) =>
    mutate(
      () =>
        api(`/v1/drafts/${encodeURIComponent(el.dataset.id)}/approve`, "POST", {
          expected_revision: Number(el.dataset.revision),
        }),
      "Saved draft approved. No message was sent.",
      { close: true },
    ),
  "demo-send": (el) => {
    const draft = arr(state.data.drafts).find(
      (item) => item.id === el.dataset.id,
    );
    const lead = arr(state.data.leads).find(
      (item) => item.id === draft?.lead_id,
    );
    if (
      state.data.settings.mode !== "demo" ||
      !lead ||
      lead.source_kind === "manual" ||
      !/\.(test|example)$/i.test(String(draft?.recipient))
    ) {
      toast(
        "Demo sending accepts synthetic .test or .example contacts only. This draft cannot be sent.",
        true,
      );
      return;
    }
    openModal(
      "Record a synthetic demo send?",
      `<p class="detail-content">This creates a demo receipt for <strong>${esc(draft.recipient)}</strong>. No email is delivered. Live sending is disabled.</p><div class="form-actions">${button("Cancel", "close-modal")}${button("Record demo send", "confirm-demo-send", "primary", "check", `data-id="${esc(draft.id)}"`)}</div>`,
    );
  },
  "confirm-demo-send": (el) =>
    mutate(
      () =>
        api(`/v1/drafts/${encodeURIComponent(el.dataset.id)}/enqueue`, "POST", {
          idempotency_key: crypto.randomUUID(),
        }),
      "Synthetic demo receipt recorded. No email delivered.",
      { close: true },
    ),
  reject: (el) => {
    openModal(
      "Leave this draft behind?",
      `<p class="detail-content">This marks the draft as rejected. It will remain in your history.</p><div class="form-actions">${button("Keep reviewing", "draft-detail", "", "edit", `data-id="${esc(el.dataset.id)}"`)}${button("Reject draft", "confirm-reject", "danger", "close", `data-id="${esc(el.dataset.id)}"`)}</div>`,
    );
  },
  "confirm-reject": (el) =>
    mutate(
      () =>
        api(`/v1/drafts/${encodeURIComponent(el.dataset.id)}/reject`, "POST"),
      "Draft rejected.",
      { close: true },
    ),
  "message-detail": (el) => {
    const message = arr(state.data.inbox).find(
      (item) => item.id === el.dataset.id,
    );
    if (!message) return;
    openModal(
      displayState(message.classification),
      `<div class="card-top">${pill(message.source_kind === "gmail" ? "Gmail · read-only" : "Demo message", "violet")}<small class="muted">${esc(dateTime(message.received_at))} IST</small></div><p class="detail-content" style="margin:24px 0">${esc(message.safe_preview)}</p><div class="read-only-note">This is a safe preview. No reply is sent from this workspace.</div>${message.lead_id ? `<div class="form-actions">${button("View opportunity", "lead-detail", "", "arrow", `data-id="${esc(message.lead_id)}"`)}</div>` : ""}`,
    );
  },
  "add-post": addPost,
  "add-repo": () => addRepo(),
  "post-detail": (el) => {
    const post = arr(state.data.posts).find(
      (item) => item.id === el.dataset.id,
    );
    if (post)
      openModal(
        post.author || "Saved inspiration",
        `<p class="detail-content">${esc(post.text)}</p><div class="form-actions">${externalLink(post.url, "View original")}</div>`,
      );
  },
  "repo-detail": (el) => {
    const repo = arr(state.data.portfolio).find(
      (item) => item.id === el.dataset.id,
    );
    if (repo)
      openModal(
        repo.name,
        `<p class="detail-content">${esc(repo.description)}</p><div class="detail-section"><h3>Approved facts</h3><ul class="facts">${arr(
          repo.approved_facts,
        )
          .map((fact) => `<li>${esc(fact)}</li>`)
          .join(
            "",
          )}</ul></div><div class="form-actions">${externalLink(repo.url, "View repository")}</div>`,
      );
  },
  "import-github": () =>
    openModal(
      "Bring your public work together.",
      `<form id="github-import-form">${field("GitHub username", "owner", "", "text", "Reads public repository metadata only. Does not change repositories.", 'required pattern="[a-zA-Z0-9-]{1,39}" maxlength="39"')}<div class="form-actions"><button class="button primary" type="submit">${icon("github")}Preview repositories</button></div></form>`,
    ),
  "import-repo": (el) =>
    addRepo(state.githubPreview[Number(el.dataset.index)] || {}),
  "activate-resume": (el) =>
    mutate(
      () =>
        api(
          `/v1/profile/resumes/${encodeURIComponent(el.dataset.id)}/activate`,
          "POST",
        ),
      "Active résumé updated.",
    ),
  activity: activityModal,
  "close-modal": closeModal,
  mailbox: mailboxModal,
  "mailbox-sync": () =>
    mutate(
      () => api("/v1/mailbox/sync", "POST"),
      (result) =>
        `Gmail read-only sync: ${Number(result.imported) || 0} imported, ${Number(result.matched) || 0} matched, ${arr(result.failures).length} failures.`,
      { close: true },
    ),
};
document.addEventListener("click", (event) => {
  const el = event.target.closest("[data-action]");
  if (!el || el.disabled || !actionHandlers[el.dataset.action]) return;
  event.preventDefault();
  if (
    state.busy &&
    !["close-modal", "close-nav", "menu"].includes(el.dataset.action)
  )
    return;
  Promise.resolve(actionHandlers[el.dataset.action](el)).catch((error) => {
    if (modal.open) modalError(error.message);
    else toast(error.message, true);
  });
});
const split = (value) =>
  String(value || "")
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean);
const lines = (value) =>
  String(value || "")
    .split("\n")
    .map((value) => value.trim())
    .filter(Boolean);
document.addEventListener("submit", async (event) => {
  const form = event.target;
  if (!(form instanceof HTMLFormElement)) return;
  event.preventDefault();
  const values = Object.fromEntries(new FormData(form));
  if (form.id === "auth-form") {
    await login(String(values.token || "").trim());
    return;
  }
  if (form.id === "global-search") {
    state.query = String(values.search || "").trim();
    state.filter = "all";
    if (state.route === "jobs") renderShell();
    else {
      state.route = "jobs";
      history.pushState(null, "", "#jobs");
      renderShell();
    }
    return;
  }
  if (state.busy) return;
  if (form.id === "profile-form") {
    const body = {
      display_name: String(values.display_name).trim(),
      location: String(values.location || "").trim() || null,
      roles: split(values.roles),
      preferred_geography: split(values.preferred_geography),
      freelance_services: split(values.freelance_services),
      skills: split(values.skills),
      work_samples: lines(values.work_samples),
    };
    body.graduation_year = values.graduation_year
      ? Number(values.graduation_year)
      : null;
    await mutate(() => api("/v1/profile", "PUT", body), "Profile saved.");
  } else if (form.id === "preferences-form")
    await mutate(
      () =>
        api("/v1/preferences", "PUT", {
          jobs_daily_cap: Number(values.jobs_daily_cap),
          freelance_daily_cap: Number(values.freelance_daily_cap),
          auto_jobs_requested: values.auto_jobs_requested === "on",
          auto_freelance_requested: values.auto_freelance_requested === "on",
          live_enabled: false,
        }),
      "Preferences saved. Live sending stays disabled.",
    );
  else if (form.id === "resume-form") {
    const file = values.resume;
    if (!(file instanceof File) || !file.size) {
      toast("Choose a PDF to upload.", true);
      return;
    }
    if (
      file.size > 10 * 1024 * 1024 ||
      !file.name.toLowerCase().endsWith(".pdf")
    ) {
      toast("Choose a PDF no larger than 10 MiB.", true);
      return;
    }
    await mutate(
      () => api("/v1/resumes", "POST", file),
      "Résumé uploaded to private local storage.",
    );
  } else if (form.id === "lead-form") {
    const body = {
      ...values,
      contact_verified: values.contact_verified === "on",
    };
    if (!body.contact_email) delete body.contact_email;
    await mutate(() => api("/v1/leads", "POST", body), "Opportunity saved.", {
      close: true,
    });
  } else if (form.id === "draft-form")
    await mutate(
      () =>
        api(`/v1/drafts/${encodeURIComponent(form.dataset.id)}`, "PATCH", {
          recipient: values.recipient,
          subject: values.subject,
          body: values.body,
        }),
      "Changes saved. Previous approval cleared.",
      { close: true },
    );
  else if (form.id === "post-form")
    await mutate(
      () => api("/v1/posts", "POST", values),
      "Inspiration saved locally.",
      { close: true },
    );
  else if (form.id === "repo-form") {
    const { approved, ...body } = values;
    body.languages = split(body.languages);
    body.approved_facts = lines(body.approved_facts);
    await mutate(
      () => api("/v1/portfolio", "POST", body),
      "Project and approved facts saved.",
      { close: true },
    );
  } else if (form.id === "github-import-form")
    await mutate(
      async () => {
        const result = await api("/v1/connectors/github/import", "POST", {
          owner: values.owner,
        });
        state.githubPreview = arr(result.items);
        return result;
      },
      (result) =>
        `${arr(result.items).length} public repositories ready to review.`,
      { close: true },
    );
  else if (form.id === "mailbox-track-form") {
    const result = await mutate(
      () => api("/v1/mailbox/track", "POST", values),
      "Gmail thread tracked for read-only sync.",
    );
    if (result) await mailboxModal();
  }
});
document.addEventListener("change", (event) => {
  if (event.target.id === "interval-select")
    mutate(
      () =>
        api("/v1/session", "PUT", {
          interval_minutes: Number(event.target.value),
        }),
      "Work session interval updated.",
    );
});
let searchTimer;
document.addEventListener("input", (event) => {
  if (event.target.id !== "list-search") return;
  const cursor = event.target.selectionStart;
  state.query = event.target.value;
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    document.querySelector("#main").innerHTML = pageView();
    const input = document.querySelector("#list-search");
    input?.focus({ preventScroll: true });
    if (input) input.setSelectionRange(cursor, cursor);
  }, 180);
});
window.addEventListener("hashchange", () => {
  state.route = readRoute();
  state.filter = "all";
  state.query = "";
  if (state.token && state.data) {
    renderShell();
    document.querySelector("#main")?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }
});
window.addEventListener("popstate", () => {
  state.route = readRoute();
  if (state.token && state.data) renderShell();
});
window.addEventListener("offline", () => {
  state.error =
    "You are offline. Local workspace may be unavailable until your connection returns.";
  if (state.data) renderShell();
});
document.addEventListener("keydown", (event) => {
  const sidebar = document.querySelector(".sidebar.open");
  if (
    event.key !== "Tab" ||
    !sidebar ||
    !matchMedia("(max-width:720px)").matches
  )
    return;
  const items = [...sidebar.querySelectorAll("a,button")].filter(
    (el) => !el.disabled,
  );
  const first = items[0],
    last = items.at(-1);
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last?.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first?.focus();
  }
});
modal.addEventListener("click", (event) => {
  if (event.target === modal) {
    const bounds = modal.getBoundingClientRect();
    if (
      event.clientX < bounds.left ||
      event.clientX > bounds.right ||
      event.clientY < bounds.top ||
      event.clientY > bounds.bottom
    )
      closeModal();
  }
});
modal.addEventListener("close", () => {
  if (modalTrigger?.isConnected) modalTrigger.focus({ preventScroll: true });
  else document.querySelector("#main")?.focus({ preventScroll: true });
});
document.addEventListener("keydown", (event) => {
  if (
    event.key === "/" &&
    !modal.open &&
    !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)
  ) {
    const input = document.querySelector("#global-search input");
    if (input) {
      event.preventDefault();
      input.focus();
    }
  }
  if (event.key === "Escape" && document.querySelector(".sidebar.open"))
    actionHandlers["close-nav"]();
  if (
    ["ArrowRight", "ArrowLeft"].includes(event.key) &&
    document.activeElement.getAttribute("role") === "tab"
  ) {
    event.preventDefault();
    const next = document.activeElement.parentElement.querySelector(
      '[aria-selected="false"]',
    );
    if (next) {
      state.filter = next.dataset.value;
      renderShell();
      document.querySelector(`.tab[data-value="${state.filter}"]`)?.focus();
    }
  }
});
setInterval(() => {
  const editing = document.activeElement?.matches("input,textarea,select");
  if (
    state.token &&
    state.data &&
    !state.busy &&
    !modal.open &&
    !editing &&
    !document.querySelector(".sidebar.open") &&
    !document.hidden
  )
    refresh();
}, 15000);
if (state.token) refresh({ initial: true });
else renderAuth();
