const $ = selector => document.querySelector(selector);
const form = $("#chat");
const input = $("#question");
const status = $("#status");
const submit = $("#submit");
const language = $("#language");
const paths = [...document.querySelectorAll("[data-path]")];
const pathLabels = { documentaire: "doc", analyse: "analysis", rapport: "report" };
const rtl = ["ar", "ary"];
const htmlLanguage = lang => lang === "ary" ? "ar-MA" : lang;
let path = "documentaire";
let catalog;

function add(parent, tag, text = "", className) {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  parent.append(element);
  return element;
}

function localized(lang) {
  return catalog[lang];
}

function num(value, lang) {
  return value === null ? "—" : new Intl.NumberFormat(lang === "ary" ? "ar-MA" : lang, {
    maximumFractionDigits: 4, numberingSystem: "latn",
  }).format(value);
}

function period(bounds) {
  return bounds.debut === bounds.fin ? bounds.debut : `${bounds.debut} – ${bounds.fin}`;
}

function safeTechnical(parent, text) {
  const code = add(parent, "code", text);
  code.dir = "ltr";
}

function scopeLine(parent, filters, labels) {
  const line = add(parent, "p", "", "scope-line");
  const pieces = [
    [labels.period, period(filters)],
    [labels.destination, labels.dimensions?.[filters.destination] ?? filters.destination ?? labels.all],
    [labels.market, labels.dimensions?.[filters.marche] ?? filters.marche ?? labels.all],
  ];
  for (const [label, value] of pieces) {
    const chip = add(line, "span", "", "scope-chip");
    add(chip, "small", label);
    const field = add(chip, "bdi", value);
    if (label === labels.period) field.dir = "ltr";
  }
  if (filters.reference) {
    const chip = add(line, "span", "", "scope-chip");
    add(chip, "small", labels.reference);
    add(chip, "bdi", period(filters.reference)).dir = "ltr";
  }
}

function evidence(parent, data, labels) {
  const indicators = Object.entries(data.donnees.indicateurs);
  const details = add(parent, "details", "", "disclosure");
  add(details, "summary", labels.sources);
  const contents = add(details, "div", "", "evidence");
  const links = new Map();
  for (const [key, indicator] of indicators) {
    const item = add(contents, "section", "", "evidence-item");
    links.set(key, item);
    add(item, "h4", labels[key] ?? key);
    scopeLine(item, indicator.filtres, labels);
    safeTechnical(add(item, "p"), indicator.formule);
    const sources = add(item, "ul");
    for (const source of indicator.sources) {
      const filename = source.fichier.split("/").at(-1);
      safeTechnical(add(sources, "li"), `${filename} · ${source.champs.join(", ")}`);
    }
    const comparison = data.comparaison;
    if (comparison) {
      scopeLine(item, comparison.reference.indicateurs[key].filtres, labels);
      safeTechnical(add(item, "p"), comparison.formule_absolue);
      safeTechnical(add(item, "p"), comparison.formule_pourcentage);
    }
  }
  return { details, links };
}

function displayNumbers(parent, data, labels, lang) {
  const comparison = data.comparaison;
  const filters = Object.values(data.donnees.indicateurs)[0]?.filtres;
  if (!filters) return;
  scopeLine(parent, comparison ? { ...filters, reference: comparison.periode } : filters, labels);
  const container = add(parent, "div", "", "table-scroll");
  const table = add(container, "table", "", "kpi-table");
  const head = add(add(table, "thead"), "tr");
  const columns = ["kpi", "value", "unit", ...(comparison ? ["reference", "delta"] : [])];
  for (const key of columns) add(head, "th", labels[key]).scope = "col";
  const tbody = add(table, "tbody");
  for (const [key, indicator] of Object.entries(data.donnees.indicateurs)) {
    const row = add(tbody, "tr");
    add(row, "th", labels[key] ?? key).scope = "row";
    add(row, "td", indicator.valeur === null ? labels.unavailable : num(indicator.valeur, lang), "metric-value");
    add(row, "td", labels[`unit_${key}`] ?? indicator.unite);
    if (comparison) {
      add(row, "td", num(comparison.reference.indicateurs[key].valeur, lang));
      const delta = comparison.ecarts[key];
      add(row, "td", `${num(delta.absolu, lang)}${delta.pourcentage === null ? "" : ` (${num(delta.pourcentage, lang)} %)`}`);
    }
  }
  if (comparison && Object.values(comparison.ecarts).some(delta => delta.absolu === null)) {
    add(parent, "p", labels.reference_missing, "note");
  }
  return evidence(parent, data, labels);
}

