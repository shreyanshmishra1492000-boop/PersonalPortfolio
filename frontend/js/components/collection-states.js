function createState(title, message, kind) {
  const state = document.createElement("div");
  state.className = `collection-state collection-state--${kind}`;

  if (kind === "loading") {
    state.setAttribute("role", "status");
    state.setAttribute("aria-live", "polite");
    state.setAttribute("aria-busy", "true");

    const indicator = document.createElement("span");
    indicator.className = "collection-state__indicator";
    indicator.setAttribute("aria-hidden", "true");
    state.append(indicator);
  }

  const heading = document.createElement("h3");
  heading.className = "collection-state__title";
  heading.textContent = title;

  const description = document.createElement("p");
  description.className = "collection-state__description";
  description.textContent = message;

  state.append(heading, description);
  return state;
}

export function createLoadingState(label) {
  return createState(`Loading ${label}`, "Preparing this collection.", "loading");
}

export function createEmptyState(title, message) {
  const state = createState(title, message, "empty");
  state.setAttribute("role", "status");
  return state;
}
