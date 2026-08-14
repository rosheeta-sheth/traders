const STORAGE_KEY = "trading-floor-theme";
type Theme = "dark" | "light";

function preferredTheme(): Theme {
  const stored = window.localStorage.getItem(STORAGE_KEY);
  if (stored === "dark" || stored === "light") return stored;
  return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

function apply(theme: Theme, button: HTMLButtonElement) {
  document.documentElement.setAttribute("data-theme", theme);
  button.setAttribute("aria-pressed", String(theme === "light"));
  button.setAttribute("aria-label", theme === "dark" ? "Switch to light theme" : "Switch to dark theme");
}

export function initTheme(): void {
  const button = document.getElementById("btn-theme") as HTMLButtonElement | null;
  if (!button) return;

  let theme = preferredTheme();
  apply(theme, button);

  button.addEventListener("click", () => {
    theme = theme === "dark" ? "light" : "dark";
    window.localStorage.setItem(STORAGE_KEY, theme);
    apply(theme, button);
  });
}
