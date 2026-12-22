import { siteConfig } from "./data/site-config.js";

const API_ORIGIN = (siteConfig.apiBaseUrl || window.location.origin).replace(/\/+$/, "");
const API_PREFIX = "/api/v1/admin";
const PAGE_SIZE = 25;

const loginPanel = document.querySelector("#login-panel");
const loginForm = document.querySelector("#login-form");
const loginStatus = document.querySelector("#login-status");
const dashboard = document.querySelector("#admin-dashboard");
const dashboardStatus = document.querySelector("#dashboard-status");
const sessionTools = document.querySelector("#admin-session");
const adminIdentity = document.querySelector("#admin-identity");
const csrfToken = { value: "" };
const state = {
  authenticated: false,
  projects: { items: [], page: 1, pageSize: PAGE_SIZE, total: 0, totalPages: 0, loading: false },
  skills: { items: [], page: 1, pageSize: PAGE_SIZE, total: 0, totalPages: 0, loading: false },
  messages: {
    items: [],
    page: 1,
    pageSize: PAGE_SIZE,
    total: 0,
    totalPages: 0,
    loading: false,
    filter: "all",
  },
};

class AdminApiError extends Error {
  constructor(message, statusCode = null) {
    super(message);
    this.name = "AdminApiError";
    this.status = statusCode;
  }
}

function setStatus(element, message, isError = false) {
  element.textContent = message;
  element.setAttribute("role", isError ? "alert" : "status");
  element.setAttribute("aria-live", isError ? "assertive" : "polite");
}

function expireAdminSession(message = "Your session expired. Sign in again.", isError = true) {
  csrfToken.value = "";
  state.authenticated = false;
  loginPanel.hidden = false;
  dashboard.hidden = true;
  sessionTools.hidden = true;
  setStatus(loginStatus, message, isError);
  loginForm.elements.namedItem("password").value = "";
}

function formatApiError(body, statusCode) {
  if (Array.isArray(body?.errors) && body.errors.length > 0) {
    return body.errors.map((error) => error.message).join(" ");
  }
  if (typeof body?.detail === "string") {
    return body.detail;
  }
  if (statusCode === 429) {
    return "Too many sign-in attempts. Wait before trying again.";
  }
  return `The request failed (HTTP ${statusCode}). Please try again.`;
}

async function api(path, { method = "GET", payload, csrf = false } = {}) {
  const headers = { Accept: "application/json" };
  if (payload !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  if (csrf) {
    headers["X-CSRF-Token"] = csrfToken.value;
  }

  let response;
  try {
    response = await fetch(new URL(`${API_PREFIX}${path}`, `${API_ORIGIN}/`), {
      method,
      credentials: "include",
      cache: "no-store",
      headers,
      body: payload === undefined ? undefined : JSON.stringify(payload),
    });
  } catch {
    throw new AdminApiError("Could not reach the portfolio API. Check the connection and retry.");
  }

  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    if (response.status === 401 && state.authenticated && path !== "/auth/login") {
      expireAdminSession();
    }
    throw new AdminApiError(formatApiError(body, response.status), response.status);
  }
  return body;
}

function createElement(tagName, className = "", text = "") {
  const element = document.createElement(tagName);
  if (className) {
    element.className = className;
  }
  if (text) {
    element.textContent = text;
  }
  return element;
}

function createNotice(title, description, retry) {
  const notice = createElement("div", "admin-notice");
  notice.setAttribute("role", "status");
  notice.append(
    createElement("h3", "admin-notice__title", title),
    createElement("p", "admin-notice__copy", description),
  );
  if (retry) {
    const button = createElement("button", "admin-button admin-button--quiet", "Retry");
    button.type = "button";
    button.addEventListener("click", retry);
    notice.append(button);
  }
  return notice;
}

function createActionButton(label, action, id, variant = "quiet") {
  const button = createElement(
    "button",
    `admin-button admin-button--${variant}`,
    label,
  );
  button.type = "button";
  button.dataset.action = action;
  button.dataset.id = String(id);
  return button;
}

function formatDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Date unavailable" : date.toLocaleString();
}

function getCollectionStatus(collection, label) {
  if (collection.total === 0) {
    return `No ${label} to show`;
  }
  const first = (collection.page - 1) * collection.pageSize + 1;
  const last = Math.min(collection.page * collection.pageSize, collection.total);
  return `${first}–${last} of ${collection.total} · Page ${collection.page} of ${collection.totalPages}`;
}

