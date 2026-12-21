(() => {
  const root = document.documentElement;
  const sizeKey = "bloodline:reader-size";
  let savedSize = 19;
  try { savedSize = Number(localStorage.getItem(sizeKey)) || 19; } catch {}
  root.style.setProperty("--reader-size", `${Math.min(24, Math.max(16, savedSize))}px`);
  document.querySelector("[data-size-down]")?.addEventListener("click", () => adjustSize(-1));
  document.querySelector("[data-size-up]")?.addEventListener("click", () => adjustSize(1));
  // Older, unthemed pages can still use the original reader toggle.
  if (!document.body.classList.contains("retro")) {
    const button = document.querySelector("[data-theme]");
    if (button) {
      const themeKey = "bloodline:reader-theme";
      button.addEventListener("click", () => {
        const light = document.body.classList.toggle("light-reader");
        try { localStorage.setItem(themeKey, light ? "light" : "dark"); } catch {}
        document.body.style.background = light ? "#eee4d2" : "#171312";
        document.body.style.color = light ? "#251d1a" : "#f3eadc";
      });
      try { if (localStorage.getItem(themeKey) === "light") button.click(); } catch {}
    }
  }

  function adjustSize(delta) {
    const current = parseInt(getComputedStyle(root).getPropertyValue("--reader-size"), 10);
    const next = Math.min(24, Math.max(16, current + delta));
    root.style.setProperty("--reader-size", `${next}px`);
    try { localStorage.setItem(sizeKey, String(next)); } catch {}
  }
})();
