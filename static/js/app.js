document.addEventListener("DOMContentLoaded", () => {
  // 1. Toast helper
  const toastEl = document.getElementById("toast");
  let toastTimer = null;
  function showToast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("show"), 2600);
  }

  // 2. Dark / Light theme toggle persisted in localStorage
  const themeBtn = document.getElementById("theme-toggle");
  const savedTheme = localStorage.getItem("portfolio-theme") || "dark";
  if (savedTheme === "light") {
    document.documentElement.setAttribute("data-theme", "light");
  }
  function syncThemeLabel() {
    if (!themeBtn) return;
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    themeBtn.textContent = isLight ? "Dark Mode" : "Light Mode";
  }
  syncThemeLabel();

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const isLight = document.documentElement.getAttribute("data-theme") === "light";
      if (isLight) {
        document.documentElement.removeAttribute("data-theme");
        localStorage.setItem("portfolio-theme", "dark");
      } else {
        document.documentElement.setAttribute("data-theme", "light");
        localStorage.setItem("portfolio-theme", "light");
      }
      syncThemeLabel();
    });
  }

  // 3. Copy portfolio URL button
  const copyBtn = document.getElementById("copy-url");
  if (copyBtn) {
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(window.location.href);
        showToast("Portfolio link copied to clipboard");
      } catch {
        showToast("Copy failed — copy from address bar");
      }
    });
  }

  // 4. Instant client-side search & category filter (no reload)
  const searchInput = document.getElementById("project-search");
  const cards = Array.from(document.querySelectorAll(".project-card"));
  const filterButtons = Array.from(document.querySelectorAll("[data-filter]"));
  const emptyState = document.getElementById("empty-projects");
  const visibleCount = document.getElementById("visible-count");
  let activeCategory = "all";

  function applyFilters() {
    if (!cards.length) return;
    const query = (searchInput ? searchInput.value : "").trim().toLowerCase();
    let shown = 0;

    cards.forEach((card) => {
      const cat = (card.dataset.category || "").toLowerCase();
      const text = card.dataset.search || "";
      const matchesCat = activeCategory === "all" || cat === activeCategory;
      const matchesQuery = !query || text.includes(query);
      const visible = matchesCat && matchesQuery;
      card.classList.toggle("hidden", !visible);
      if (visible) shown += 1;
    });

    if (emptyState) emptyState.style.display = shown === 0 ? "block" : "none";
    if (visibleCount) visibleCount.textContent = shown;
  }

  filterButtons.forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      filterButtons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeCategory = (btn.dataset.filter || "all").toLowerCase();
      applyFilters();
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", applyFilters);
  }

  // 5. Live character counters for textareas
  document.querySelectorAll("textarea[data-counter]").forEach((area) => {
    const target = document.getElementById(area.dataset.counter);
    if (!target) return;
    const max = parseInt(area.getAttribute("maxlength") || "500", 10);
    const update = () => {
      target.textContent = `${area.value.length}/${max}`;
    };
    area.addEventListener("input", update);
    update();
  });

  // 6. Scroll-spy active nav highlighting
  const navLinks = Array.from(document.querySelectorAll(".nav-strip a[href*='#']"));
  if (navLinks.length && "IntersectionObserver" in window) {
    const sections = navLinks
      .map((link) => {
        const hash = link.getAttribute("href").split("#")[1];
        return hash ? document.getElementById(hash) : null;
      })
      .filter(Boolean);

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            navLinks.forEach((l) => l.classList.remove("active"));
            const match = navLinks.find((l) => l.getAttribute("href").endsWith(`#${entry.target.id}`));
            if (match) match.classList.add("active");
          }
        });
      },
      { rootMargin: "-35% 0px -55% 0px" }
    );
    sections.forEach((sec) => observer.observe(sec));
  }
});
