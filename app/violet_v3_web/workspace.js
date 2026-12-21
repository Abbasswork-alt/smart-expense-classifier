"use strict";

// Expense text, chat history and batch downloads live only in this page session.
(() => {
  const get = id => document.getElementById(id);
  const all = selector => [...document.querySelectorAll(selector)];
  const percent = new Intl.NumberFormat("en", {style: "percent", maximumFractionDigits: 1});
  const names = {
    unified: "Unified", english: "English", arabic: "Arabic", mixed: "Arabic + English",
    purchases: "Purchase ensemble", semantic: "Encoder + NN + Unified", learned: "Learned bilingual", phase5: "Phase 5 pilot", bilingual: "Bilingual pilot", multiple: "Multiple Unified", top3: "Top 3", all: "All 12",
  };
  const chats = [];
  let current;
  let workspace = "chat";
  let csvFile;
  let csvPreview;
  let csvBusy = false;
  let csvRevision = 0;
  let downloadUrl;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function setText(id, text) {
    const node = get(id);
    if (node) node.textContent = text;
  }

  function status(id, text, error = false) {
    const node = get(id);
    node.textContent = text;
    node.classList.toggle("error-text", error);
  }

  async function request(url, options) {
    let response;
    try {
      response = await fetch(url, options);
    } catch {
      throw new Error("Couldn’t reach Violet. Check the connection and try again.");
    }
    let data;
    try {
      data = await response.json();
    } catch {
      throw new Error("Violet couldn’t read the server response. Try again.");
    }
    if (!response.ok) throw new Error(data.error || "Violet couldn’t complete this request. Try again.");
    return data;
  }

  function effectiveMode() {
    return current.mode === "unified" ? current.language : current.mode;
  }

  function syncComposer() {
    const field = get("description");
    get("send").disabled = current.busy || !field.value.trim();
    get("composer").setAttribute("aria-busy", String(current.busy));
    current.draft = field.value;
  }

  function renderControls() {
    const standbyEnabled = get("enable-standby").checked;
    if (!standbyEnabled) current.mode = "purchases";
    for (const button of all("[data-mode]")) {
      button.hidden = !standbyEnabled && button.dataset.mode !== "purchases";
      const selected = button.dataset.mode === current.mode;
      button.setAttribute("aria-pressed", String(selected));
      button.classList.toggle("active", selected);
    }
    get("language-wrap").hidden = current.mode !== "unified";
    get("language").value = current.language;
    setText("mode-label", names[effectiveMode()]);
    setText("thread-title", current.title || "New chat");
    get("description").placeholder = ["multiple","phase5","bilingual","learned","semantic","purchases"].includes(effectiveMode()) ? "Try “دفعت 10 دولار عالبنزين و5 دولار عالقهوة”" : "What did you buy or pay for?";
    syncComposer();
  }

  function showView(view) {
    workspace = view;
    get("chat-view").hidden = view !== "chat";
    get("batch-view").hidden = view !== "batch";
    for (const button of all("[data-view]")) {
      const selected = button.dataset.view === view;
      button.classList.toggle("active", selected);
      if (selected) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    }
    setText("thread-title", view === "batch" ? "Batch CSV" : current.title || "New chat");
    setText("page-label", view === "batch" ? "Batch CSV" : "Expense chat");
  }

  function renderHistory() {
    const container = get("history");
    container.replaceChildren();
    // Unsent drafts get a history entry so changing conversations never discards input.
    for (const chat of [...chats].reverse().filter(chat => chat.title || chat.draft.trim())) {
      const button = element("button", "history-item", chat.title || chat.draft.trim());
      button.type = "button";
      button.dir = "auto";
      button.title = chat.title || chat.draft.trim();
      if (current === chat) button.setAttribute("aria-current", "true");
      button.addEventListener("click", () => activateChat(chat));
      container.append(button);
    }
    const empty = get("history-empty");
    if (empty) empty.hidden = !!container.childElementCount;
  }

  function activateChat(chat) {
    current = chat;
    get("description").value = chat.draft;
    showView("chat");
    renderControls();
    renderHistory();
    get("welcome").hidden = !!chat.turns.length;
    get("clear-chat").disabled = !chat.turns.length;
    get("thread").replaceChildren(...chat.turns.map(turn => renderTurn(chat, turn)));
    status("status", "");
  }

  function newChat() {
    if (current && !current.turns.length && !current.draft.trim()) {
      current.mode = "purchases";
      current.language = "unified";
      activateChat(current);
    } else {
      const chat = {mode: "purchases", language: "unified", title: "", draft: "", busy: false, turns: []};
      chats.push(chat);
      activateChat(chat);
    }
  }

  function scoreBreakdown(result) {
    const panel = element("div", "result-details");
    const scores = Object.entries(result.scores || {}).filter(([, score]) => Number.isFinite(score));
    if (scores.length) {
      panel.append(element("h4", "detail-label", result.score_kind === "Vote share" ? "Votes by category" : "Scores by category"));
      const bars = element("ul", "score-bars");
      for (const [category, value] of scores.sort((a, b) => b[1] - a[1])) {
        const row = element("li", "score-row");
        const track = element("span", "score-track");
        track.setAttribute("aria-hidden", "true");
        const fill = element("span", "score-fill");
        fill.style.width = `${Math.min(1, Math.max(0, value)) * 100}%`;
        track.append(fill);
        row.append(element("span", "score-category", category), track, element("span", "score-value", percent.format(value)));
        bars.append(row);
      }
      panel.append(bars);
    }
    if (result.words?.length) {
      panel.append(element("h4", "detail-label", "Supporting words"));
      const list = element("div", "word-list");
      for (const word of result.words) {
        const chip = element("span", "word-chip", word);
        chip.dir = "auto";
        list.append(chip);
      }
      panel.append(list);
    }
    if (result.review) {
      const reason = result.review.reason ? ` · ${result.review.reason}` : "";
      panel.append(element("p", "review-detail", result.review.status + reason));
    }
    return panel;
  }

  function modelCard(result, turn) {
    const hasDetails = Object.keys(result.scores || {}).length || result.words?.length || result.review;
    const card = element(hasDetails ? "details" : "div", "model-result");
    const header = element(hasDetails ? "summary" : "div", "result-header");
    header.append(element("span", "result-model", result.description ? result.name + " · " + result.description : result.name));
    header.append(element("span", "result-category", result.category || (result.error ? "Unavailable" : "Unclassified")));
    if (Number.isFinite(result.score)) {
      const score = element("span", "result-score", percent.format(result.score));
      score.append(element("small", "score-kind", result.score_kind === "Vote share" ? " vote share" : result.score_kind === "Pilot score" ? " pilot score" : " confidence"));
      header.append(score);
    }
    if (result.review) {
      const reviewClass = result.review.status === "Needs review" ? "review-flag" : "review-accepted";
      header.append(element("span", reviewClass, result.review.status));
    }
    card.append(header);
    if (result.error) card.append(element("p", "model-error", result.error));
    if (hasDetails) {
      if (result.model_text && result.model_text !== result.description) {
        const evidence = element("p", "review-detail", "Classified from “" + result.model_text + "”");
        evidence.dir = "auto";
        card.append(evidence);
      }
      card.append(scoreBreakdown(result));
      card.open = turn.expanded.has(result.name);
      card.addEventListener("toggle", () => {
        if (card.open) turn.expanded.add(result.name);
        else turn.expanded.delete(result.name);
      });
    }
    return card;
  }

  function resultSummary(results) {
    const valid = results.filter(result => result.category && !result.error);
    if (!valid.length) return results.find(result => result.review?.reason)?.review.reason || "No category returned";
    if (results.length === 1) return valid[0].category;
    const counts = new Map();
    for (const result of valid) counts.set(result.category, (counts.get(result.category) || 0) + 1);
    const ordered = [...counts].sort((a, b) => b[1] - a[1]);
    const [category, count] = ordered[0];
    const tied = ordered.filter(([, n]) => n === count).map(([label]) => label);
    const summary = tied.length > 1
      ? `Split result · ${tied.join(" / ")} (${count} each)`
      : `${count} of ${valid.length} models chose ${category}`;
    const missing = results.length - valid.length;
    return missing ? `${summary} · ${missing} unavailable` : summary;
  }

  function purchaseTable(results) {
    const table = element("table", "purchase-table");
    table.setAttribute("aria-label", "Purchases, amounts and categories");
    const head = table.createTHead().insertRow();
    for (const label of ["Purchase", "Amount", "Category"]) {
      const cell = element("th", null, label);
      cell.scope = "col";
      head.append(cell);
    }
    const body = table.createTBody();
    for (const result of results) {
      const row = body.insertRow();
      const description = row.insertCell();
      description.dir = "auto";
      description.textContent = result.description;
      const amount = row.insertCell();
      amount.dir = "ltr";
      amount.textContent = result.amount == null ? "—" :
        result.amount.toLocaleString("en-US", {maximumFractionDigits: 6}) + " " + (result.currency || "");
      const note = {correction: "Corrected amount", personal_share: "Your share", total: "Receipt total"}[result.resolution];
      if (note) amount.append(element("small", "amount-note", note));
      if (result.amount != null && !result.currency) {
        amount.append(element("small", "purchase-review", "Confirm currency"));
      }
      const category = row.insertCell();
      category.textContent = result.confirmedCategory || result.category || "Unclassified";
      if (result.confirmedCategory) {
        category.append(element("small", "purchase-review", "Confirmed by you"));
      } else if (result.review?.status === "Needs review") {
        const flag = element("small", "purchase-review", "Needs review");
        flag.title = result.review.reason;
        category.append(flag);
        if (result.choices?.length) {
          const select = element("select");
          select.setAttribute("aria-label", "Confirm category for " + result.description);
          select.append(new Option("Choose category / اختار الفئة", ""));
          for (const label of result.choices) select.append(new Option(label, label));
          select.onchange = () => {
            if (!select.value) return;
            result.confirmedCategory = select.value;
            category.textContent = select.value;
            category.append(element("small", "purchase-review", "Confirmed by you"));
          };
          category.append(select);
        }
      }
    }
    return table;
  }

  function renderTurn(chat, turn) {
    const article = element("article", "turn");
    const user = element("div", "user-message");
    const text = element("p", "user-text", turn.description);
    text.dir = "auto";
    user.append(element("span", "user-label", "You"), text);
    const reply = element("div", "reply");
    const heading = element("div", "reply-heading");
    heading.append(element("span", "reply-name", "Violet"), element("span", "reply-mode", names[turn.mode]));
    const remove = element("button", "chat-delete", "Delete message");
    remove.type = "button";
    remove.addEventListener("click", () => {
      chat.turns = chat.turns.filter(item => item !== turn);
      chat.title = chat.turns[0]?.description || "";
      activateChat(chat);
    });
    user.append(remove);
    reply.append(heading);
    if (turn.error) {
      reply.append(element("p", "error-text", turn.error));
      const retry = element("button", "retry", "Try again");
      retry.type = "button";
      retry.addEventListener("click", () => performAnalysis(chat, turn));
      reply.append(retry);
    } else if (!turn.results) {
      reply.setAttribute("aria-busy", "true");
      reply.append(element("p", "pending", turn.mode === "all" ? "Running the 12 classifiers…" : "Classifying expense…"));
    } else if (["multiple","phase5","bilingual","learned","semantic","purchases"].includes(turn.mode) && !turn.results.length) {
      reply.append(element("p", "reply-summary", turn.message || "No completed purchase detected."));
    } else {
      reply.append(element("h3", "reply-summary", ["multiple","phase5","bilingual","learned","semantic","purchases"].includes(turn.mode) ? turn.results.length + (turn.results.length === 1 ? " purchase" : " purchases") : resultSummary(turn.results)));
      const cards = element("div", "result-list");
      cards.append(...turn.results.map(result => modelCard(result, turn)));
      if (["multiple","phase5","bilingual","learned","semantic","purchases"].includes(turn.mode)) {
        reply.append(purchaseTable(turn.results));
        const details = element("details", "purchase-evidence");
        details.append(element("summary", null, "Scores and review status"), cards);
        reply.append(details);
      } else {
        reply.append(cards);
      }
    }
    article.append(user, reply);
    return article;
  }

  function updateTurn(chat, turn, scroll = false) {
    if (chat !== current || !chat.turns.includes(turn)) return;
    const thread = get("thread");
    const node = renderTurn(chat, turn);
    const previous = thread.children[chat.turns.indexOf(turn)];
    if (previous) previous.replaceWith(node);
    else thread.append(node);
    if (workspace === "chat" && scroll) node.scrollIntoView({block: "nearest"});
  }

  async function performAnalysis(chat, turn) {
    if (chat.busy) return;
    chat.busy = true;
    turn.error = "";
    updateTurn(chat, turn, true);
    if (current === chat) syncComposer();
    try {
      const data = await request("/api/analyze", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({mode: turn.mode, description: turn.description}),
      });
      turn.results = data.results;
      for (const result of turn.results) result.choices = (await window.violetModels).classes;
      turn.message = data.message;
    } catch (error) {
      turn.error = error.message;
    } finally {
      chat.busy = false;
      if (current === chat) {
        updateTurn(chat, turn);
        syncComposer();
      }
    }
  }

  function submit(event) {
    event.preventDefault();
    const field = get("description");
    const description = field.value.trim();
    if (!description || current.busy) return;
    const turn = {description, mode: effectiveMode(), expanded: new Set()};
    current.turns.push(turn);
    if (!current.title) current.title = description;
    current.draft = "";
    field.value = "";
    get("welcome").hidden = true;
    get("clear-chat").disabled = false;
    status("status", "");
    setText("thread-title", current.title);
    renderHistory();
    performAnalysis(current, turn);
    field.focus({preventScroll: true});
  }

  function clearDownload() {
    if (downloadUrl) URL.revokeObjectURL(downloadUrl);
    downloadUrl = null;
    const link = get("csv-download");
    link.hidden = true;
    link.removeAttribute("href");
  }

  function updateBatchControls() {
    get("csv-column").disabled = csvBusy || !csvPreview;
    get("csv-run").disabled = csvBusy || !csvPreview?.row_count;
  }

  function renderTable(data) {
    const table = element("table", "batch-table");
    const head = table.createTHead().insertRow();
    for (const label of data.header) {
      const cell = element("th", null, label);
      cell.scope = "col";
      cell.dir = "auto";
      head.append(cell);
    }
    const body = table.createTBody();
    for (const values of data.rows) {
      const row = body.insertRow();
      for (const value of values) {
        const cell = row.insertCell();
        cell.dir = "auto";
        cell.textContent = value ?? "";
      }
    }
    const caption = element("caption", "batch-preview-caption", `Preview · ${data.rows.length} of ${data.row_count} rows`);
    table.prepend(caption);
    get("csv-preview").replaceChildren(table);
  }

  async function selectFile(file) {
    const revision = ++csvRevision;
    csvFile = file;
    csvPreview = null;
    csvBusy = !!file;
    clearDownload();
    get("csv-preview").replaceChildren();
    get("csv-column").replaceChildren();
    setText("csv-filename", file?.name || "");
    updateBatchControls();
    status("csv-status", file ? "Reading CSV…" : "");
    if (!file) return;
    try {
      const data = await request("/api/batch/preview", {method: "POST", body: file});
      if (revision !== csvRevision) return;
      csvPreview = data;
      const selector = get("csv-column");
      for (const [index, name] of data.header.entries()) selector.add(new Option(`${index + 1}. ${name || "(unnamed)"}`, String(index)));
      const likely = data.header.findIndex(name => /^(description|expense description|note|expense|text)$/i.test(name.trim()));
      selector.selectedIndex = Math.max(0, likely);
      renderTable(data);
      status("csv-status", data.row_count ? `${file.name} · ${data.row_count} rows` : "This file contains a header and zero expense rows.");
    } catch (error) {
      if (revision === csvRevision) status("csv-status", error.message, true);
    } finally {
      if (revision === csvRevision) { csvBusy = false; updateBatchControls(); }
    }
  }

  async function classifyFile() {
    if (csvBusy || !csvFile || !csvPreview?.row_count) return;
    const revision = csvRevision;
    csvBusy = true;
    updateBatchControls();
    clearDownload();
    status("csv-status", "Classifying expenses with the Purchase ensemble…");
    try {
      const column = encodeURIComponent(get("csv-column").value);
      const data = await request(`/api/batch?column=${column}`, {method: "POST", body: csvFile});
      if (revision !== csvRevision) return;
      renderTable(data);
      downloadUrl = URL.createObjectURL(new Blob([data.csv], {type: "text/csv;charset=utf-8"}));
      const link = get("csv-download");
      link.href = downloadUrl;
      link.download = `${csvFile.name.replace(/\.csv$/i, "")}-classified.csv`;
      link.hidden = false;
      status("csv-status", `${data.row_count} rows classified. Your CSV is ready to download.`);
    } catch (error) {
      if (revision === csvRevision) status("csv-status", error.message, true);
    } finally {
      if (revision === csvRevision) { csvBusy = false; updateBatchControls(); }
    }
  }

  for (const button of all("[data-mode]")) {
    button.addEventListener("click", () => {
      current.mode = button.dataset.mode;
      renderControls();
    });
  }
  get("enable-standby").addEventListener("change", renderControls);
  get("language").addEventListener("change", event => {
    current.language = event.target.value;
    renderControls();
  });
  for (const button of all("[data-prompt]")) {
    button.addEventListener("click", () => {
      const field = get("description");
      field.value = button.dataset.prompt || button.textContent.trim();
      syncComposer();
      field.focus();
    });
  }
  for (const button of all("[data-new-chat]")) button.addEventListener("click", () => {
    newChat();
    get("description").focus();
  });
  for (const button of all("[data-view]")) button.addEventListener("click", () => showView(button.dataset.view));
  get("composer").addEventListener("submit", submit);
  get("description").addEventListener("input", syncComposer);
  get("description").addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
      event.preventDefault();
      if (!get("send").disabled) get("composer").requestSubmit();
    }
  });
  get("csv-file").addEventListener("change", event => selectFile(event.target.files[0]));
  get("csv-column").addEventListener("change", () => {
    clearDownload();
    if (csvPreview) renderTable(csvPreview);
    status("csv-status", "Description column updated.");
  });
  get("csv-run").addEventListener("click", classifyFile);
  const zone = get("csv-drop");
  if (zone) {
    zone.addEventListener("dragover", event => { event.preventDefault(); zone.classList.add("dragging"); });
    zone.addEventListener("dragleave", () => zone.classList.remove("dragging"));
    zone.addEventListener("drop", event => {
      event.preventDefault();
      zone.classList.remove("dragging");
      if (event.dataTransfer.files.length) {
        get("csv-file").files = event.dataTransfer.files;
        selectFile(event.dataTransfer.files[0]);
      }
    });
  }
  get("clear-chat").addEventListener("click", () => {
    if (!window.confirm("Delete every message and answer in this chat?")) return;
    current.turns = [];
    current.title = "";
    current.draft = "";
    activateChat(current);
  });
  updateBatchControls();
  clearDownload();
  newChat();
  window.violetModels = request("/api/models");
  window.violetModels.then(metadata => {
    const selector = get("language");
    for (const option of selector.options) {
      const mode = metadata.modes.find(item => item.id === option.value);
      if (mode && !mode.available) { option.disabled = true; option.textContent += " (unavailable)"; }
    }
    for (const button of all("[data-mode]")) {
      const mode = metadata.modes.find(item => item.id === button.dataset.mode);
      if (!mode && ["phase5","bilingual"].includes(button.dataset.mode)) {
        button.disabled = true;
        button.title = "Start the updated server to use this pilot";
      }
      if (mode && !mode.available) { button.disabled = true; button.title = "Model files are unavailable"; }
    }
    setText("model-count", String(metadata.candidates.length));
  }).catch(error => status("status", error.message, true));
})();
