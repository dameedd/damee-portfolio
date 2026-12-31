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

buttons.forEach((button) => button.addEventListener("click", () => {
  buttons.forEach((b) => b.classList.toggle("active", b === button));
  category = button.dataset.filter;
  applyFilter();
}));
search?.addEventListener("input", applyFilter);