function setPagerLoading(pager) {
  pager.querySelectorAll("button[data-page]").forEach((button) => {
    if (!button.disabled) {
      button.setAttribute("aria-disabled", "true");
    }
  });
}

function renderPager(kind, label) {
  const collection = state[kind];
  const pager = document.querySelector(`#${kind.slice(0, -1)}-pager`);
  if (!pager) {
    return;
  }
  pager.hidden = collection.totalPages <= 1;
  pager.querySelector("[data-page-status]").textContent = getCollectionStatus(collection, label);
  const previous = pager.querySelector('[data-page="previous"]');
  const next = pager.querySelector('[data-page="next"]');
  previous.disabled = collection.page <= 1 || collection.total === 0;
  next.disabled = collection.page >= collection.totalPages || collection.total === 0;
  previous.removeAttribute("aria-disabled");
  next.removeAttribute("aria-disabled");
}

function bindPager(kind, label, loadPage) {
  const pager = document.querySelector(`#${kind.slice(0, -1)}-pager`);
  pager.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-page]");
    const collection = state[kind];
    if (!button || collection.loading) {
      return;
    }
    if (button.dataset.page === "previous" && collection.page > 1) {
      loadPage(collection.page - 1);
    } else if (button.dataset.page === "next" && collection.page < collection.totalPages) {
      loadPage(collection.page + 1);
    }
  });
  renderPager(kind, label);
}

function renderStats(stats) {
  const grid = document.querySelector("#stats-grid");
  const items = [
    ["Projects", stats.total_projects, `${stats.published_projects} published`],
    ["Skills", stats.total_skills, `${stats.published_skills} published`],
    ["Messages", stats.total_messages, `${stats.unread_messages} unread`],
  ];
  const fragment = document.createDocumentFragment();
  items.forEach(([label, value, detail]) => {
    const card = createElement("article", "stat-card");
    card.append(
      createElement("p", "stat-card__label", label),
      createElement("p", "stat-card__value", String(value)),
      createElement("p", "admin-item__meta", detail),
    );
    fragment.append(card);
  });
  grid.replaceChildren(fragment);
}

async function loadStats() {
  const grid = document.querySelector("#stats-grid");
  try {
    renderStats(await api("/stats"));
    return true;
  } catch (error) {
    if (error.status !== 401) {
      grid.replaceChildren(createNotice("Statistics unavailable", error.message, loadStats));
    }
    return false;
  }
}

function renderProjects() {
  const list = document.querySelector("#project-list");
  if (state.projects.items.length === 0) {
    list.replaceChildren(createNotice("No projects", "Create a project to begin managing your portfolio."));
    renderPager("projects", "projects");
    return;
  }

  const fragment = document.createDocumentFragment();
  state.projects.items.forEach((project) => {
    const item = createElement("article", "admin-item");
    const main = createElement("div", "admin-item__main");
    const status = createElement(
      "span",
      `admin-badge ${project.is_published ? "admin-badge--published" : "admin-badge--draft"}`,
      project.is_published ? "Published" : "Draft",
    );
    main.append(
      createElement("h3", "admin-item__title", project.name),
      createElement(
        "p",
        "admin-item__meta",
        `${project.slug} · ${project.categories.join(" / ")} · Order ${project.display_order}`,
      ),
      status,
    );
    const actions = createElement("div", "admin-item__actions");
    actions.append(
      createActionButton("Edit", "edit-project", project.id),
      createActionButton(
        project.is_published ? "Unpublish" : "Publish",
        "toggle-project",
        project.id,
      ),
    );
    item.append(main, actions);
    fragment.append(item);
  });
  list.replaceChildren(fragment);
  renderPager("projects", "projects");
}

