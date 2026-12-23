
import {
  createCollectionSkeleton,
  createEmptyState,
  createErrorState,
  createLoadingState,
} from "./components/collection-states.js";

import {
  ApiError,
  getProject,
  getProjects,
  getSkills,
} from "./api.js";

import { siteConfig } from "./data/site-config.js";


const SKILLS_PER_PAGE = 6;
const PROJECTS_PER_PAGE = 2;


// Create HTML elements

function createElement(tagName, className, text) {
  const element = document.createElement(tagName);

  if (className) {
    element.className = className;
  }

  if (text !== undefined) {
    element.textContent = text;
  }

  return element;
}


// Skill cards

const SKILL_IMAGES = Object.freeze({
  "Python": "python.webp",
  "FastAPI": "fastapi.webp",
  "REST APIs": "rest-api.webp",
  "HTML": "html.webp",
  "CSS": "css.webp",
  "Vanilla JavaScript": "javascript.webp",
  "PostgreSQL": "postgresql.webp",
  "SQLAlchemy": "sqlalchemy.webp",
  "Supabase": "supabase.webp",
  "JWT": "jwt.webp",
  "Authentication": "authentication.webp",
  "Authorization": "authorization.webp",
  "OpenAI API": "openai.webp",
  "LLM integration": "llm-integration.webp",
  "LLM evaluation": "llm-evaluation.webp",
  "Git": "git.webp",
  "GitHub": "github.webp",
  "VS Code": "vscode.webp",
  "Bruno": "bruno.webp",
  "Postman": "postman.webp",
  "Swagger": "swagger-docs.webp",
});


// Skill card rendering

function createSkillCard(skill) {
  const card = createElement("article", "skill-card");

  const visual = createElement(
    "div",
    "skill-card__visual"
  );

  const fallback = createElement(
    "span",
    "skill-card__fallback",
    skill.name.slice(0, 2).toUpperCase()
  );

  fallback.setAttribute("aria-hidden", "true");

  const imageName = Object.hasOwn(SKILL_IMAGES, skill.name)
    ? SKILL_IMAGES[skill.name]
    : null;

  if (imageName) {
    const image = document.createElement("img");

    image.className = "skill-card__image";
    image.alt = "";
    image.width = 384;
    image.height = 384;
    image.loading = "lazy";
    image.decoding = "async";

    image.addEventListener(
      "error",
      () => {
        image.remove();
        visual.append(fallback);
      },
      { once: true }
    );

    image.src = `./assets/images/skills/${imageName}`;

    visual.append(image);
  } else {
    visual.append(fallback);
  }

  card.append(
    visual,
    createElement(
      "p",
      "skill-card__category",
      skill.category
    ),
    createElement(
      "h3",
      "skill-card__title",
      skill.name
    ),
    createElement(
      "p",
      "skill-card__description",
      skill.description
    )
  );

  return card;
}


// Technology tags

function createTagList(tags, className = "tag-list") {
  const list = createElement("ul", className);

  tags.forEach((tag) => {
    list.append(createElement("li", "tag", tag));
  });

  return list;
}


// URL validation

function safeHttpsUrl(value) {
  if (typeof value !== "string" || value.trim() === "") {
    return null;
  }

  try {
    const url = new URL(value);
    return url.protocol === "https:" ? url.href : null;
  } catch {
    return null;
  }
}


function safeResumeUrl(value) {
  if (typeof value !== "string" || value.trim() === "") {
    return null;
  }

  try {
    const url = new URL(value, document.baseURI);

    return url.protocol === "https:" ||
      url.origin === window.location.origin
      ? url.href
      : null;

  } catch {
    return null;
  }
}


// Secure external links

function createExternalLink(label, url, className) {
  const safeUrl = safeHttpsUrl(url);

  if (!safeUrl) {
    return null;
  }

  const link = createElement("a", className, label);

  link.href = safeUrl;
  link.target = "_blank";
  link.rel = "noopener noreferrer";

  return link;
}


// Project external links

function createProjectLinks(project) {
  const links = createElement("div", "project-card__links");

  const github = createExternalLink(
    "GitHub",
    project.github_url,
    "project-card__external-link"
  );

  const demo = createExternalLink(
    "Visit Live Project ↗",
    project.live_demo_url,
    "project-card__external-link"
  );

  if (github) {
    links.append(github);
  }

  if (demo) {
    links.append(demo);
  }

  return links.childElementCount > 0 ? links : null;
}


