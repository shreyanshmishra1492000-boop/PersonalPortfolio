import { siteConfig } from "./data/site-config.js";

const API_BASE_URL = (siteConfig.apiBaseUrl || window.location.origin).replace(/\/+$/, "");
const API_PREFIX = "/api/v1";

export class ApiError extends Error {
  constructor(message, { status = null, body = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

function createUrl(path, query = {}) {
  const url = new URL(`${API_PREFIX}${path}`, `${API_BASE_URL}/`);
  Object.entries(query).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      url.searchParams.set(key, String(value));
    }
  });
  return url;
}

export async function apiRequest(path, { query, signal, ...options } = {}) {
  let response;
  try {
    response = await fetch(createUrl(path, query), {
      ...options,
      signal,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
  } catch (error) {
    if (error.name === "AbortError") {
      throw error;
    }
    throw new ApiError("Unable to reach the portfolio API.");
  }

  let body = null;
  try {
    body = await response.json();
  } catch {
    body = null;
  }

  if (!response.ok) {
    const message = typeof body?.detail === "string"
      ? body.detail
      : `The API request failed with status ${response.status}.`;
    throw new ApiError(message, { status: response.status, body });
  }

  return body;
}

export function getProjects({ page, pageSize, category, signal }) {
  return apiRequest("/projects", {
    query: { page, page_size: pageSize, category: category === "all" ? undefined : category },
    signal,
  });
}

export function getProject(slug, { signal } = {}) {
  return apiRequest(`/projects/${encodeURIComponent(slug)}`, { signal });
}

export function getSkills({ page, pageSize, category, signal }) {
  return apiRequest("/skills", {
    query: { page, page_size: pageSize, category: category === "all" ? undefined : category },
    signal,
  });
}

export function submitContact(payload, { signal } = {}) {
  return apiRequest("/contact", {
    method: "POST",
    body: JSON.stringify(payload),
    signal,
  });
}
