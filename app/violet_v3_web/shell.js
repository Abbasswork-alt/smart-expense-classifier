"use strict";
(() => {
  const rail = document.getElementById("rail");
  const toggle = document.querySelector(".menu-btn");
  const close = document.querySelector(".rail-close");
  const scrim = document.getElementById("scrim");
  const main = document.getElementById("main");
  const mobile = matchMedia("(max-width:820px)");
  function drawer(open, restoreFocus = true) {
    document.body.classList.toggle("drawer-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    scrim.hidden = !open;
    main.inert = open;
    rail.inert = mobile.matches && !open;
    if (open) close.focus();
    else if (restoreFocus && mobile.matches) toggle.focus();
  }
  toggle.addEventListener("click", () => drawer(true));
  close.addEventListener("click", () => drawer(false));
  scrim.addEventListener("click", () => drawer(false));
  rail.addEventListener("click", event => {
    if (mobile.matches && event.target.closest("[data-view],[data-new-chat],.history-item")) drawer(false);
  });
  document.addEventListener("keydown", event => {
    if (scrim.hidden) return;
    if (event.key === "Escape") drawer(false);
    if (event.key !== "Tab") return;
    const buttons = [...rail.querySelectorAll("button:not([disabled])")];
    const first = buttons[0], last = buttons[buttons.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });
  mobile.addEventListener("change", () => drawer(false, false));
  drawer(false, false);

  const guide = document.getElementById("guide");
  const ranking = document.getElementById("ranking");
  document.querySelector("[data-guide]").addEventListener("click", async () => {
    guide.showModal();
    if (ranking.childElementCount) return;
    ranking.textContent = "Loading the model ranking…";
    try {
      const catalog = await window.violetModels;
      const label = document.createElement("p");
      label.textContent = "Validation macro-F1 averaged across the four sources";
      const list = document.createElement("ol");
      list.className = "rank-list";
      for (const candidate of catalog.candidates) {
        const row = document.createElement("li");
        const score = document.createElement("span");
        score.textContent = (candidate.validation_mean_source_macro_f1 * 100).toFixed(2) + "%";
        row.append(candidate.name, score);
        list.append(row);
      }
      ranking.replaceChildren(label, list);
    } catch { ranking.textContent = "Model ranking unavailable."; }
  });
  document.getElementById("guide-close").addEventListener("click", () => guide.close());
})();
