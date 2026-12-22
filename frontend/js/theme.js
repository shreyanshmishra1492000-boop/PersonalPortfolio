const THEME_STORAGE_KEY = "portfolio-theme";

function getStoredTheme() {
  try {
    const savedTheme = window.localStorage.getItem(THEME_STORAGE_KEY);
    return savedTheme === "light" || savedTheme === "dark" ? savedTheme : "dark";
  } catch {
    return "dark";
  }
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;

  const toggle = document.querySelector(".theme-toggle");
  if (!toggle) {
    return;
  }

  const nextTheme = theme === "dark" ? "light" : "dark";
  const label = `Switch to ${nextTheme} theme`;
  toggle.setAttribute("aria-label", label);
  toggle.setAttribute("title", label);
  document.querySelector('meta[name="theme-color"]')?.setAttribute(
    "content",
    theme === "dark" ? "#202020" : "#f3efe9",
  );
}

export function initializeTheme() {
  const toggle = document.querySelector(".theme-toggle");
  if (!toggle) {
    return;
  }

  let currentTheme = getStoredTheme();
  applyTheme(currentTheme);

  toggle.addEventListener("click", () => {
    currentTheme = currentTheme === "dark" ? "light" : "dark";
    applyTheme(currentTheme);

    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, currentTheme);
    } catch {
      // Theme remains active for this page load when storage is unavailable.
    }
  });
}
