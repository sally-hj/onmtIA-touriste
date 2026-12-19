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

// En cas de panne réseau, aucun code de langue ne revient de FastAPI.
// Réutiliser les mêmes indices que Python, sans modifier la sélection de l’interface.
function requestLanguage(payload) {
  if (payload.filtres) return payload.langue;
  const normalized = payload.question.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replaceAll("ı", "i");
  const words = new Set(normalized.match(/[\p{L}\p{N}_]+/gu));
  const scores = Object.entries(catalog).map(([lang, labels]) =>
    [lang, labels.language_hints.split(" ").filter(word => words.has(word)).length]);
  if (scores.some(([lang, score]) => lang === "ary" && score)) return "ary";
  if (normalized.includes("¿")) return "es";
  if (/[ء-ي]/u.test(normalized)) return "ar";
  scores.sort((a, b) => b[1] - a[1]);
  return scores[0][1] > scores[1][1] ? scores[0][0] : payload.langue;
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

function formRequest(payload, labels) {
  const { langue: lang, filtres, periode_reference: reference } = payload;
  if (!filtres) return payload.question;
  const months = new Intl.DateTimeFormat(htmlLanguage(lang), { month: "long", timeZone: "UTC" });
  const month = iso => months.format(new Date(iso + "-01T00:00:00Z"));
  function range({ debut, fin }) {
    const first = month(debut), last = month(fin);
    const year = iso => iso.slice(0, 4);
    const start = first + (year(debut) === year(fin) ? "" : " " + year(debut));
    const end = last + " " + year(fin);
    if (debut === fin) return end;
    if (lang === "fr") return start + " à " + end;
    if (lang === "es") return start + " a " + end;
    if (lang === "en") return start + " to " + end;
    return start + " – " + end;
  }
  const destination = labels.dimensions[filtres.destination] ?? labels.all_destinations;
  const market = labels.dimensions[filtres.marche] ?? labels.all_markets;
  const periodText = range(filtres.periode);
  const comparison = reference ? labels.compare_request.replace("{ref}", range(reference)) : "";
  const template = payload.parcours === "rapport" ? labels.report_request : labels.analysis_request;
  const period = lang === "fr" ? (filtres.periode.debut === filtres.periode.fin ? "en " : "de ") + periodText : periodText;
  const request = template.replace("{city}", destination).replace("{period}", period)
    .replace("{market}", market).replace("{comparison}", comparison);
  if (lang !== "fr") return request;
  return request.replace(/\bde ([aàâeéèêiîoôuû])/gi, "d’$1")
    .replace("à toutes les destinations", "pour toutes les destinations")
    .replace("pour le marché tous les marchés", "tous marchés confondus");
}

function drawTrend(parent, points, lang) {
  const maximum = Math.max(...points.map(([, value]) => value));
  const wrap = add(parent, "div", "", "trend");
  wrap.dir = "ltr";
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 520 135");
  svg.setAttribute("aria-hidden", "true");
  wrap.append(svg);
  function shape(tag, attrs) {
    const node = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    svg.append(node);
    return node;
  }
  const xy = points.map(([, value], i) => [5 + i * 510 / (points.length - 1), 128 - 120 * value / (maximum || 1)]);
  for (const y of [8, 68, 128]) shape("line", { x1: 5, x2: 515, y1: y, y2: y, stroke: "#d8e4de" });
  shape("polygon", { points: [[5,128], ...xy, [515,128]].join(" "), fill: "#dcece6", opacity: .65 });
  shape("polyline", { points: xy.join(" "), stroke: "#122e2d", "stroke-width": 2.6, fill: "none" });
  xy.forEach(([cx, cy], i) => {
    const dot = shape("circle", { cx, cy, r: 3.6, fill: "#264844" });
    const title = document.createElementNS(ns, "title");
    title.textContent = points[i][0] + " · " + num(points[i][1], lang);
    dot.append(title);
  });
  const scale = add(wrap, "div", "", "trend-scale");
  add(scale, "span", num(maximum, lang));
  add(scale, "span", "0");
  const dates = add(wrap, "div", "", "trend-dates");
  const stride = Math.ceil(points.length / 4);
  points.forEach(([month], i) => {
    if (!i || i === points.length - 1 || (i % stride === 0 && points.length - 1 - i >= stride)) {
      const label = add(dates, "span", month);
      label.style.left = (100 * i / (points.length - 1)) + "%";
    }
  });
}

function displayCharts(parent, data, labels, lang) {
  const charts = data.graphiques?.filter(chart => chart.points.length > 1);
  if (!charts?.length) return;
  const group = add(parent, "div", "", "charts");
  const titles = { mois: labels.trend, destination: labels.destination, marche: labels.market, periode: labels.period };
  for (const { indicateur: key, axe, points } of charts) {
    const figure = add(group, "figure", "", "chart");
    const unit = labels["unit_" + key] ?? data.donnees.indicateurs[key]?.unite;
    add(figure, "figcaption", labels[key] + " · " + unit);
    add(figure, "p", titles[axe], "chart-axis");
    if (axe === "mois") {
      drawTrend(figure, points, lang);
      const details = add(figure, "details");
      add(details, "summary", labels.results);
      const list = add(details, "div", "", "point-list");
      for (const [month, value] of points) add(list, "bdi", month + " · " + num(value, lang)).dir = "ltr";
    } else {
      const max = Math.max(...points.map(([, value]) => value));
      for (const [label, value] of points) {
        const entry = add(figure, "div", "", "bar-row");
        add(entry, "bdi", labels.dimensions[label] ?? label);
        add(entry, "bdi", num(value, lang)).dir = "ltr";
        const track = add(entry, "div", "", "bar-track");
        add(track, "div").style.width = (max ? 100 * value / max : 0) + "%";
      }
    }
  }
}

function displayNumbers(parent, data, labels, lang) {
  const comparison = data.comparaison;
  const filters = Object.values(data.donnees.indicateurs)[0]?.filtres;
  if (!filters) return;
  scopeLine(parent, comparison ? { ...filters, reference: comparison.periode } : filters, labels);
  displayCharts(parent, data, labels, lang);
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
      add(row, "td", num(comparison.reference.indicateurs[key].valeur, lang)).dataset.label = labels.reference;
      const delta = comparison.ecarts[key];
      add(row, "td", `${num(delta.absolu, lang)}${delta.pourcentage === null ? "" : ` (${num(delta.pourcentage, lang)} %)`}`).dataset.label = labels.delta;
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
    if (data.traduction === "traduite") add(parent, "p", labels.translation, "note");
    add(parent, "p", data.traduction === "indisponible" ? labels.translation_unavailable : data.reponse, "reply");
  }

  for (const citation of data.citations ?? []) {
    const detail = add(parent, "details", "", "citation");
    const summary = add(detail, "summary", "");
    const section = add(summary, "bdi", citation.section);
    section.lang = "fr";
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
    const requestLang = requestLanguage(payload);
    const labels = localized(requestLang);
    const stream = $(`[data-stream="${path}"]`);
    const exchange = add(stream, "article", "", "exchange");
    exchange.dataset.request = payload.filtres ? "form" : "text";
    exchange.lang = htmlLanguage(requestLang);
    exchange.dir = rtl.includes(requestLang) ? "rtl" : "ltr";
    const user = add(exchange, "section", "", "message user-message");
    add(user, "h3", labels.user);
    add(user, "p", formRequest(payload, labels), "question-text");
    waiting(true);
    let assistant;
    try {
      const response = await fetch("/chat", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (typeof data.reponse !== "string") throw new Error();
      const answerLanguage = Object.hasOwn(catalog, data.langue) ? data.langue : requestLang;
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
      exchange.scrollIntoView({ block: "start" });
    }
  });
}

start().catch(() => {
  status.hidden = false;
  status.textContent = "Les libellés de l’interface sont indisponibles.";
  submit.disabled = true;
});
