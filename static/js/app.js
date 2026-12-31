document.getElementById("theme-toggle")?.addEventListener("click", () => {
  const root = document.documentElement;
  const light = root.dataset.theme !== "light";
  if (light) root.dataset.theme = "light";
  else delete root.dataset.theme;
  try { localStorage.setItem("portfolio-theme", light ? "light" : "dark"); } catch (e) {}
});

document.querySelectorAll("form[data-confirm]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});

const search = document.getElementById("project-search");
const buttons = document.querySelectorAll("[data-filter]");
let category = "";

function applyFilter() {
  const query = (search?.value || "").trim().toLowerCase();
  let shown = 0;
  document.querySelectorAll(".project").forEach((card) => {
    const match = (!category || card.dataset.category === category) && card.dataset.search.includes(query);
    card.hidden = !match;
    if (match) shown += 1;
  });
  const empty = document.getElementById("no-results");
  if (empty) empty.hidden = shown > 0;
}

const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

buttons.forEach((button) => button.addEventListener("click", () => {
  buttons.forEach((b) => b.classList.toggle("active", b === button));
  category = button.dataset.filter;
  if (document.startViewTransition && !still) document.startViewTransition(applyFilter);
  else applyFilter();
}));
search?.addEventListener("input", applyFilter);

// Soft light that follows the pointer across a project card.
document.querySelectorAll(".project").forEach((card) => {
  card.addEventListener("pointermove", (e) => {
    const box = card.getBoundingClientRect();
    card.style.setProperty("--x", `${e.clientX - box.left}px`);
    card.style.setProperty("--y", `${e.clientY - box.top}px`);
  });
});

// Rotate through the roles in the hero.
const role = document.getElementById("role");
const roles = role?.dataset.roles.split("|") || [];
if (roles.length > 1 && !still) {
  let index = 0;
  setInterval(() => {
    role.classList.add("out");
    setTimeout(() => {
      index = (index + 1) % roles.length;
      role.textContent = roles[index];
      role.classList.remove("out");
    }, 250);
  }, 2800);
}

// The pipeline: events drift between stages; visitors can pick a stage or send one through.
const track = document.querySelector(".track");
if (track) {
  const canvas = document.getElementById("flow");
  const ctx = canvas.getContext("2d");
  const stages = [...track.querySelectorAll(".stage")];
  const note = document.getElementById("stage-note");
  let points = [], sent = [], visible = true, frame = 0;

  const select = (stage) => {
    stages.forEach((s) => s.setAttribute("aria-pressed", String(s === stage)));
    note.textContent = stage.dataset.note;
  };
  const flash = (stage) => {
    stage.classList.add("hit");
    setTimeout(() => stage.classList.remove("hit"), 450);
  };
  stages.forEach((s) => s.addEventListener("click", () => select(s)));

  const measure = () => {
    const box = track.getBoundingClientRect();
    const scale = window.devicePixelRatio || 1;
    canvas.width = box.width * scale;
    canvas.height = box.height * scale;
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    points = stages.map((s) => ({ x: s.offsetLeft + s.offsetWidth / 2, y: s.offsetTop + s.offsetHeight / 2 }));
  };

  // t runs from 0 (first stage) to points.length - 1 (last stage).
  const at = (t) => {
    const i = Math.min(Math.floor(t), points.length - 2);
    const f = t - i;
    return { x: points[i].x + (points[i + 1].x - points[i].x) * f,
             y: points[i].y + (points[i + 1].y - points[i].y) * f };
  };
  const dot = (p, r, colour) => {
    ctx.fillStyle = colour;
    ctx.beginPath();
    ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
    ctx.fill();
  };

  let last = performance.now();
  const draw = (now) => {
    const seconds = Math.min((now - last) / 1000, 0.05);
    last = now;
    const css = getComputedStyle(document.documentElement);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const end = points.length - 1;
    if (end > 0) {
      ctx.strokeStyle = css.getPropertyValue("--border-strong");
      ctx.lineWidth = 3;
      ctx.beginPath();
      points.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
      ctx.stroke();
      if (!still) {
        for (let i = 0; i < end * 6; i += 1) dot(at((now / 2200 + i / 6) % end), 3.5, css.getPropertyValue("--aqua"));
      }
      sent = sent.filter((event) => {
        const before = Math.floor(event.t);
        event.t += seconds * 1.4;
        if (Math.floor(event.t) > before && stages[Math.floor(event.t)]) {
          flash(stages[Math.floor(event.t)]);
          select(stages[Math.floor(event.t)]);
        }
        if (event.t >= end) return false;
        dot(at(event.t), 9, css.getPropertyValue("--sun"));
        return true;
      });
    }
    frame = visible && (!still || sent.length) ? requestAnimationFrame(draw) : 0;
  };
  const start = () => { if (!frame) { last = performance.now(); frame = requestAnimationFrame(draw); } };

  document.getElementById("send-event").addEventListener("click", () => {
    select(stages[0]);
    flash(stages[0]);
    sent.push({ t: 0 });
    track.scrollIntoView({ block: "nearest", behavior: still ? "auto" : "smooth" });
    visible = true;
    start();
  });
  new ResizeObserver(() => { measure(); start(); }).observe(track);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; if (visible) start(); }).observe(track);
  document.getElementById("theme-toggle")?.addEventListener("click", start);
}

