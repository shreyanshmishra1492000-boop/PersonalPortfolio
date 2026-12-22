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

export function createErrorState(title, message, retryLabel, onRetry) {
  const state = createState(title, message, "error");
  state.setAttribute("role", "alert");

  const retry = document.createElement("button");
  retry.className = "button button--outline collection-state__retry";
  retry.type = "button";
  retry.textContent = retryLabel;
  retry.addEventListener("click", onRetry);
  state.append(retry);
  return state;
}

export function createCollectionSkeleton(label, count) {
  const state = document.createElement("div");
  state.className = `collection-skeleton collection-skeleton--${label}`;
  state.setAttribute("role", "status");
  state.setAttribute("aria-live", "polite");
  state.setAttribute("aria-busy", "true");
  state.setAttribute("aria-label", `Loading ${label}`);

  for (let index = 0; index < count; index += 1) {
    const card = document.createElement("div");
    card.className = `collection-skeleton__card collection-skeleton__card--${label}`;
    card.setAttribute("aria-hidden", "true");
    card.innerHTML = label === "projects"
      ? '<span class="collection-skeleton__image"></span><span class="collection-skeleton__line"></span><span class="collection-skeleton__line collection-skeleton__line--short"></span><span class="collection-skeleton__line"></span>'
      : '<span class="collection-skeleton__line collection-skeleton__line--short"></span><span class="collection-skeleton__line"></span><span class="collection-skeleton__line"></span>';
    state.append(card);
  }

  return state;
}