// Project cards with clickable images

function createProjectCard(project) {
  const card = createElement("article", "project-card");

  card.dataset.projectSlug = project.slug;

  const visual = createElement("div", "project-card__visual");
  const image = createElement("img", "project-card__image");

  image.alt = `${project.name} project preview`;
  image.width = 960;
  image.height = 600;
  image.loading = "lazy";

  image.addEventListener("error", () => {
    image.src = "assets/images/projects/project-placeholder.svg";
    image.alt = `Placeholder image for ${project.name}`;
  }, { once: true });

  image.src = project.image_url ||
    `assets/images/projects/${project.slug}-placeholder.svg`;


  // Redirect project image to the live website

  const imageLink = createExternalLink(
    "",
    project.live_demo_url,
    "project-card__image-link"
  );

  if (imageLink) {
    imageLink.setAttribute(
      "aria-label",
      `Visit ${project.name} live website (opens in a new tab)`
    );

    imageLink.title = `Visit ${project.name}`;

    imageLink.style.display = "block";
    imageLink.style.width = "100%";
    imageLink.style.cursor = "pointer";

    image.style.cursor = "pointer";

    imageLink.append(image);
    visual.append(imageLink);

  } else {
    visual.append(image);
  }


  // Project status

  visual.append(
    createElement(
      "span",
      "project-card__status",
      project.status
    )
  );


  // Project information

  const content = createElement(
    "div",
    "project-card__content"
  );

  content.append(
    createElement(
      "p",
      "project-card__category",
      project.categories.join(" / ")
    ),

    createElement(
      "h3",
      "project-card__title",
      project.name
    ),

    createElement(
      "p",
      "project-card__description",
      project.description
    ),

    createTagList(project.technology_tags)
  );


  // Project features

  const featureList = createElement(
    "ul",
    "project-card__features"
  );

  project.features.forEach((feature) => {
    featureList.append(
      createElement("li", "", feature)
    );
  });

  content.append(featureList);


  // Project action buttons

  const actions = createElement(
    "div",
    "project-card__actions"
  );

  const caseStudyButton = createElement(
    "button",
    "button button--outline",
    "View case study"
  );

  caseStudyButton.type = "button";

  caseStudyButton.dataset.caseStudy = project.slug;
  caseStudyButton.dataset.caseStudyTitle = project.name;

  caseStudyButton.setAttribute(
    "aria-haspopup",
    "dialog"
  );

  caseStudyButton.setAttribute(
    "aria-label",
    `View ${project.name} case study`
  );

  actions.append(caseStudyButton);

  const externalLinks = createProjectLinks(project);

  if (externalLinks) {
    actions.append(externalLinks);
  }

  content.append(actions);

  card.append(visual, content);

  return card;
}


// Case study sections

function createCaseStudySection(title, body, listItems) {
  const section = createElement(
    "section",
    "case-study__section"
  );

  section.append(
    createElement(
      "h3",
      "case-study__section-title",
      title
    )
  );

  if (body) {
    section.append(
      createElement(
        "p",
        "case-study__section-copy",
        body
      )
    );
  }

  if (listItems?.length) {
    const list = createElement(
      "ul",
      "case-study__list"
    );

    listItems.forEach((item) => {
      list.append(createElement("li", "", item));
    });

    section.append(list);
  }

  return section;
}


// Populate case study modal

function populateCaseStudy(project, dialog) {
  dialog.querySelector("#case-study-title").textContent =
    project.name;

  dialog.querySelector("#case-study-description").textContent =
    project.description;

  dialog.querySelector("#case-study-status").hidden = true;

  dialog.querySelector("#case-study-sections").replaceChildren(
    createCaseStudySection("Problem", project.problem),

    createCaseStudySection("Solution", project.solution),

    createCaseStudySection("Architecture", project.architecture),

    createCaseStudySection("Key features", "", project.features),

    createCaseStudySection(
      "Technical challenges",
      "",
      project.challenges
    ),
  );
}


// Validate paginated API responses