function showProjectEditor(project = null) {
  const editor = document.querySelector("#project-editor");
  const form = document.querySelector("#project-form");
  form.reset();
  form.elements.namedItem("id").value = project?.id ?? "";
  document.querySelector("#project-form-title").textContent = project
    ? `Edit ${project.name}`
    : "Create project";
  setStatus(document.querySelector("#project-form-status"), "");

  if (project) {
    [
      "name",
      "slug",
      "description",
      "status",
      "problem",
      "solution",
      "architecture",
      "image_url",
      "github_url",
      "live_demo_url",
      "display_order",
    ].forEach((field) => {
      form.elements.namedItem(field).value = project[field] ?? "";
    });
    ["categories", "technology_tags", "features", "challenges"].forEach((field) => {
      form.elements.namedItem(field).value = project[field].join("\n");
    });
    form.elements.namedItem("is_published").checked = project.is_published;
  } else {
    form.elements.namedItem("display_order").value = "0";
  }

  editor.hidden = false;
  form.elements.namedItem("name").focus();
}

function projectPayload(form) {
  const value = (name) => form.elements.namedItem(name).value.trim();
  const lines = (name) => value(name).split(/\r?\n/).map((item) => item.trim()).filter(Boolean);
  const payload = {
    name: value("name"),
    slug: value("slug"),
    description: value("description"),
    status: value("status"),
    categories: lines("categories"),
    technology_tags: lines("technology_tags"),
    features: lines("features"),
    problem: value("problem"),
    solution: value("solution"),
    architecture: value("architecture"),
    challenges: lines("challenges"),
    image_url: value("image_url") || null,
    github_url: value("github_url") || null,
    live_demo_url: value("live_demo_url") || null,
    display_order: Number(value("display_order")),
    is_published: form.elements.namedItem("is_published").checked,
  };
  return payload;
}

async function loadProjects(page = state.projects.page) {
  const collection = state.projects;
  const list = document.querySelector("#project-list");
  collection.loading = true;
  setPagerLoading(document.querySelector("#project-pager"));
  list.replaceChildren(createNotice("Loading projects", "Fetching portfolio content."));
  try {
    const response = await api(`/projects?page=${page}&page_size=${PAGE_SIZE}`);
    if (response.total_pages > 0 && page > response.total_pages) {
      collection.loading = false;
      return loadProjects(response.total_pages);
    }
    Object.assign(collection, {
      items: response.items,
      page: response.page,
      pageSize: response.page_size,
      total: response.total,
      totalPages: response.total_pages,
    });
    renderProjects();
    return true;
  } catch (error) {
    if (error.status !== 401) {
      list.replaceChildren(createNotice("Projects unavailable", error.message, () => loadProjects(page)));
    }
    return false;
  } finally {
    collection.loading = false;
    if (!list.querySelector(".admin-notice")) {
      renderPager("projects", "projects");
    } else {
      document.querySelector("#project-pager").querySelectorAll("[aria-disabled]").forEach(
        (button) => button.removeAttribute("aria-disabled"),
      );
    }
  }
}

async function submitProject(event) {
  event.preventDefault();
  const form = event.currentTarget;
  if (!form.reportValidity()) {
    return;
  }
  const id = form.elements.namedItem("id").value;
  const button = form.querySelector('button[type="submit"]');
  const statusElement = document.querySelector("#project-form-status");
  button.disabled = true;
  setStatus(statusElement, "Saving project…");
  try {
    await api(id ? `/projects/${id}` : "/projects", {
      method: id ? "PATCH" : "POST",
      payload: projectPayload(form),
      csrf: true,
    });
    document.querySelector("#project-editor").hidden = true;
    setStatus(dashboardStatus, "Project saved.");
    await Promise.all([loadProjects(state.projects.page), loadStats(), loadCategories()]);
  } catch (error) {
    setStatus(statusElement, error.message, true);
  } finally {
    button.disabled = false;
  }
}

async function handleProjectAction(event) {
  const button = event.target.closest("button[data-action]");
  if (!button) {
    return;
  }
  const project = state.projects.items.find((item) => item.id === Number(button.dataset.id));
  if (!project) {
    return;
  }
  if (button.dataset.action === "edit-project") {
    showProjectEditor(project);
    return;
  }
  if (button.dataset.action === "toggle-project") {
    button.disabled = true;
    try {
      await api(`/projects/${project.id}`, {
        method: "PATCH",
        payload: { is_published: !project.is_published },
        csrf: true,
      });
      await Promise.all([loadProjects(state.projects.page), loadStats()]);
    } catch (error) {
      setStatus(dashboardStatus, error.message, true);
    } finally {
      button.disabled = false;
    }
  }
}

