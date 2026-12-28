"use strict";

// Chats are temporary. Explicitly saved corrections and learning notes persist.
(() => {
  const get = id => document.getElementById(id);
  const all = selector => [...document.querySelectorAll(selector)];
  const percent = new Intl.NumberFormat("en", {style: "percent", maximumFractionDigits: 1});
  const names = {
    unified: "Unified", english: "English", arabic: "Arabic", mixed: "Arabic + English",
    purchases: "Purchase ensemble", plus: "Violet Plus", semantic: "Encoder + NN + Unified", learned: "Learned bilingual", phase5: "Phase 5 pilot", bilingual: "Bilingual pilot", multiple: "Multiple Unified", top3: "Top 3", all: "All 12",
  };
  const chats = [];
  const expenseCategories = ["Bills", "Entertainment", "Food", "Health", "Other", "Shopping", "Transport"];
  let current;
  let workspace = "chat";
  const openReview = window.location?.pathname === "/review";
  let reviewRows = [];
  let reviewBusy = false;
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

  const mic = get("mic");
  const speechLanguage = get("voice-language");
  const browserRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const localLanguages = (document.body?.dataset.localLanguages || "").split(" ");
  const hint = mic.title;
  let recognition = null;
  if (navigator.language.startsWith("ar")) speechLanguage.value = "ar-LB";

  function finishVoice(message = "") {
    recognition = null;
    mic.setAttribute("aria-pressed", "false");
    mic.setAttribute("aria-label", "Start dictation");
    mic.title = hint;
    speechLanguage.disabled = false;
    get("voice-input").disabled = false;
    setText("voice-status", message);
    syncComposer();
  }

  function cancelVoice() {
    const session = recognition;
    recognition = null;
    session?.abort();
    finishVoice();
  }

  mic.addEventListener("click", () => {
    const localRecording = localLanguages.includes(speechLanguage.value.split("-")[0]) &&
      window.VioletRecorder && navigator.mediaDevices?.getUserMedia && window.MediaRecorder && window.OfflineAudioContext;
    if (speechLanguage.value === "mixed" && !localRecording) {
      setText("voice-status", "English + Arabic needs the local recorder. Open the studio on HTTPS or localhost in a browser that supports microphone recording.");
      return;
    }
    const Recognition = localRecording ? window.VioletRecorder : browserRecognition;
    if (!Recognition || !window.isSecureContext) {
      setText("voice-status", "Dictation needs a supported browser on HTTPS or localhost. You can still type.");
      return;
    }
    if (recognition) {
      setText("voice-status", "Finishing dictation…");
      recognition.stop();
      return;
    }
    const field = get("description");
    let message = localRecording
      ? "No speech detected in the recording. Check the selected microphone and try again."
      : "No speech detected. Try again.";
    try {
      const session = new Recognition();
      recognition = session;
      session.lang = speechLanguage.value;
      speechLanguage.disabled = true;
      get("voice-input").disabled = true;
      mic.setAttribute("aria-pressed", "true");
      mic.setAttribute("aria-label", "Stop dictation");
      mic.title = "Stop dictation";
      syncComposer();
      setText("voice-status", "Starting microphone…");
      session.onstart = () => {
        if (recognition === session) setText("voice-status", localRecording ? "Recording… Tap the mic again to transcribe (30 seconds maximum)." : "Listening… Pause or tap the mic to finish.");
      };
      session.onprocessing = () => {
        if (recognition === session) setText("voice-status", "Transcribing on the Violet server…");
      };
      session.onresult = event => {
        if (recognition !== session) return;
        const text = event.results[0][0].transcript.trim();
        if (!text) return;
        const draft = [field.value.trimEnd(), text].filter(Boolean).join(" ");
        if (draft.length > field.maxLength) {
          message = "Dictation exceeds the character limit. Shorten your draft and try again.";
          return;
        }
        field.value = draft;
        syncComposer();
        message = "";
        field.focus();
      };
      session.onerror = event => {
        if (recognition !== session) return;
        const errors = {
          "not-allowed": "Allow microphone access in your browser and try again.",
          "service-not-allowed": "Your browser has blocked speech recognition.",
          "audio-capture": "Check that your microphone is connected and available.",
          "network": "Couldn’t reach the speech service. Check your connection.",
          "no-speech": "No speech detected. Try again.",
          "language-not-supported": "Try another dictation language."
        };
        finishVoice(event.message || errors[event.error] || "Dictation failed. Try again or type your expense.");
      };
      session.onend = () => {
        if (recognition === session) finishVoice(message);
      };
      session.start();
    } catch {
      finishVoice("Couldn’t start dictation. Check your microphone permissions.");
    }
  });
  window.addEventListener("pagehide", cancelVoice);

  function syncComposer() {
    const field = get("description");
    get("send").disabled = current.busy || !!recognition || !field.value.trim();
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
    get("learning-toggle").checked = !!current.learning;
    get("learning-type-wrap").hidden = !current.learning;
    get("learning-type").value = current.learningKind || "correction";
    get("grok-review").disabled = !!current.learning || effectiveMode() === "plus";
    setText("draft-label", current.learning ? "Feedback message" : "Expense description");
    setText("send-label", current.learning ? "Save feedback" : "Analyze");
    setText("mode-label", names[effectiveMode()]);
    setText("thread-title", current.title || "New chat");
    get("description").placeholder = "Describe your expenses…";
    if (current.learning) get("description").placeholder = "Include the item and what Violet should learn from it…";
    syncComposer();
  }

  function showView(view) {
    if (workspace !== view) window.scrollTo?.(0, 0);
    if (view !== "chat") cancelVoice();
    workspace = view;
    get("chat-view").hidden = view !== "chat";
    get("batch-view").hidden = view !== "batch";
    get("sum-view").hidden = view !== "sum";
    get("review-view").hidden = view !== "review";
    if (window.history && (view === "review" || window.location.pathname === "/review")) {
      window.history.replaceState(null, "", view === "review" ? "/review" : "/");
    }
    if (view === "review") loadReview();
    renderTotals();
    for (const button of all("[data-view]")) {
      const selected = button.dataset.view === view;
      button.classList.toggle("active", selected);
      if (selected) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    }
    setText("thread-title", view === "batch" ? "Batch CSV" : current.title || "New chat");
    setText("page-label", {batch: "Batch CSV", chat: "Expense chat", sum: "Expense totals", review: "Feedback review"}[view]);
  }

  function drawReview() {
    const list = get("review-entries");
    list.replaceChildren();
    const filter = get("review-filter").value;
    const visible = reviewRows.filter(row => filter === "all" || row.status === filter);
    if (!visible.length) {
      list.append(element("p", "review-empty", reviewRows.length ? "No entries in this view." :
        "No feedback yet. Choose “Save as feedback” in Expense chat to submit a note."));
    }
    const labels = {pending: "Pending", approved: "Approved", rejected: "Rejected"};
    for (const row of visible) {
      const card = element("article", "review-entry");
      const header = element("div", "review-meta");
      header.append(element("strong", "", row.kind), element("span", "", labels[row.status]),
        element("small", "", row.created + " UTC"));
      const text = element("p", "", row.text);
      text.dir = "auto";
      const actions = element("div", "review-actions");
      for (const [next, title] of [["approved", "Approve"], ["rejected", "Reject"], ["pending", "Return to pending"]]) {
        if (next === row.status) continue;
        const button = element("button", next === "approved" ? "action" : "retry", title);
        button.type = "button";
        button.disabled = reviewBusy;
        button.addEventListener("click", () => loadReview({id: row.id, status: next, corrected: row.corrected}));
        actions.append(button);
      }
      card.append(header, text, actions);
      if (row.corrected) {
        const detail = element("p", "purchase-review",
          row.item + " · " + names[row.mode] + " predicted " + row.predicted + " (" +
          (row.confidence * 100).toFixed(2) + "%) · Your answer: " + row.corrected);
        card.insertBefore(detail, actions);
      }
      list.append(card);
    }
  }

  async function loadReview(decision) {
    if (reviewBusy) return;
    reviewBusy = true;
    get("review-refresh").disabled = true;
    get("review-entries").replaceChildren();
    status("review-status", decision ? "Saving decision…" : "Loading feedback…");
    try {
      const options = {headers: profileHeaders(true)};
      if (decision) {
        options.method = "POST";
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(decision);
      }
      const data = await request("/api/learning-review", options);
      reviewRows = data.notes;
      status("review-status", decision ? "Decision saved." : "");
      if (decision?.corrected) await compareApproved();
    } catch (error) {
      status("review-status", error.message, true);
      return;
    } finally {
      reviewBusy = false;
      get("review-refresh").disabled = false;
    }
    drawReview();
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

  function renderTotals() {
    if (workspace !== "sum") return;
    const groups = new Map();
    let missing = 0;
    for (const turn of current.turns) {
      if (!["purchases","plus"].includes(turn.mode)) continue;
      for (const item of turn.results || []) {
        if (!Number.isFinite(item.amount)) {
          missing++;
          continue;
        }
        const currency = item.currency || "Currency unspecified";
        if (!groups.has(currency)) groups.set(currency, new Map(expenseCategories.map(name => [name, 0])));
        const categories = groups.get(currency);
        const category = item.confirmedCategory || item.category || "Unclassified";
        categories.set(category, (categories.get(category) || 0) + item.amount);
      }
    }
    const output = get("expense-totals");
    output.replaceChildren();
    const format = value => value.toLocaleString("en-US", {maximumFractionDigits: 6});
    for (const [currency, categories] of groups) {
      const card = element("details", "batch-card");
      const total = [...categories.values()].reduce((sum, amount) => sum + amount, 0);
      const summary = element("summary", "", currency + " total");
      summary.append(element("strong", "expense-total-amount", format(total)));
      const table = element("table", "batch-table");
      table.setAttribute("aria-label", currency + " expenses");
      const header = table.createTHead().insertRow();
      header.append(element("th", "", "Category"), element("th", "", "Amount"));
      const body = table.createTBody();
      for (const [category, amount] of [...categories].sort((a, b) => b[1] - a[1])) {
        const name = element("td", "", category);
        const bar = element("span", "category-bar");
        bar.style.width = (total ? amount / total * 100 : 0) + "%";
        bar.dataset.category = category;
        name.append(bar);
        body.insertRow().append(name, element("td", "", format(amount)));
      }
      card.append(summary, table);
      output.append(card);
    }
    if (!groups.size) {
      const empty = element("div", "totals-empty");
      const back = element("button", "action", "Go to expense chat");
      back.onclick = () => {
        showView("chat");
        get("description").focus();
      };
      empty.append(element("h2", "", "No amounts yet"),
        element("p", "", "Include a price in your expense note to see your totals here."), back);
      output.append(empty);
    }
    if (missing) output.append(element("p", "", "Purchases excluded because the amount is missing: " + missing));
  }

  function activateChat(chat) {
    current = chat;
    get("description").value = chat.draft;
    cancelVoice();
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
    header.append(element("span", "result-category", result.confirmedCategory || result.category ||
      (result.clarification ? "Awaiting clarification" : result.error ? "Unavailable" : "Unclassified")));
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

  function profileHeaders(create = false) {
    try {
      const key = "violet.profile.v1";
      let token = localStorage.getItem(key);
      if (!token && create) {
        token = Array.from(crypto.getRandomValues(new Uint8Array(32)),
          n => n.toString(16).padStart(2, "0")).join("");
        localStorage.setItem(key, token);
      }
      if (token) return {"X-Violet-Profile": token};
    } catch {
      if (create) throw new Error("Enable browser storage to remember purchases.");
    }
    return {};
  }

  async function feedback(method, body) {
    return request("/api/feedback", {
      method, headers: {"Content-Type": "application/json", ...profileHeaders(true)},
      body: JSON.stringify(body),
    });
  }

  async function showCorrections(method = "GET", body) {
    const list = get("feedback-items");
    list.textContent = "Loading…";
    try {
      const {items} = await feedback(method, body);
      list.textContent = Object.keys(items).length ? "" : "No saved corrections yet.";
      for (const [item, label] of Object.entries(items)) {
        const row = element("p", "feedback-entry");
        const name = element("span", "", item + " · " + label);
        name.dir = "auto";
        const remove = element("button", "retry", "Forget");
        remove.onclick = () => showCorrections("DELETE", {item});
        row.append(name, remove);
        list.append(row);
      }
    } catch (error) { list.textContent = error.message; }
  }

  get("manage-feedback").onclick = () => {
    get("feedback-dialog").showModal();
    showCorrections();
  };

  function correctionControls(cell, result, refresh, saveAnswer) {
    const select = element("select");
    select.setAttribute("aria-label", "Change category for " + result.description);
    select.append(new Option("Change category", ""));
    for (const label of result.choices) select.append(new Option(label, label));
    select.disabled = !!result.savingAnswer;
    select.onchange = () => {
      if (!select.value) return;
      if (saveAnswer) { saveAnswer(select.value); return; }
      result.confirmedCategory = select.value;
      result.feedbackMessage = "";
      refresh();
    };
    cell.append(select);
    if (!result.confirmedCategory && result.suggested_category) {
      const suggestion = element("button", "retry", "Similar purchases · " + result.suggested_category);
      suggestion.onclick = () => {
        result.confirmedCategory = result.suggested_category;
        refresh();
      };
      cell.append(suggestion);
    }
    if (result.confirmedCategory && !result.feedbackMessage) {
      const save = element("button", "retry", "Remember for next time");
      save.disabled = !!result.saving;
      save.onclick = async () => {
        if (!window.confirm("Save this item and its categories on the local server for this browser? Anyone using this browser profile can view it.\n\n" +
            result.model_text + " → " + result.confirmedCategory)) return;
        save.disabled = result.saving = true;
        select.disabled = true;
        try {
          await feedback("POST", {item: result.model_text, original: result.original_category || result.category,
            category: result.confirmedCategory, consent: true});
          result.feedbackMessage = "Saved for future purchases";
        } catch (error) {
          result.feedbackError = error.message;
        } finally {
          result.saving = false;
          refresh();
        }
      };
      cell.append(save);
      if (result.feedbackError) cell.append(element("small", "error-text", result.feedbackError));
    }
    if (result.feedbackMessage) cell.append(element("small", "purchase-review", result.feedbackMessage));
  }

  function purchaseTable(results, refresh, useGrok, learn, turn) {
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
      const saveAnswer = result.clarification?.kind === "low_confidence" ? async label => {
        if (result.savingAnswer) return;
        result.savingAnswer = true;
        result.answerError = "";
        refresh();
        try {
          result.answerId ||= Array.from(crypto.getRandomValues(new Uint8Array(16)),
            n => n.toString(16).padStart(2, "0")).join("");
          await request("/api/clarification-labels", {
            method: "POST", headers: {"Content-Type": "application/json", ...profileHeaders(true)},
            body: JSON.stringify({id: result.answerId, text: turn.description, item: result.description,
              model_text: result.model_text, mode: turn.mode, predicted: result.category,
              confidence: result.score, corrected: label}),
          });
          result.confirmedCategory = label;
          result.feedbackMessage = "";
        } catch (error) {
          result.answerError = error.message + " Choose the category again to retry.";
        } finally {
          result.savingAnswer = false;
          refresh();
        }
      } : null;
      const label = result.confirmedCategory || result.category || "Unclassified";
      const chip = element("span", "category-chip", label);
      chip.dataset.category = label;
      category.append(chip);
      if (result.confirmedCategory) {
        category.append(element("small", "purchase-review", "Confirmed by you"));
        if (saveAnswer) category.append(element("small", "purchase-review", "Saved to Feedback review"));
      } else if (result.personalized) {
        category.append(element("small", "purchase-review", "Saved correction · model predicted " + result.original_category));
      } else if (saveAnswer) {
        const actions = element("div", "answer-actions");
        const confirm = element("button", "retry", "Confirm " + result.category);
        confirm.type = "button";
        confirm.disabled = !!result.savingAnswer;
        confirm.onclick = () => saveAnswer(result.category);
        const change = element("select");
        change.setAttribute("aria-label", "Correct category for " + result.description);
        change.append(new Option("Change…", ""));
        for (const label of Object.values(result.clarification.options)) {
          if (label !== result.category) change.append(new Option(label, label));
        }
        change.disabled = !!result.savingAnswer;
        change.onchange = () => { if (change.value) saveAnswer(change.value); };
        actions.append(confirm, change);
        category.replaceChildren(actions, element("small", "answer-note",
          result.savingAnswer ? "Saving…" : "Your answer goes to Feedback review."));
      } else if (result.clarification) {
        category.replaceChildren(element("p", "clarification", result.clarification.question));
        const confirm = (label, reason) => {
          if (result.confirmedCategory) return;
          result.confirmedCategory = label;
          result.review = {status: "Confirmed by you", reason};
          renderTotals();
          refresh();
        };
        for (const [meaning, label] of Object.entries(result.clarification.options)) {
          const button = element("button", "retry", meaning);
          button.type = "button";
          button.onclick = () => confirm(label, meaning);
          category.append(button);
        }
        if (useGrok && result.clarification.kind === "musakhan") {
          const form = element("form");
          const input = element("input");
          input.placeholder = "Type your answer · اكتب جوابك";
          input.setAttribute("aria-label", input.placeholder);
          input.maxLength = 500;
          input.dir = "auto";
          const send = element("button", "retry", "Interpret with Groq");
          const message = element("small", "purchase-review");
          message.setAttribute("role", "status");
          form.onsubmit = async event => {
            event.preventDefault();
            if (!input.value.trim() || send.disabled) return;
            if (!get("grok-review").checked) {
              message.textContent = "Groq is off. Choose a meaning above.";
              return;
            }
            send.disabled = true;
            input.readOnly = true;
            message.textContent = "Interpreting…";
            try {
              const data = await request("/api/clarify", {
                method: "POST", headers: {"Content-Type": "application/json"},
                body: JSON.stringify({kind: "musakhan", groq_enabled: true, reply: input.value.trim()}),
              });
              if (Object.values(result.clarification.options).includes(data.category)) {
                confirm(data.category, "Groq interpreted your reply: " + input.value.trim());
              } else {
                message.textContent = "No clear interpretation. Rephrase or choose a meaning above.";
              }
            } catch {
              message.textContent = "Groq is unavailable. Choose a meaning above or retry.";
            } finally {
              send.disabled = false;
              input.readOnly = false;
            }
          };
          form.append(input, send, message);
          category.append(form);
        }
      } else if (result.review?.status === "Needs review") {
        const flag = element("small", "purchase-review", "Needs review");
        flag.title = result.review.reason;
        category.append(flag);
        if (!learn && result.choices?.length) {
          const select = element("select");
          select.setAttribute("aria-label", "Confirm category for " + result.description);
          select.append(new Option("Choose category / اختار الفئة", ""));
          for (const label of result.choices) select.append(new Option(label, label));
          select.onchange = () => {
            if (!select.value) return;
            result.confirmedCategory = select.value;
            renderTotals();
            chip.textContent = select.value;
            chip.dataset.category = select.value;
            category.replaceChildren(chip);
            category.append(element("small", "purchase-review", "Confirmed by you"));
          };
          category.append(select);
        }
      }
      if (learn && result.model_text && result.category && (!result.clarification || result.confirmedCategory)) {
        correctionControls(category, result, refresh, saveAnswer);
      }
      if (result.answerError) category.append(element("small", "error-text", result.answerError));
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
    heading.append(element("span", "reply-name", "Violet"), element("span", "reply-mode", turn.learningKind || names[turn.mode]));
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
    } else if (turn.learningKind) {
      reply.append(element("p", "reply-summary", turn.saved ? "Feedback saved for training review." : "Saving feedback…"));
    } else if (!turn.results) {
      reply.setAttribute("aria-busy", "true");
      reply.append(element("p", "pending", turn.mode === "all" ? "Running the 12 classifiers…" : "Classifying expense…"));
    } else if (["multiple","phase5","bilingual","learned","semantic","purchases","plus"].includes(turn.mode) && !turn.results.length) {
      reply.append(element("p", "reply-summary", turn.message || "No completed purchase detected."));
    } else {
      reply.append(element("h3", "reply-summary", ["multiple","phase5","bilingual","learned","semantic","purchases","plus"].includes(turn.mode) ? turn.results.length + (turn.results.length === 1 ? " purchase" : " purchases") : resultSummary(turn.results)));
      const cards = element("div", "result-list");
      cards.append(...turn.results.map(result => modelCard(result, turn)));
      if (["multiple","phase5","bilingual","learned","semantic","purchases","plus"].includes(turn.mode)) {
        if (turn.feedbackWarning) reply.append(element("p", "error-text", turn.feedbackWarning));
        reply.append(purchaseTable(turn.results, () => updateTurn(chat, turn), turn.useGrok,
          ["purchases","plus"].includes(turn.mode), turn));
        const details = element("details", "purchase-evidence");
        details.append(element("summary", null, "Scores and review status"), cards);
        reply.append(details);
      } else {
        reply.append(cards);
      }
    }
    if (turn.grokReview) {
      reply.append(element("h3", "reply-summary", "Groq assistance"), element("p", "", turn.grokReview));
    }
    article.append(user, reply);
    return article;
  }

  function updateTurn(chat, turn, scroll = false) {
    if (chat !== current || !chat.turns.includes(turn)) return;
    renderTotals();
    const thread = get("thread");
    const node = renderTurn(chat, turn);
    const previous = thread.children[chat.turns.indexOf(turn)];
    if (previous) previous.replaceWith(node);
    else thread.append(node);
    if (workspace === "chat" && scroll) {
      const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
      node.scrollIntoView({block: "nearest", behavior: reduce ? "instant" : "smooth"});
    }
  }

  async function performAnalysis(chat, turn) {
    if (chat.busy) return;
    chat.busy = true;
    turn.error = "";
    updateTurn(chat, turn, true);
    if (current === chat) syncComposer();
    try {
      if (turn.learningKind) {
        const data = await request("/api/learning-notes", {
          method: "POST", headers: {"Content-Type": "application/json", ...profileHeaders(true)},
          body: JSON.stringify({id: turn.noteId, kind: turn.learningKind, text: turn.description, consent: true}),
        });
        if (!data.saved) throw new Error("Feedback could not be saved. Try again.");
        turn.saved = true;
        return;
      }
      const data = await request("/api/analyze", {
        method: "POST", headers: {"Content-Type": "application/json", ...profileHeaders()},
        body: JSON.stringify({mode: turn.mode, description: turn.description, grok_review: turn.useGrok}),
      });
      turn.feedbackWarning = data.feedback_warning;
      turn.grokReview = data.grok_review;
      turn.results = data.results;
      for (const result of turn.results) {
        result.choices = (await window.violetModels).classes;
        if (["purchases","plus"].includes(turn.mode) && !result.clarification &&
            result.category && Number.isFinite(result.score) && result.score < 0.75) {
          const options = Object.fromEntries(result.choices.map(label => [label, label]));
          result.clarification = {kind: "low_confidence", question: "Did you mean " + result.category +
            "? Choose a category to save your answer in Feedback review.", options};
        }
      }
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
    if (!description || current.busy || recognition) return;
    const turn = {description, useGrok: effectiveMode() !== "plus" && get("grok-review").checked,
      mode: effectiveMode(), expanded: new Set()};
    if (current.learning) {
      turn.learningKind = get("learning-type").value;
      turn.noteId = Array.from(crypto.getRandomValues(new Uint8Array(16)),
        n => n.toString(16).padStart(2, "0")).join("");
      current.learning = false;
      renderControls();
    }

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
    link.onclick = null;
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
      if (window.VioletAndroid) {
        link.onclick = event => {
          event.preventDefault();
          window.VioletAndroid.saveCsv(link.download, data.csv);
        };
      }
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
  get("show-totals").addEventListener("click", () => showView("sum"));
  get("composer").addEventListener("submit", submit);
  get("review-refresh").addEventListener("click", () => loadReview());
  async function compareApproved() {
    const button = get("train-approved");
    button.disabled = true;
    status("comparison-status", "Training and testing a private candidate…");
    try {
      const r = await request("/api/learning-comparison", {method: "POST",
        headers: {"Content-Type": "application/json", ...profileHeaders(true)}, body: "{}"});
      const score = n => n + "/" + r.tested + " (" + (100*n/r.tested).toFixed(2) + "%)";
      status("comparison-status", r.trained ? "Trained on " + r.used + " distinct items from " + r.approved +
        " approved answers. Synthetic benchmark accuracy: current " + score(r.baseline) +
        ", candidate " + score(r.candidate) + "." : r.message);
    } catch (error) { status("comparison-status", error.message, true); }
    finally { button.disabled = false; }
  }
  get("train-approved").addEventListener("click", compareApproved);
  get("review-filter").addEventListener("change", drawReview);
  get("learning-toggle").addEventListener("change", () => {
    current.learning = get("learning-toggle").checked;
    renderControls();
  });
  get("learning-type").addEventListener("change", () => {
    current.learningKind = get("learning-type").value;
  });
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
  if (openReview) showView("review");
  window.violetModels = request("/api/models");
  window.violetModels.then(metadata => {
    const selector = get("language");
    for (const option of selector.options) {
      const mode = metadata.modes.find(item => item.id === option.value);
      if (mode && !mode.available) { option.disabled = true; option.textContent += " (unavailable)"; }
    }
    for (const button of all("[data-mode]")) {
      const mode = metadata.modes.find(item => item.id === button.dataset.mode);
      if (!mode && ["phase5","bilingual","plus"].includes(button.dataset.mode)) {
        button.disabled = true;
        button.title = "Start the updated server to use this pilot";
      }
      if (mode && !mode.available) { button.disabled = true; button.title = "Model files are unavailable"; }
    }
    setText("model-count", String(metadata.candidates.length));
  }).catch(error => status("status", error.message, true));
})();