function isPaginatedResponse(response) {
  return response
    && Array.isArray(response.items)
    && Number.isInteger(response.page)
    && Number.isInteger(response.page_size)
    && Number.isInteger(response.total)
    && Number.isInteger(response.total_pages);
}


// Pagination

function updatePagination({
  pagination,
  status,
  previous,
  next,
  page,
  pageCount,
  itemCount,
  pageSize,
  label,
}) {
  const firstItem =
    itemCount === 0 ? 0 : (page - 1) * pageSize + 1;

  const lastItem = Math.min(page * pageSize, itemCount);

  status.textContent = itemCount === 0
    ? `No ${label} to show`
    : `${firstItem}–${lastItem} of ${itemCount} · Page ${page} of ${pageCount}`;

  pagination.hidden = pageCount <= 1;

  previous.disabled = page <= 1 || itemCount === 0;

  next.disabled = page >= pageCount || itemCount === 0;

  previous.removeAttribute("aria-disabled");
  next.removeAttribute("aria-disabled");
}


// Category filters

function updateFilterButtons(filters, selectedCategory) {
  filters.querySelectorAll("[data-filter]").forEach((button) => {
    const selected = button.dataset.filter === selectedCategory;

    button.classList.toggle("is-selected", selected);

    button.setAttribute(
      "aria-pressed",
      String(selected)
    );
  });
}


// API error messages

function apiFailureMessage(error, label) {
  if (error instanceof ApiError && error.status) {
    return `The ${label} could not be loaded (HTTP ${error.status}). Check your connection and retry.`;
  }

  return `The ${label} could not be loaded. Check your connection and retry.`;
}


// Social profile links

function renderProfileLinks() {
  const lists = [
    document.querySelector("#contact-profile-links"),
    document.querySelector("#footer-profile-links"),
  ].filter(Boolean);

  const links = siteConfig.socialLinks
    .map(({ label, url }) => {
      return createExternalLink(
        label,
        url,
        "profile-links__link"
      );
    })
    .filter(Boolean);

  lists.forEach((list) => {
    list.replaceChildren();

    if (links.length === 0) {
      list.append(
        createElement(
          "li",
          "profile-links__notice",
          "Profile links haven’t been configured yet."
        )
      );

      return;
    }

    links.forEach((link) => {
      const item = createElement("li");

      item.append(link.cloneNode(true));

      list.append(item);
    });
  });
}


// Resume links

function renderResumeLink() {
  const resumeUrl = safeResumeUrl(siteConfig.resumeUrl);

  const resumeLink = document.querySelector("#resume-link");

  const resumeStatus = document.querySelector("#resume-status");

  const heroLink = document.querySelector("#hero-resume-link");

  if (!resumeLink || !resumeStatus || !heroLink || !resumeUrl) {
    return;
  }

  resumeLink.href = resumeUrl;
  resumeLink.target = "_blank";
  resumeLink.rel = "noopener noreferrer";
  resumeLink.hidden = false;

  resumeStatus.textContent =
    "Open the current resume in a new tab.";

  heroLink.href = resumeUrl;
  heroLink.target = "_blank";
  heroLink.rel = "noopener noreferrer";

  heroLink.setAttribute(
    "aria-label",
    "View resume in a new tab"
  );
}


// Case study dialog

