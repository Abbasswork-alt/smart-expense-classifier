"use strict";
const get = (id) => document.getElementById(id);
const state = { models: [], categories: [], busy: false };
const percent = new Intl.NumberFormat("en", {
  style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1,
});

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function updateControls() {
  get("send").disabled = state.busy || !state.models.length || !get("description").value.trim();
  document.querySelectorAll(".examples button").forEach(button => {
    button.disabled = state.busy || !state.models.length;
  });
}

function setStatus(message, isError = false) {
  get("status").classList.toggle("error", isError);
  get("status").textContent = message;
}

async function requestJson(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "The comparison service could not complete the request.");
  return data;
}

function renderCharts(results = []) {
  const cards = state.models.map((model, i) => {
    const item = results.find(result => result.model === model);
    const card = element("section", "chart-card");
    card.dataset.slot = i;
    const title = element("h3", "model-title", model);
    card.append(title, element("p", "scale", item ? item.score_type : "Awaiting an expense"));
    const list = element("ul", "chart-list");
    list.setAttribute("aria-label", model + " scores by category");
    for (const category of state.categories) {
      const row = element("li");
      const track = element("span", "bar-track");
      const bar = element("span", "bar-fill");
      const value = item?.scores[category];
      if (value !== undefined) bar.style.width = Math.min(100, Math.max(0, value * 100)) + "%";
      else bar.style.width = "0";
      track.setAttribute("aria-hidden", "true");
      track.append(bar);
      row.append(element("span", "", category), track, element("span", "chart-value", value === undefined ? "—" : percent.format(value)));
      list.append(row);
    }
    card.append(list);
    return card;
  });
  get("charts").replaceChildren(...cards);
}

function predictionCard(result, slot) {
  const card = element("section", "reply-card");
  card.dataset.slot = slot;
  const prediction = element("div", "prediction");
  prediction.append(element("span", "category", result.category),
    element("span", "confidence", percent.format(result.confidence)),
    element("span", "score-label", result.score_type));
  card.append(element("h3", "model-title", result.model), prediction);
  const terms = element("div", "terms", result.words.length ? "Supporting words " : "No individual word raised this score.");
  for (const word of result.words) {
    const chip = element("span", "", word);
    chip.dir = "auto";
    terms.append(chip);
  }
  card.append(terms);
  return card;
}

async function submitExpense(event) {
  event.preventDefault();
  const field = get("description");
  const description = field.value.trim();
  if (state.busy || !state.models.length || !description) return;
  state.busy = true;
  updateControls();
  setStatus("Comparing models…");
  try {
    const data = await requestJson("/compare", {method: "POST",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify({description})});
    const reply = element("div", "reply");
    data.results.forEach(result => reply.append(predictionCard(result, state.models.indexOf(result.model))));
    const user = element("p", "user-message", description);
    user.dir = "auto";
    get("welcome").hidden = true;
    get("messages").append(user, reply);
    renderCharts(data.results);
    get("chart-context").textContent = "Scores for “" + description + "”";
    if (field.value.trim() === description) field.value = "";
    setStatus("");
    const scrollRegion = get("scroll-region");
    scrollRegion.scrollTop = scrollRegion.scrollHeight;
  } catch (error) {
    setStatus(error.message || "Could not compare this expense. Try again.", true);
  } finally {
    state.busy = false;
    updateControls();
  }
}

get("composer").addEventListener("submit", submitExpense);
get("description").addEventListener("input", updateControls);
get("description").addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!get("send").disabled) get("composer").requestSubmit();
  }
});
document.querySelectorAll(".examples button").forEach(button => {
  button.addEventListener("click", () => {
    if (state.busy) return;
    get("description").value = button.textContent;
    updateControls();
    get("composer").requestSubmit();
  });
});

async function initialize() {
  updateControls();
  try {
    const data = await requestJson("/models");
    state.models = data.models;
    state.categories = data.classes;
    renderCharts();
    get("connection").textContent = state.models.length + " models ready";
  } catch (error) {
    get("connection").textContent = "Unavailable";
    setStatus(error.message + " Reload this page to reconnect.", true);
  }
  updateControls();
}
initialize();
