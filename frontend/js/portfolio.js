import { createEmptyState, createLoadingState } from "./components/collection-states.js";
import { projects } from "./data/projects.js";
import { siteConfig } from "./data/site-config.js";
import { skillCategories, skills } from "./data/skills.js";

const SKILLS_PER_PAGE = 6;
const PROJECTS_PER_PAGE = 2;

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

function createSkillCard(skill) {
  const card = createElement("article", "skill-card");
  const category = createElement("p", "skill-card__category", skill.category);
  const title = createElement("h3", "skill-card__title", skill.name);
  const description = createElement("p", "skill-card__description", skill.description);

  card.append(category, title, description);
  return card;
}

function createTagList(tags, className = "tag-list") {
  const list = createElement("ul", className);
  tags.forEach((tag) => {
    list.append(createElement("li", "tag", tag));
  });
  return list;
}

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
    return url.protocol === "https:" || url.origin === window.location.origin
      ? url.href
      : null;
  } catch {
    return null;
  }
}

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

function createProjectLinks(project) {
  const links = createElement("div", "project-card__links");
  const github = createExternalLink("GitHub", project.githubUrl, "project-card__external-link");
  const demo = createExternalLink("Live demo", project.liveDemoUrl, "project-card__external-link");

  if (github) {
    links.append(github);
  }
  if (demo) {
    links.append(demo);
  }

  return links.childElementCount > 0 ? links : null;
}

function createProjectCard(project) {
  const card = createElement("article", "project-card");
  card.dataset.projectId = project.id;

  const visual = createElement("div", "project-card__visual");
  const image = createElement("img", "project-card__image");
  image.src = project.image;
  image.alt = project.imageAlt;
  image.width = 960;
  image.height = 600;
  image.loading = "lazy";

  const status = createElement("span", "project-card__status", project.status);
  visual.append(image, status);

  const content = createElement("div", "project-card__content");
  const categoryLine = createElement(
    "p",
    "project-card__category",
    project.categories.join(" / "),
  );
  const heading = createElement("h3", "project-card__title", project.name);
  const description = createElement("p", "project-card__description", project.description);
  const tags = createTagList(project.technologyTags);
  const featureList = createElement("ul", "project-card__features");

  project.features.forEach((feature) => {
    featureList.append(createElement("li", "", feature));
  });

  const actions = createElement("div", "project-card__actions");
  const caseStudyButton = createElement("button", "button button--outline", "View case study");
  caseStudyButton.type = "button";
  caseStudyButton.dataset.caseStudy = project.id;
  caseStudyButton.setAttribute("aria-haspopup", "dialog");
  caseStudyButton.setAttribute("aria-label", `View ${project.name} case study`);

  actions.append(caseStudyButton);
  const externalLinks = createProjectLinks(project);
  if (externalLinks) {
    actions.append(externalLinks);
  }

  content.append(categoryLine, heading, description, tags, featureList, actions);
  card.append(visual, content);
  return card;
}

function createCaseStudySection(title, body, listItems) {
  const section = createElement("section", "case-study__section");
  section.append(createElement("h3", "case-study__section-title", title));

  if (body) {
    section.append(createElement("p", "case-study__section-copy", body));
  }

  if (listItems) {
    const list = createElement("ul", "case-study__list");
    listItems.forEach((item) => list.append(createElement("li", "", item)));
    section.append(list);
  }

  return section;
}

function populateCaseStudy(project, dialog) {
  const title = dialog.querySelector("#case-study-title");
  const description = dialog.querySelector("#case-study-description");
  const sections = dialog.querySelector("#case-study-sections");

  title.textContent = project.name;
  description.textContent = project.description;
  sections.replaceChildren(
    createCaseStudySection("Problem", project.caseStudy.problem),
    createCaseStudySection("Solution", project.caseStudy.solution),
    createCaseStudySection("Architecture", project.caseStudy.architecture),
    createCaseStudySection("Key features", "", project.features),
    createCaseStudySection("Technical challenges", "", project.caseStudy.challenges),
  );
}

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
  const firstItem = itemCount === 0 ? 0 : (page - 1) * pageSize + 1;
  const lastItem = Math.min(page * pageSize, itemCount);
  status.textContent = itemCount === 0
    ? `No ${label} to show`
    : `${firstItem}–${lastItem} of ${itemCount} · Page ${page} of ${pageCount}`;
  pagination.hidden = pageCount <= 1;
  previous.disabled = page <= 1;
  next.disabled = page >= pageCount;
}

function renderProfileLinks() {
  const lists = [
    document.querySelector("#contact-profile-links"),
    document.querySelector("#footer-profile-links"),
  ].filter(Boolean);
  const links = siteConfig.socialLinks
    .map(({ label, url }) => createExternalLink(label, url, "profile-links__link"))
    .filter(Boolean);

  lists.forEach((list) => {
    list.replaceChildren();
    if (links.length === 0) {
      list.append(createElement("li", "profile-links__notice", "Profile links haven’t been configured yet."));
      return;
    }

    links.forEach((link) => {
      const item = createElement("li");
      item.append(link.cloneNode(true));
      list.append(item);
    });
  });
}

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
  resumeStatus.textContent = "Open the current resume in a new tab.";

  heroLink.href = resumeUrl;
  heroLink.target = "_blank";
  heroLink.rel = "noopener noreferrer";
  heroLink.setAttribute("aria-label", "View resume in a new tab");
}