function initializeCaseStudyDialog() {
  const dialog = document.querySelector("#case-study-dialog");

  const grid = document.querySelector("#projects-grid");

  if (!dialog || !grid) {
    return;
  }

  let lastTrigger = null;
  let selectedSlug = null;
  let detailController = null;


  const loadProjectDetails = async (slug) => {
    detailController?.abort();

    detailController = new AbortController();

    const { signal } = detailController;

    const sections = dialog.querySelector("#case-study-sections");

    const status = dialog.querySelector("#case-study-status");

    status.hidden = false;
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");

    status.textContent = "Loading project details…";

    sections.replaceChildren(
      createLoadingState("project details")
    );

    try {
      const project = await getProject(slug, { signal });

      if (!signal.aborted) {
        populateCaseStudy(project, dialog);
      }

    } catch (error) {
      if (signal.aborted || error.name === "AbortError") {
        return;
      }

      status.hidden = true;

      sections.replaceChildren(
        createErrorState(
          "Project details unavailable",
          apiFailureMessage(error, "project details"),
          "Retry",
          () => loadProjectDetails(slug),
        )
      );
    }
  };


  grid.addEventListener("click", (event) => {
    const button = event.target.closest("[data-case-study]");

    if (!button) {
      return;
    }

    selectedSlug = button.dataset.caseStudy;

    lastTrigger = button;

    dialog.querySelector("#case-study-title").textContent =
      button.dataset.caseStudyTitle;

    dialog.querySelector("#case-study-description").textContent =
      "";

    dialog.showModal();

    loadProjectDetails(selectedSlug);
  });


  dialog.querySelector("[data-dialog-close]")
    .addEventListener("click", () => dialog.close());


  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();

    dialog.close();
  });


  dialog.addEventListener("close", () => {
    detailController?.abort();

    detailController = null;

    lastTrigger?.focus();

    lastTrigger = null;

    selectedSlug = null;
  });


  dialog.addEventListener("click", (event) => {
    const retry = event.target.closest("[data-retry]");

    if (retry && selectedSlug) {
      loadProjectDetails(selectedSlug);

    } else if (event.target === dialog) {
      dialog.close();
    }
  });


  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && dialog.open) {
      event.preventDefault();

      dialog.close();
    }
  });
}


// Initialize skills section

function initializeSkills() {
  const grid = document.querySelector("#skills-grid");

  const filters = document.querySelector("#skill-filters");

  const pagination = document.querySelector("#skills-pagination");

  if (!grid || !filters || !pagination) {
    return;
  }

  const status = document.querySelector("#skills-page-status");

  const count = document.querySelector("#skills-count");

  const previous = pagination.querySelector(
    '[data-page="previous"]'
  );

  const next = pagination.querySelector(
    '[data-page="next"]'
  );

  const state = {
    category: "all",
    page: 1,
    controller: null,
    requestId: 0,
    loading: false,
  };


  const render = async () => {
    state.controller?.abort();

    state.controller = new AbortController();

    const { signal } = state.controller;

    const requestId = ++state.requestId;

    state.loading = true;

    [previous, next].forEach((button) => {
      if (!button.disabled) {
        button.setAttribute("aria-disabled", "true");
      }
    });

    status.textContent = "Loading skills…";

    count.textContent = "";

    grid.replaceChildren(
      createCollectionSkeleton("skills", SKILLS_PER_PAGE)
    );

    try {
      const response = await getSkills({
        page: state.page,
        pageSize: SKILLS_PER_PAGE,
        category: state.category,
        signal,
      });

      if (requestId !== state.requestId || signal.aborted) {
        return;
      }

      if (!isPaginatedResponse(response)) {
        throw new ApiError(
          "The skills API returned an invalid response."
        );
      }

      const lastPage = Math.max(response.total_pages, 1);

      if (state.page > lastPage) {
        state.page = lastPage;

        render();

        return;
      }

      if (response.total === 0) {
        grid.replaceChildren(
          createEmptyState(
            "No skills found",
            "There are no published skills in this category yet.",
          )
        );

      } else {
        grid.replaceChildren(
          ...response.items.map(createSkillCard)
        );
      }

      state.loading = false;

      count.textContent =
        `${response.total} ${response.total === 1 ? "skill" : "skills"}`;

      updatePagination({
        pagination,
        status,
        previous,
        next,
        page: response.page,
        pageCount: response.total_pages,
        itemCount: response.total,
        pageSize: response.page_size,
        label: "skills",
      });

    } catch (error) {
      if (
        signal.aborted ||
        error.name === "AbortError" ||
        requestId !== state.requestId
      ) {
        return;
      }

      grid.replaceChildren(
        createErrorState(
          "Skills unavailable",
          apiFailureMessage(error, "skills"),
          "Retry loading skills",
          render,
        )
      );

      state.loading = false;

      previous.removeAttribute("aria-disabled");

      next.removeAttribute("aria-disabled");

      status.textContent = "Skills could not be loaded.";

      count.textContent = "";
    }
  };


  filters.addEventListener("click", (event) => {
    const button = event.target.closest("[data-filter]");

    if (!button || !filters.contains(button)) {
      return;
    }

    state.category = button.dataset.filter;

    state.page = 1;

    updateFilterButtons(filters, state.category);

    render();
  });


  previous.addEventListener("click", () => {
    if (!state.loading && state.page > 1) {
      state.page -= 1;

      render();
    }
  });


  next.addEventListener("click", () => {
    if (!state.loading) {
      state.page += 1;

      render();
    }
  });


  render();
}


