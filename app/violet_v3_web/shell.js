"use strict";
(() => {
  const rail = document.getElementById("rail");
  const toggle = document.querySelector(".menu-btn");
  const close = document.querySelector(".rail-close");
  const scrim = document.getElementById("scrim");
  const main = document.getElementById("main");
  const mobile = matchMedia("(max-width:820px)");
  const collapse = document.querySelector(".rail-collapse");
  const theme = document.querySelector(".theme");
  function setTheme(dark) {
    document.documentElement.classList.toggle("dark", dark);
    theme.title = dark ? "Switch to light mode" : "Switch to dark mode";
    theme.setAttribute("aria-label", theme.title);
    document.querySelector('meta[name="theme-color"]').content = dark ? "#191824" : "#fbfaff";
  }
  try { setTheme(localStorage.getItem("violet-theme") === "dark"); } catch { setTheme(false); }
  theme.addEventListener("click", () => {
    const dark = !document.documentElement.classList.contains("dark");
    setTheme(dark);
    try { localStorage.setItem("violet-theme", dark ? "dark" : "light"); } catch {}
  });
  function drawer(open, restoreFocus = true) {
    document.body.classList.toggle("drawer-open", open);
    toggle.setAttribute("aria-expanded", String(open));
    scrim.hidden = !open;
    main.inert = open;
    rail.inert = mobile.matches && !open;
    if (open) close.focus();
    else if (restoreFocus && mobile.matches) toggle.focus();
  }
  toggle.addEventListener("click", () => {
    if (mobile.matches) return drawer(true);
    document.body.classList.remove("collapsed");
    collapse.focus();
  });
  collapse.addEventListener("click", () => {
    document.body.classList.add("collapsed");
    toggle.focus();
  });
  close.addEventListener("click", () => drawer(false));
  scrim.addEventListener("click", () => drawer(false));
  rail.addEventListener("click", event => {
    if (mobile.matches && event.target.closest("[data-view],[data-new-chat],.history-item,#manage-feedback")) {
      drawer(false, !document.querySelector("dialog[open]"));
    }
  });
  document.addEventListener("keydown", event => {
    if (document.querySelector("dialog[open]")) return;
    if (event.altKey && event.code === "KeyN" && !event.repeat) {
      event.preventDefault();
      document.querySelector("[data-new-chat]").click();
      return;
    }
    if (scrim.hidden) return;
    if (event.key === "Escape") drawer(false);
    if (event.key !== "Tab") return;
    const buttons = [...rail.querySelectorAll("button:not([disabled])")].filter(button => button.offsetWidth);
    const first = buttons[0], last = buttons[buttons.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });
  mobile.addEventListener("change", () => drawer(false, false));
  drawer(false, false);

  const picker = document.getElementById("models");
  document.getElementById("model-picker").addEventListener("click", () => {
    picker.showModal();
    picker.querySelector('[aria-pressed="true"]').focus();
  });
  picker.addEventListener("click", event => {
    if (event.target.closest("[data-mode]")) picker.close();
  });
  for (const dialog of document.querySelectorAll("dialog")) {
    dialog.addEventListener("click", event => {
      if (event.target !== dialog) return;
      const box = dialog.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right ||
          event.clientY < box.top || event.clientY > box.bottom) dialog.close();
    });
  }

  const examples = [...document.querySelectorAll("[data-prompt]")];
  const samples = [
    examples.map(button => button.dataset.prompt),
    ["Two coffees at $3 each", "عبّيت بنزين بـ ٤٠ دولار", "دفعت $6 عالـ taxi ورجعت بالباص بـ $2"],
    ["Breakfast was $8 and coffee was $4", "دفعت ١٥٠ ألف ليرة سرفيس", "Paid $12 for pizza و $7 عالتاكسي"],
    ["Coffee before work for $4", "عبّيت بنزين بـ ٣٠ دولار واشتريت مي بدولار", "أخدت taxi عالجامعة بـ 10 دولار"],
  ];
  let sample = 0;
  document.getElementById("shuffle").addEventListener("click", () => {
    sample = (sample + 1) % samples.length;
    examples.forEach((button, index) => {
      button.dataset.prompt = samples[sample][index];
      button.querySelector("strong").textContent = button.dataset.prompt;
      if (matchMedia("(prefers-reduced-motion: no-preference)").matches) {
        button.animate([{opacity: .3, transform: "translateY(7px)"}, {opacity: 1, transform: "none"}],
          {duration: 280, delay: index * 45, easing: "ease-out", fill: "backwards"});
      }
    });
  });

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
