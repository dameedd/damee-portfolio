document.addEventListener("DOMContentLoaded", () => {
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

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
    if (visibleCount) visibleCount.textContent = String(shown);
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

    const navObserver = new IntersectionObserver(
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
    sections.forEach((sec) => navObserver.observe(sec));
  }

  // 7. Top scroll-progress bar
  const progressBar = document.getElementById("scroll-progress");
  if (progressBar) {
    const updateProgress = () => {
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      const pct = docHeight > 0 ? Math.min(100, (window.scrollY / docHeight) * 100) : 0;
      progressBar.style.width = `${pct}%`;
    };
    window.addEventListener("scroll", updateProgress, { passive: true });
    updateProgress();
  }

  // 8. Staggered scroll reveal for cards and panels
  const revealTargets = Array.from(document.querySelectorAll(".hero, .project-card, .sidebar .card"));
  if (prefersReducedMotion || !("IntersectionObserver" in window)) {
    revealTargets.forEach((el) => el.classList.add("is-visible"));
  } else {
    revealTargets.forEach((el, idx) => {
      el.classList.add("reveal-ready");
      el.style.transitionDelay = `${Math.min(idx * 45, 270)}ms`;
    });

    const revealObserver = new IntersectionObserver(
      (entries, obs) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            obs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -24px 0px" }
    );
    revealTargets.forEach((el) => revealObserver.observe(el));
  }

  // 9. Animated numeric KPI counters
  document.querySelectorAll(".stat-value[data-count]").forEach((el) => {
    const target = parseInt(el.dataset.count, 10);
    if (Number.isNaN(target)) return;
    if (prefersReducedMotion) {
      el.textContent = String(target);
      return;
    }
    const duration = 650;
    const start = performance.now();
    const tick = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      el.textContent = String(Math.round(eased * target));
      if (progress < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });

  // 10. Subtle pointer tilt on desktop project cards
  if (!prefersReducedMotion && window.matchMedia("(pointer: fine)").matches) {
    cards.forEach((card) => {
      card.addEventListener("mousemove", (e) => {
        const rect = card.getBoundingClientRect();
        const x = (e.clientX - rect.left) / rect.width - 0.5;
        const y = (e.clientY - rect.top) / rect.height - 0.5;
        card.style.transform = `perspective(900px) rotateX(${(-y * 4).toFixed(2)}deg) rotateY(${(x * 4).toFixed(2)}deg) translateY(-3px)`;
      });
      card.addEventListener("mouseleave", () => {
        card.style.transform = "";
      });
    });
  }
});