// Send a message without reloading, and say clearly whether it arrived.
const noteForm = document.getElementById("note-form");
noteForm?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = noteForm.querySelector("button");
  const box = document.getElementById("note-status");
  const show = (kind, text) => {
    const line = document.createElement("p");
    line.className = `status ${kind}`;
    line.textContent = text;
    box.replaceChildren(line);
  };
  const label = button.textContent;
  button.disabled = true;
  button.textContent = "Sending…";
  show("note-wait", "Sending your message…");
  const limit = new AbortController();
  const timer = setTimeout(() => limit.abort(), 90000);
  try {
    const response = await fetch(noteForm.action, {
      method: "POST",
      body: new FormData(noteForm),
      headers: { "X-Requested-With": "fetch" },
      signal: limit.signal,
    });
    const result = await response.json().catch(() => ({
      ok: false,
      message: "Not sent. Copy your message, reload the page and try again.",
    }));
    show(result.ok ? "note-ok" : "note-error", result.message);
    notePopup(result.ok, result.message.replace(/^(Sent successfully\.|Not sent\.) /, ""));
    if (result.ok) noteForm.reset();
  } catch (error) {
    show("note-error", "Could not confirm it was sent. Check your connection and try again.");
    notePopup(false, "Could not confirm it was sent. Check your connection and try again.");
  } finally {
    clearTimeout(timer);
    button.disabled = false;
    button.textContent = label;
  }
});

// Pop-up that announces the result of sending a message.
function notePopup(ok, text) {
  document.getElementById("note-popup")?.remove();
  const popup = document.createElement("dialog");
  popup.id = "note-popup";
  popup.className = ok ? "popup sent" : "popup failed";
  popup.setAttribute("aria-labelledby", "popup-title");
  popup.innerHTML = '<form method="dialog"><div class="popup-icon" aria-hidden="true"></div><h3 id="popup-title"></h3><p></p><button class="btn primary">OK</button></form>';
  popup.querySelector(".popup-icon").textContent = ok ? "✓" : "✕";
  popup.querySelector("h3").textContent = ok ? "Message sent" : "Message not sent";
  popup.querySelector("p").textContent = text;
  document.body.append(popup);
  popup.showModal();
}

// Phone menu.
const menu = document.getElementById("menu");
const menuButton = document.getElementById("menu-toggle");
const setMenu = (open) => {
  menu.classList.toggle("open", open);
  menuButton.setAttribute("aria-expanded", String(open));
  menuButton.textContent = open ? "Close" : "Menu";
};
menuButton?.addEventListener("click", () => setMenu(!menu.classList.contains("open")));
menu?.addEventListener("click", (e) => { if (e.target.closest("a")) setMenu(false); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && menu?.classList.contains("open")) setMenu(false); });

// Underline the menu link for the section being read.
const menuLinks = [...document.querySelectorAll('#menu a[href^="#"]')];
const markSection = () => {
  let current = null;
  menuLinks.forEach((link) => {
    const section = document.querySelector(link.getAttribute("href"));
    if (section && section.getBoundingClientRect().top < window.innerHeight * 0.4) current = link;
  });
  menuLinks.forEach((link) => link.classList.toggle("current", link === current));
};
if (menuLinks.length) window.addEventListener("scroll", markSection, { passive: true });