function initializeCaseStudyDialog() {
  const dialog = document.querySelector("#case-study-dialog");
  const grid = document.querySelector("#projects-grid");
  if (!dialog || !grid) {
    return;
  }

  let lastTrigger = null;

  grid.addEventListener("click", (event) => {
    const button = event.target.closest("[data-case-study]");
    if (!button) {
      return;
    }

    const project = projects.find((item) => item.id === button.dataset.caseStudy);
    if (!project) {
      return;
    }

    populateCaseStudy(project, dialog);
    lastTrigger = button;
    dialog.showModal();
  });

  dialog.querySelector("[data-dialog-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    dialog.close();
  });
  dialog.addEventListener("close", () => {
    lastTrigger?.focus();
    lastTrigger = null;
  });
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) {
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

function initializeSkills() {
  const grid = document.querySelector("#skills-grid");
  const filters = document.querySelector("#skill-filters");
  const pagination = document.querySelector("#skills-pagination");
  if (!grid || !filters || !pagination) {
    return;
  }

  const status = document.querySelector("#skills-page-status");
  const count = document.querySelector("#skills-count");
  const previous = pagination.querySelector('[data-page="previous"]');
  const next = pagination.querySelector('[data-page="next"]');
  let selectedCategory = "all";
  let currentPage = 1;

  const render = () => {
    const filteredSkills = selectedCategory === "all"
      ? skills
      : skills.filter((skill) => skill.category === selectedCategory);
    const pageCount = Math.max(1, Math.ceil(filteredSkills.length / SKILLS_PER_PAGE));
    currentPage = Math.min(currentPage, pageCount);

    if (filteredSkills.length === 0) {
      grid.replaceChildren(createEmptyState(
        "No skills in this category yet",
        "Choose another category to browse the current skills collection.",
      ));
    } else {
      const start = (currentPage - 1) * SKILLS_PER_PAGE;
      const pageSkills = filteredSkills.slice(start, start + SKILLS_PER_PAGE);
      grid.replaceChildren(...pageSkills.map(createSkillCard));
    }

    count.textContent = `${filteredSkills.length} ${filteredSkills.length === 1 ? "skill" : "skills"}`;
    updatePagination({
      pagination,
      status,
      previous,
      next,
      page: currentPage,
      pageCount,
      itemCount: filteredSkills.length,
      pageSize: SKILLS_PER_PAGE,
      label: "skills",
    });
  };

  filters.addEventListener("click", (event) => {
    const button = event.target.closest("[data-filter]");
    if (!button) {
      return;
    }

    const category = button.dataset.filter;
    const categoryExists = category === "all" || skillCategories.includes(category);
    if (!categoryExists) {
      return;
    }

    selectedCategory = category;
    currentPage = 1;
    filters.querySelectorAll("[data-filter]").forEach((filterButton) => {
      const isSelected = filterButton === button;
      filterButton.classList.toggle("is-selected", isSelected);
      filterButton.setAttribute("aria-pressed", String(isSelected));
    });
    render();
  });

  previous.addEventListener("click", () => {
    if (currentPage > 1) {
      currentPage -= 1;
      render();
    }
  });
  next.addEventListener("click", () => {
    currentPage += 1;
    render();
  });

  grid.replaceChildren(createLoadingState("skills"));
  requestAnimationFrame(render);
}

function initializeProjects() {
  const grid = document.querySelector("#projects-grid");
  const filters = document.querySelector("#project-filters");
  const pagination = document.querySelector("#projects-pagination");
  if (!grid || !filters || !pagination) {
    return;
  }

  const status = document.querySelector("#projects-page-status");
  const count = document.querySelector("#projects-count");
  const previous = pagination.querySelector('[data-page="previous"]');
  const next = pagination.querySelector('[data-page="next"]');
  let selectedCategory = "all";
  let currentPage = 1;

  const render = () => {
    const filteredProjects = selectedCategory === "all"
      ? projects
      : projects.filter((project) => project.categories.includes(selectedCategory));
    const pageCount = Math.max(1, Math.ceil(filteredProjects.length / PROJECTS_PER_PAGE));
    currentPage = Math.min(currentPage, pageCount);
    const start = (currentPage - 1) * PROJECTS_PER_PAGE;
    const pageProjects = filteredProjects.slice(start, start + PROJECTS_PER_PAGE);
    grid.classList.toggle("project-grid--single", pageProjects.length === 1);

    if (filteredProjects.length === 0) {
      grid.replaceChildren(createEmptyState(
        "No projects in this category yet",
        "Try another filter to see the available project case studies.",
      ));
    } else {
      grid.replaceChildren(...pageProjects.map(createProjectCard));
    }

    count.textContent = `${filteredProjects.length} ${filteredProjects.length === 1 ? "project" : "projects"}`;
    updatePagination({
      pagination,
      status,
      previous,
      next,
      page: currentPage,
      pageCount,
      itemCount: filteredProjects.length,
      pageSize: PROJECTS_PER_PAGE,
      label: "projects",
    });
  };

  filters.addEventListener("click", (event) => {
    const button = event.target.closest("[data-filter]");
    if (!button) {
      return;
    }

    selectedCategory = button.dataset.filter;
    currentPage = 1;
    filters.querySelectorAll("[data-filter]").forEach((filterButton) => {
      const isSelected = filterButton === button;
      filterButton.classList.toggle("is-selected", isSelected);
      filterButton.setAttribute("aria-pressed", String(isSelected));
    });
    render();
  });

  previous.addEventListener("click", () => {
    if (currentPage > 1) {
      currentPage -= 1;
      render();
    }
  });
  next.addEventListener("click", () => {
    currentPage += 1;
    render();
  });

  grid.replaceChildren(createLoadingState("projects"));
  requestAnimationFrame(render);
}

export function initializePortfolio() {
  initializeSkills();
  initializeProjects();
  initializeCaseStudyDialog();
  renderProfileLinks();
  renderResumeLink();

  const currentYear = document.querySelector("#current-year");
  if (currentYear) {
    currentYear.textContent = String(new Date().getFullYear());
  }
}