// Initialize projects section

function initializeProjects() {
  const grid = document.querySelector("#projects-grid");

  const filters = document.querySelector("#project-filters");

  const pagination = document.querySelector("#projects-pagination");

  if (!grid || !filters || !pagination) {
    return;
  }

  const status = document.querySelector("#projects-page-status");

  const count = document.querySelector("#projects-count");

  const previous = pagination.querySelector(
    '[data-page="previous"]'
  );

  const next = pagination.querySelector(
    '[data-page="next"]'
  );

  const state = {
    category: "all",
    page: 1,
    controller: null,
    requestId: 0,
    loading: false,
  };


  const render = async () => {
    state.controller?.abort();

    state.controller = new AbortController();

    const { signal } = state.controller;

    const requestId = ++state.requestId;

    state.loading = true;

    [previous, next].forEach((button) => {
      if (!button.disabled) {
        button.setAttribute("aria-disabled", "true");
      }
    });

    status.textContent = "Loading projects…";

    count.textContent = "";

    grid.replaceChildren(
      createCollectionSkeleton(
        "projects",
        PROJECTS_PER_PAGE
      )
    );

    try {
      const response = await getProjects({
        page: state.page,
        pageSize: PROJECTS_PER_PAGE,
        category: state.category,
        signal,
      });

      if (requestId !== state.requestId || signal.aborted) {
        return;
      }

      if (!isPaginatedResponse(response)) {
        throw new ApiError(
          "The projects API returned an invalid response."
        );
      }

      const lastPage = Math.max(response.total_pages, 1);

      if (state.page > lastPage) {
        state.page = lastPage;

        render();

        return;
      }

      grid.classList.toggle(
        "project-grid--single",
        response.items.length === 1
      );

      if (response.total === 0) {
        grid.replaceChildren(
          createEmptyState(
            "No projects found",
            "There are no published projects in this category yet.",
          )
        );

      } else {
        grid.replaceChildren(
          ...response.items.map(createProjectCard)
        );
      }

      state.loading = false;

      count.textContent =
        `${response.total} ${response.total === 1 ? "project" : "projects"}`;

      updatePagination({
        pagination,
        status,
        previous,
        next,
        page: response.page,
        pageCount: response.total_pages,
        itemCount: response.total,
        pageSize: response.page_size,
        label: "projects",
      });

    } catch (error) {
      if (
        signal.aborted ||
        error.name === "AbortError" ||
        requestId !== state.requestId
      ) {
        return;
      }

      grid.classList.remove("project-grid--single");

      grid.replaceChildren(
        createErrorState(
          "Projects unavailable",
          apiFailureMessage(error, "projects"),
          "Retry loading projects",
          render,
        )
      );

      state.loading = false;

      previous.removeAttribute("aria-disabled");

      next.removeAttribute("aria-disabled");

      status.textContent = "Projects could not be loaded.";

      count.textContent = "";
    }
  };


  filters.addEventListener("click", (event) => {
    const button = event.target.closest("[data-filter]");

    if (!button || !filters.contains(button)) {
      return;
    }

    state.category = button.dataset.filter;

    state.page = 1;

    updateFilterButtons(filters, state.category);

    render();
  });


  previous.addEventListener("click", () => {
    if (!state.loading && state.page > 1) {
      state.page -= 1;

      render();
    }
  });


  next.addEventListener("click", () => {
    if (!state.loading) {
      state.page += 1;

      render();
    }
  });


  render();
}


// Initialize complete portfolio

export function initializePortfolio() {
  initializeSkills();

  initializeProjects();

  initializeCaseStudyDialog();

  renderProfileLinks();

  renderResumeLink();

  const currentYear = document.querySelector("#current-year");

  if (currentYear) {
    currentYear.textContent = String(
      new Date().getFullYear()
    );
  }
}