function displaySummary(parent, note, proof, labels) {
  const panel = add(parent, "div", "", "report-body");
  function finding(target, item) {
    add(target, "p", item.texte);
    const links = add(target, "div", "", "proof-links");
    for (const key of item.preuves) {
      const link = add(links, "button", labels[key] ?? key, "proof-link");
      link.type = "button";
      link.addEventListener("click", () => {
        proof.details.open = true;
        const destination = proof.links.get(key);
        destination.tabIndex = -1;
        destination.focus({ preventScroll: true });
        destination.scrollIntoView({ block: "center" });
      });
    }
  }

  add(panel, "h4", labels.executive);
  finding(panel, note.resume);
  for (const [title, items] of [["highlights", note.faits_saillants], ["reading", note.lecture]]) {
    add(panel, "h4", labels[title]);
    const list = add(panel, "ul");
    for (const item of items) finding(add(list, "li"), item);
  }
  add(panel, "h4", labels.checks);
  const checks = add(panel, "ul");
  for (const item of note.points_a_verifier) add(checks, "li", item);
  parent.prepend(panel);
}

function addDownload(parent, payload, labels) {
  const button = add(parent, "button", labels.pdf, "download");
  button.type = "button";
  const message = add(parent, "p", "", "note");
  message.setAttribute("role", "status");
  button.addEventListener("click", async () => {
    button.disabled = true;
    message.textContent = labels.waiting;
    try {
      const response = await fetch("/rapport.pdf", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      if (!response.ok || !response.headers.get("content-type")?.includes("application/pdf")) throw new Error();
      const url = URL.createObjectURL(await response.blob());
      const anchor = add(parent, "a");
      anchor.href = url;
      anchor.download = `rapport-onmt-${payload.langue}.pdf`;
      anchor.click();
      anchor.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      message.textContent = "";
    } catch {
      message.textContent = labels.error;
    } finally {
      button.disabled = false;
    }
  });
}

function displayResult(parent, data, payload, labels) {
  if (data.statut !== "ok") {
    const error = ["delai_fournisseur", "fournisseur_indisponible", "sources_indisponibles"].includes(data.statut);
    add(parent, "p", labels[data.statut] ?? data.statut, error ? "state state-error" : "state");
  }
  if (data.donnees && ["ok", "partiel"].includes(data.statut)) {
    const content = add(parent, "div", "", "analysis-body");
    const proof = displayNumbers(content, data, labels, payload.langue);
    if (data.note && proof) {
      displaySummary(content, data.note, proof, labels);
      addDownload(content, payload, labels);
    }
    if (data.statut_redaction !== "ok") {
      add(content, "p", labels[data.statut_redaction] ?? labels.repli, "note");
    }
  } else {
    if (data.traduction) {
      add(parent, "p", labels[data.traduction === "traduite" ? "translation" : "translation_unavailable"], "note");
    }
    const reply = add(parent, "p", data.reponse, "reply");
    if (data.traduction === "indisponible") {
      reply.lang = "fr";
      reply.dir = "ltr";
    }
  }

  for (const citation of data.citations ?? []) {
    const detail = add(parent, "details", "", "citation");
    const summary = add(detail, "summary", citation.section);
    add(summary, "bdi", citation.fragment, "citation-id");
    add(detail, "p", labels.original, "note");
    const excerpt = data.extraits?.find(item => item.fragment === citation.fragment);
    if (excerpt) {
      const original = add(detail, "p", excerpt.texte, "reply original");
      original.lang = "fr";
      original.dir = "ltr";
    }
  }
}

function updatePath() {
  const isDocumentary = path === "documentaire";
  const query = isDocumentary || $("#free-query").checked;
  const labels = localized(language.value);
  $("#path-title").textContent = labels[pathLabels[path]];
  $("#tool-choice").hidden = isDocumentary;
  $("#query-fields").hidden = !query;
  input.disabled = !query;
  input.placeholder = isDocumentary ? labels.doc_query : labels.numeric_query;
  $("#example").textContent = isDocumentary ? labels.dms_example : labels.ati;
  $("#analysis-fields").hidden = query;
  $("#analysis-fields").disabled = query;
  $("#reference-fields").hidden = !$("#compare").checked;
  $("#reference-fields").disabled = !$("#compare").checked;
  paths.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.path === path)));
  document.querySelectorAll("[data-stream]").forEach(stream => { stream.hidden = stream.dataset.stream !== path; });
}