function renderSkills() {
  const list = document.querySelector("#skill-list");
  if (state.skills.items.length === 0) {
    list.replaceChildren(createNotice("No skills", "Add skills and assign them to a category."));
    renderPager("skills", "skills");
    return;
  }

  const fragment = document.createDocumentFragment();
  state.skills.items.forEach((skill) => {
    const item = createElement("article", "admin-item");
    const main = createElement("div", "admin-item__main");
    main.append(
      createElement("h3", "admin-item__title", skill.name),
      createElement(
        "p",
        "admin-item__meta",
        `${skill.category} · Order ${skill.display_order}`,
      ),
      createElement(
        "span",
        `admin-badge ${skill.is_published ? "admin-badge--published" : "admin-badge--draft"}`,
        skill.is_published ? "Published" : "Draft",
      ),
    );
    const actions = createElement("div", "admin-item__actions");
    actions.append(
      createActionButton("Edit", "edit-skill", skill.id),
      createActionButton(
        skill.is_published ? "Unpublish" : "Publish",
        "toggle-skill",
        skill.id,
      ),
    );
    item.append(main, actions);
    fragment.append(item);
  });
  list.replaceChildren(fragment);
  renderPager("skills", "skills");
}

function renderCategories(categories) {
  const list = document.querySelector("#category-list");
  const datalist = document.querySelector("#skill-category-options");
  list.replaceChildren();
  datalist.replaceChildren();
  if (categories.length === 0) {
    list.append(createElement("p", "admin-muted", "Categories will appear when you add a skill or project."));
    return;
  }
  const fragment = document.createDocumentFragment();
  categories.forEach((category) => {
    const chip = createElement("span", "category-chip", category);
    const option = document.createElement("option");
    option.value = category;
    fragment.append(chip);
    datalist.append(option);
  });
  list.append(fragment);
}

async function loadCategories() {
  const list = document.querySelector("#category-list");
  try {
    renderCategories(await api("/skills/categories"));
    return true;
  } catch (error) {
    if (error.status !== 401) {
      list.replaceChildren(createNotice("Categories unavailable", error.message, loadCategories));
    }
    return false;
  }
}

function showSkillEditor(skill = null) {
  const editor = document.querySelector("#skill-editor");
  const form = document.querySelector("#skill-form");
  form.reset();
  form.elements.namedItem("id").value = skill?.id ?? "";
  document.querySelector("#skill-form-title").textContent = skill
    ? `Edit ${skill.name}`
    : "Create skill";
  setStatus(document.querySelector("#skill-form-status"), "");
  if (skill) {
    ["name", "category", "description", "display_order"].forEach((field) => {
      form.elements.namedItem(field).value = skill[field];
    });
    form.elements.namedItem("is_published").checked = skill.is_published;
  } else {
    form.elements.namedItem("display_order").value = "0";
  }
  editor.hidden = false;
  form.elements.namedItem("name").focus();
}

function skillPayload(form) {
  const value = (name) => form.elements.namedItem(name).value.trim();
  return {
    name: value("name"),
    category: value("category"),
    description: value("description"),
    display_order: Number(value("display_order")),
    is_published: form.elements.namedItem("is_published").checked,
  };
}

async function loadSkills(page = state.skills.page) {
  const collection = state.skills;
  const list = document.querySelector("#skill-list");
  collection.loading = true;
  setPagerLoading(document.querySelector("#skill-pager"));
  list.replaceChildren(createNotice("Loading skills", "Fetching skill categories."));
  try {
    const response = await api(`/skills?page=${page}&page_size=${PAGE_SIZE}`);
    if (response.total_pages > 0 && page > response.total_pages) {
      collection.loading = false;
      return loadSkills(response.total_pages);
    }
    Object.assign(collection, {
      items: response.items,
      page: response.page,
      pageSize: response.page_size,
      total: response.total,
      totalPages: response.total_pages,
    });
    renderSkills();
    return true;
  } catch (error) {
    if (error.status !== 401) {
      list.replaceChildren(createNotice("Skills unavailable", error.message, () => loadSkills(page)));
    }
    return false;
  } finally {
    collection.loading = false;
    if (!list.querySelector(".admin-notice")) {
      renderPager("skills", "skills");
    } else {
      document.querySelector("#skill-pager").querySelectorAll("[aria-disabled]").forEach(
        (button) => button.removeAttribute("aria-disabled"),
      );
    }
  }
}

