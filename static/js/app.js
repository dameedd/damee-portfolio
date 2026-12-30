document.addEventListener("DOMContentLoaded", () => {
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const toastEl = document.getElementById("toast");
  let toastTimer = null;

  const showToast = (msg) => {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove("show"), 2400);
  };

  // Theme toggle
  const themeBtn = document.getElementById("theme-toggle");
  const saved = localStorage.getItem("portfolio-theme") || "dark";
  if (saved === "light") document.documentElement.setAttribute("data-theme", "light");
  const syncThemeBtn = () => {
    if (themeBtn) {
      themeBtn.textContent = document.documentElement.getAttribute("data-theme") === "light" ? "Dark Mode" : "Light Mode";
    }
  };
  syncThemeBtn();
  themeBtn?.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "light" ? "dark" : "light";
    if (next === "light") document.documentElement.setAttribute("data-theme", "light");
    else document.documentElement.removeAttribute("data-theme");
    localStorage.setItem("portfolio-theme", next);
    syncThemeBtn();
  });

  // Share URL
  document.getElementById("copy-url")?.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      showToast("Portfolio URL copied");
    } catch {
      showToast("Copy URL from address bar");
    }
  });

  // Scroll progress
  const bar = document.getElementById("scroll-progress");
  if (bar) {
    const update = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      bar.style.width = `${max > 0 ? Math.min(100, (window.scrollY / max) * 100) : 0}%`;
    };
    window.addEventListener("scroll", update, { passive: true });
    update();
  }

  // Reveal (one-shot observer, never leaves filtered cards stuck at opacity 0)
  const reveals = Array.from(document.querySelectorAll(".reveal-ready"));
  if (prefersReducedMotion || !("IntersectionObserver" in window)) {
    reveals.forEach((el) => el.classList.add("is-visible"));
  } else {
    const obs = new IntersectionObserver(
      (entries, o) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            o.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -20px 0px" }
    );
    reveals.forEach((el, i) => {
      el.style.transitionDelay = `${Math.min(i * 40, 240)}ms`;
      obs.observe(el);
    });
  }

  // Client-side search + category filtering
  const searchInput = document.getElementById("project-search");
  const filterBtns = Array.from(document.querySelectorAll("[data-filter]"));
  const cards = Array.from(document.querySelectorAll(".project-card"));
  const emptyEl = document.getElementById("empty-projects");
  let activeCat = "all";

  const applyFilter = () => {
    const q = (searchInput?.value || "").trim().toLowerCase();
    let shown = 0;
    cards.forEach((card) => {
      const cat = (card.dataset.category || "").toLowerCase();
      const hay = card.dataset.search || "";
      const match = (activeCat === "all" || cat === activeCat) && (!q || hay.includes(q));
      card.classList.toggle("is-filtered-out", !match);
      if (match) {
        card.classList.add("is-visible");
        shown += 1;
      }
    });
    if (emptyEl) emptyEl.style.display = shown === 0 ? "block" : "none";
  };

  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      filterBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeCat = (btn.dataset.filter || "all").toLowerCase();
      applyFilter();
    });
  });
  searchInput?.addEventListener("input", applyFilter);
});