function localize() {
  const lang = language.value;
  const labels = localized(lang);
  document.documentElement.lang = htmlLanguage(lang);
  document.documentElement.dir = rtl.includes(lang) ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = labels[el.dataset.i18n]; });
  document.querySelectorAll("#destination option[value], #market option[value]").forEach(option => {
    if (option.value) option.textContent = labels.dimensions?.[option.value] ?? option.value;
  });
  updatePath();
}

function requestPayload() {
  const lang = language.value;
  const labels = localized(lang);
  const free = !input.disabled;
  const payload = {
    question: free ? input.value.trim() : labels[pathLabels[path]],
    langue: lang, parcours: path, format: path === "rapport" ? "note" : "reponse",
  };
  if (!free) {
    payload.filtres = {
      indicateur: "croise", periode: { debut: $("#start").value, fin: $("#end").value },
      destination: $("#destination").value || null, marche: $("#market").value || null,
    };
    if ($("#compare").checked) payload.periode_reference = { debut: $("#ref-start").value, fin: $("#ref-end").value };
  }
  return payload;
}

function waiting(active) {
  status.hidden = !active;
  submit.disabled = active;
  language.disabled = active;
  paths.forEach(button => { button.disabled = active; });
}

async function start() {
  catalog = await fetch("/static/i18n.json").then(response => response.json());
  localize();
  language.addEventListener("change", localize);
  paths.forEach(button => button.addEventListener("click", () => {
    path = button.dataset.path;
    input.value = "";
    updatePath();
  }));
  $("#free-query").addEventListener("change", updatePath);
  $("#compare").addEventListener("change", updatePath);
  $("#example").addEventListener("click", () => {
    input.value = localized(language.value)[path === "documentaire" ? "doc_query" : "numeric_query"];
    input.focus();
  });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const payload = requestPayload();
    if (!payload.question || submit.disabled) return;
    const labels = localized(payload.langue);
    const stream = $(`[data-stream="${path}"]`);
    const exchange = add(stream, "article", "", "exchange");
    exchange.dataset.request = payload.filtres ? "form" : "text";
    exchange.lang = htmlLanguage(payload.langue);
    exchange.dir = rtl.includes(payload.langue) ? "rtl" : "ltr";
    const user = add(exchange, "section", "", "message user-message");
    add(user, "h3", labels.user);
    add(user, "p", payload.question, "question-text");
    waiting(true);
    let assistant;
    try {
      const response = await fetch("/chat", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (typeof data.reponse !== "string") throw new Error();
      const answerLanguage = Object.hasOwn(catalog, data.langue) ? data.langue : payload.langue;
      const answerLabels = localized(answerLanguage);
      assistant = add(exchange, "section", "", "message assistant-message");
      assistant.lang = htmlLanguage(answerLanguage);
      assistant.dir = rtl.includes(answerLanguage) ? "rtl" : "ltr";
      add(assistant, "h3", answerLabels.assistant);
      displayResult(assistant, data, { ...payload, langue: answerLanguage }, answerLabels);
    } catch {
      assistant ??= add(exchange, "section", labels.assistant, "message assistant-message");
      add(assistant, "p", labels.error, "state state-error");
    } finally {
      waiting(false);
      assistant?.scrollIntoView({ block: "start" });
    }
  });
}

start().catch(() => {
  status.hidden = false;
  status.textContent = "Les libellés de l’interface sont indisponibles.";
  submit.disabled = true;
});