async function submitSkill(event) {
  event.preventDefault();
  const form = event.currentTarget;
  if (!form.reportValidity()) {
    return;
  }
  const id = form.elements.namedItem("id").value;
  const button = form.querySelector('button[type="submit"]');
  const statusElement = document.querySelector("#skill-form-status");
  button.disabled = true;
  setStatus(statusElement, "Saving skill…");
  try {
    await api(id ? `/skills/${id}` : "/skills", {
      method: id ? "PATCH" : "POST",
      payload: skillPayload(form),
      csrf: true,
    });
    document.querySelector("#skill-editor").hidden = true;
    setStatus(dashboardStatus, "Skill saved.");
    await Promise.all([loadSkills(state.skills.page), loadCategories(), loadStats()]);
  } catch (error) {
    setStatus(statusElement, error.message, true);
  } finally {
    button.disabled = false;
  }
}

async function handleSkillAction(event) {
  const button = event.target.closest("button[data-action]");
  if (!button) {
    return;
  }
  const skill = state.skills.items.find((item) => item.id === Number(button.dataset.id));
  if (!skill) {
    return;
  }
  if (button.dataset.action === "edit-skill") {
    showSkillEditor(skill);
    return;
  }
  if (button.dataset.action === "toggle-skill") {
    button.disabled = true;
    try {
      await api(`/skills/${skill.id}`, {
        method: "PATCH",
        payload: { is_published: !skill.is_published },
        csrf: true,
      });
      await Promise.all([loadSkills(state.skills.page), loadStats()]);
    } catch (error) {
      setStatus(dashboardStatus, error.message, true);
    } finally {
      button.disabled = false;
    }
  }
}

function renderMessages() {
  const list = document.querySelector("#message-list");
  if (state.messages.items.length === 0) {
    list.replaceChildren(createNotice("No messages", "New contact messages will appear here."));
    renderPager("messages", "messages");
    return;
  }

  const fragment = document.createDocumentFragment();
  state.messages.items.forEach((message) => {
    const item = createElement("article", "admin-item");
    const main = createElement("div", "admin-item__main");
    main.append(
      createElement("h3", "admin-item__title", message.subject),
      createElement(
        "p",
        "admin-item__meta",
        `${message.name} · ${message.email} · ${formatDate(message.created_at)}`,
      ),
      createElement(
        "span",
        `admin-badge ${message.is_read ? "" : "admin-badge--draft"}`,
        message.is_read ? "Read" : "Unread",
      ),
    );
    const details = createElement("details", "admin-item__details");
    details.append(
      createElement("summary", "", "View message"),
      createElement("p", "", message.message),
    );
    const actions = createElement("div", "admin-item__actions");
    actions.append(
      createActionButton(
        message.is_read ? "Mark unread" : "Mark read",
        "toggle-message",
        message.id,
      ),
      createActionButton("Delete", "delete-message", message.id),
    );
    item.append(main, actions, details);
    fragment.append(item);
  });
  list.replaceChildren(fragment);
  renderPager("messages", "messages");
}

async function loadMessages(page = state.messages.page) {
  const collection = state.messages;
  const list = document.querySelector("#message-list");
  collection.loading = true;
  setPagerLoading(document.querySelector("#message-pager"));
  list.replaceChildren(createNotice("Loading messages", "Fetching private contact messages."));
  const filter = collection.filter === "all" ? "" : `&is_read=${collection.filter === "read"}`;
  try {
    const response = await api(`/messages?page=${page}&page_size=${PAGE_SIZE}${filter}`);
    if (response.total_pages > 0 && page > response.total_pages) {
      collection.loading = false;
      return loadMessages(response.total_pages);
    }
    Object.assign(collection, {
      items: response.items,
      page: response.page,
      pageSize: response.page_size,
      total: response.total,
      totalPages: response.total_pages,
    });
    renderMessages();
    return true;
  } catch (error) {
    if (error.status !== 401) {
      list.replaceChildren(createNotice("Messages unavailable", error.message, () => loadMessages(page)));
    }
    return false;
  } finally {
    collection.loading = false;
    if (!list.querySelector(".admin-notice")) {
      renderPager("messages", "messages");
    } else {
      document.querySelector("#message-pager").querySelectorAll("[aria-disabled]").forEach(
        (button) => button.removeAttribute("aria-disabled"),
      );
    }
  }
}

async function handleMessageAction(event) {
  const button = event.target.closest("button[data-action]");
  if (!button) {
    return;
  }
  const message = state.messages.items.find((item) => item.id === Number(button.dataset.id));
  if (!message) {
    return;
  }
  button.disabled = true;
  try {
    if (button.dataset.action === "delete-message") {
      if (!window.confirm("Permanently delete this contact message?")) {
        return;
      }
      await api(`/messages/${message.id}`, { method: "DELETE", csrf: true });
    } else if (button.dataset.action === "toggle-message") {
      await api(`/messages/${message.id}`, {
        method: "PATCH",
        payload: { is_read: !message.is_read },
        csrf: true,
      });
    } else {
      return;
    }
    await Promise.all([loadMessages(state.messages.page), loadStats()]);
  } catch (error) {
    setStatus(dashboardStatus, error.message, true);
  } finally {
    button.disabled = false;
  }
}

async function refreshDashboard() {
  setStatus(dashboardStatus, "Refreshing dashboard…");
  const results = await Promise.all([
    loadStats(),
    loadProjects(1),
    loadSkills(1),
    loadCategories(),
    loadMessages(1),
  ]);
  if (state.authenticated) {
    setStatus(
      dashboardStatus,
      results.every(Boolean) ? "Dashboard is up to date." : "Some sections could not be refreshed. Retry the affected section.",
      results.some((result) => !result),
    );
  }
}

async function showDashboard(profile) {
  csrfToken.value = profile.csrf_token;
  state.authenticated = true;
  adminIdentity.textContent = profile.email;
  loginPanel.hidden = true;
  dashboard.hidden = false;
  sessionTools.hidden = false;
  setStatus(loginStatus, "");
  await refreshDashboard();
}

async function submitLogin(event) {
  event.preventDefault();
  if (!loginForm.reportValidity()) {
    return;
  }
  const button = loginForm.querySelector('button[type="submit"]');
  button.disabled = true;
  setStatus(loginStatus, "Signing in…");
  try {
    const payload = {
      email: loginForm.elements.namedItem("email").value.trim(),
      password: loginForm.elements.namedItem("password").value,
    };
    const profile = await api("/auth/login", { method: "POST", payload });
    loginForm.elements.namedItem("password").value = "";
    await showDashboard(profile);
  } catch (error) {
    setStatus(loginStatus, error.message, true);
  } finally {
    button.disabled = false;
  }
}

async function signOut() {
  const button = document.querySelector("#logout-button");
  button.disabled = true;
  try {
    await api("/auth/logout", { method: "POST", csrf: true });
    expireAdminSession("Signed out.", false);
  } catch (error) {
    setStatus(dashboardStatus, error.message, true);
  } finally {
    button.disabled = false;
  }
}

function initializeEditors() {
  document.querySelector("#new-project-button").addEventListener("click", () => showProjectEditor());
  document.querySelector("#new-skill-button").addEventListener("click", () => showSkillEditor());
  document.querySelector("#project-form").addEventListener("submit", submitProject);
  document.querySelector("#skill-form").addEventListener("submit", submitSkill);
  document.querySelector("#project-list").addEventListener("click", handleProjectAction);
  document.querySelector("#skill-list").addEventListener("click", handleSkillAction);
  document.querySelector("#message-list").addEventListener("click", handleMessageAction);
  document.querySelectorAll("[data-cancel-editor]").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelector(`#${button.dataset.cancelEditor}-editor`).hidden = true;
    });
  });
  document.querySelector("#message-filter").addEventListener("change", (event) => {
    state.messages.filter = event.currentTarget.value;
    loadMessages(1);
  });
  document.querySelector("#refresh-button").addEventListener("click", refreshDashboard);
  document.querySelector("#logout-button").addEventListener("click", signOut);
  bindPager("projects", "projects", loadProjects);
  bindPager("skills", "skills", loadSkills);
  bindPager("messages", "messages", loadMessages);
}

async function initialize() {
  loginForm.addEventListener("submit", submitLogin);
  initializeEditors();
  try {
    const profile = await api("/auth/me");
    await showDashboard(profile);
  } catch (error) {
    if (error.status !== 401) {
      setStatus(loginStatus, error.message, true);
    }
  }
}

initialize();
