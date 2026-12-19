const assert = require("node:assert/strict");
const fs = require("node:fs");
const { resolve } = require("node:path");
const { setImmediate } = require("node:timers/promises");
const { test } = require("node:test");
const vm = require("node:vm");
const { JSDOM } = require("jsdom");

const html = fs.readFileSync("app/web/index.html", "utf8");
const scriptPath = resolve("app/web/chat.js");
const script = new vm.Script(fs.readFileSync(scriptPath, "utf8"), { filename: scriptPath });
const catalog = JSON.parse(fs.readFileSync("app/web/i18n.json", "utf8"));
const pdf = new Blob(["%PDF-1.7"], { type: "application/pdf" });
const selection = {
  debut: "2025-07", fin: "2025-07", destination: "Agadir", marche: null, reference: null,
};
const result = {
  route: "chiffree", statut: "ok", langue: "en", reponse: "International arrivals",
  donnees: { indicateurs: { ati: {
    valeur: 7065, unite: "arrivées", statut: "ok", filtres: selection,
    formule: "somme(ati)", sources: [{ fichier: "/local/data/performance.qvd", champs: ["mois", "destination", "marche", "ati"] }],
  } } },
  citations: [], extraits: [], statut_redaction: "ok",
};
const json = body => ({ json: async () => body });

async function setup(t, chat, download) {
  const dom = new JSDOM(html, { runScripts: "outside-only", url: "http://localhost/" });
  const { window } = dom;
  const { document } = window;
  const calls = [];
  t.after(() => window.close());
  window.HTMLElement.prototype.scrollIntoView = () => {};
  window.fetch = async (url, options) => {
    if (url === "/static/i18n.json") return json(catalog);
    calls.push({ url, payload: JSON.parse(options.body) });
    if (url === "/chat") return json(await chat(calls.at(-1).payload));
    assert.equal(url, "/rapport.pdf");
    return download ? download() : {
      ok: true, headers: new Headers({ "content-type": "application/pdf" }), blob: async () => pdf,
    };
  };
  script.runInContext(dom.getInternalVMContext());
  await setImmediate();

  const $ = selector => document.querySelector(selector);
  const change = (selector, value) => {
    const field = $(selector);
    if (typeof value === "boolean") field.checked = value;
    else field.value = value;
    field.dispatchEvent(new window.Event("change", { bubbles: true }));
  };
  const submit = question => {
    if (question) $("#question").value = question;
    $("#chat").requestSubmit();
  };
  return { $, window, document, calls, change, submit };
}

test("sélectionne la darija avec ar-MA et envoie ary", async t => {
  const { $, document, change, submit, calls } = await setup(t, () => ({
    statut: "refus", langue: "ary", reponse: catalog.ary.refus,
  }));
  assert.equal($('option[value="ary"]').lang, "ar-MA");
  change("#language", "ary");
  assert.equal(document.documentElement.lang, "ar-MA");
  assert.equal(document.documentElement.dir, "rtl");
  assert.equal($('strong[data-i18n="analysis"]').textContent, catalog.ary.analysis);
  $("#example").click();
  submit();
  await setImmediate();
  assert.equal(calls[0].payload.langue, "ary");
  assert.equal($(".assistant-message").dir, "rtl");
  assert.equal($(".assistant-message").lang, "ar-MA");
  change("#language", "en");
  assert.equal(document.documentElement.lang, "en");
  assert.equal(document.documentElement.dir, "ltr");
});

test("affiche les KPI dans la langue effective et ouvre leurs preuves", async t => {
  const { $, submit, calls } = await setup(t, () => result);
  submit("How many international tourist arrivals were recorded in Agadir in July 2025?");
  assert.equal($("#status").hidden, false);
  assert.equal($("#submit").disabled, true);
  await setImmediate();
  assert.equal(calls[0].payload.langue, "fr");
  assert.equal($(".assistant-message").lang, "en");
  assert.match($(".kpi-table").textContent, /International arrivals.*7,065.*arrivals/);
  assert.match($(".scope-line").textContent, /2025-07.*Agadir.*All/);
  const details = $(".disclosure");
  assert.equal(details.open, false);
  details.querySelector("summary").click();
  assert.equal(details.open, true);
  assert.match(details.textContent, /somme\(ati\)/);
  assert.match(details.textContent, /performance\.qvd · mois, destination, marche, ati/);
  assert.equal($("#status").hidden, true);
});

test("demande la période une seule fois et laisse compléter la question", async t => {
  const period = "Quelle période souhaitez-vous ?";
  const question = "Combien de nuitées à Agadir ?";
  const { $, calls, submit } = await setup(t, () => ({
    statut: "clarification", route: "chiffree", langue: "fr", reponse: period,
  }));
  submit(question);
  await setImmediate();
  assert.equal(calls.length, 1);
  assert.equal($(".assistant-message .state").textContent, catalog.fr.clarification);
  assert.equal($(".assistant-message .reply").textContent, period);
  assert.equal($(".assistant-message").textContent.split(period).length, 2);
  assert.equal($("#question").value, question);
  assert.equal($("#submit").disabled, false);
});

test("affiche l’erreur réseau et permet de réessayer", async t => {
  let attempt = 0;
  const { $, calls, submit } = await setup(t, () => {
    if (++attempt === 1) throw new Error("réseau coupé");
    return result;
  });
  submit("Combien d’ATI ?");
  await setImmediate();
  assert.equal($(".state-error").textContent, catalog.fr.error);
  assert.equal($("#submit").disabled, false);
  submit();
  await setImmediate();
  assert.equal(calls.length, 2);
  assert.match($(".kpi-table").textContent, /7,065/);
});

test("la note ouvre ses preuves et télécharge un PDF avec les mêmes filtres", async t => {
  const finding = { texte: "7,065 arrivals", preuves: ["ati"] };
  const summary = { resume: finding, faits_saillants: [finding], lecture: [finding], points_a_verifier: ["Verify coverage"] };
  const comparison = {
    periode: { debut: "2024-08", fin: "2024-08" },
    reference: { indicateurs: { ati: { ...result.donnees.indicateurs.ati, valeur: 6900,
      filtres: { ...selection, debut: "2024-08", fin: "2024-08" } } } },
    ecarts: { ati: { absolu: 165, pourcentage: 2.39 } },
    formule_absolue: "courant − référence", formule_pourcentage: "100 × écart / référence",
  };
  const { $, window, calls, change, submit } = await setup(t, () => ({ ...result, note: summary, comparaison: comparison }));
  change("#language", "en");
  $('button[data-path="rapport"]').click();
  change("#compare", true);
  assert.equal($("#reference-fields").hidden, false);
  submit();
  await setImmediate();
  assert.equal(calls[0].payload.format, "note");
  assert.equal(calls[0].payload.filtres.indicateur, "croise");
  assert.deepEqual(calls[0].payload.periode_reference, { debut: "2024-08", fin: "2024-08" });
  assert.match($(".kpi-table").textContent, /6,900.*165 \(2.39 %\)/);
  assert.equal($(".kpi-table tbody td:nth-child(4)").dataset.label, catalog.en.reference);
  assert.equal($(".kpi-table tbody td:nth-child(5)").dataset.label, catalog.en.delta);
  $(".proof-link").click();
  assert.equal($(".disclosure").open, true);
  assert.match($(".disclosure").textContent, /100 × écart \/ référence/);
  let filename;
  window.URL.createObjectURL = blob => { assert.equal(blob, pdf); return "blob:rapport"; };
  window.HTMLAnchorElement.prototype.click = function () { filename = this.download; };
  window.URL.revokeObjectURL = () => {};
  change("#destination", "Casablanca");
  change("#compare", false);
  change("#language", "fr");
  assert.match($(".question-text").textContent, /Marrakech.*August 2025.*August 2024/);
  $(".download").click();
  await setImmediate();
  assert.equal(calls[1].url, "/rapport.pdf");
  assert.deepEqual(calls[1].payload, calls[0].payload);
  assert.equal(filename, "rapport-onmt-en.pdf");
  assert.equal($(".download").disabled, false);
});

test("indique un téléchargement refusé et réactive le bouton", async t => {
  const empty = { texte: "Résumé", preuves: ["ati"] };
  const note = { resume: empty, faits_saillants: [], lecture: [], points_a_verifier: [] };
  const { $, submit } = await setup(t, () => ({ ...result, note }), () => ({ ok: false }));
  $('button[data-path="rapport"]').click();
  submit();
  await setImmediate();
  $(".download").click();
  await setImmediate();
  assert.equal($(".download + [role=status]").textContent, catalog.en.error);
  assert.equal($(".download").disabled, false);
});

test("distingue la traduction documentaire de l’extrait français cité", async t => {
  const citation = { fichier: "formules.md", section: "Calcul de la DMS", fragment: "formules.md#dms" };
  const { $, change, submit } = await setup(t, () => ({
    statut: "ok", langue: "en", traduction: "traduite", reponse: "Divide nights by arrivals.",
    citations: [citation], extraits: [{ ...citation, texte: "Somme des nuitées divisée par la somme des arrivées." }],
  }));
  change("#language", "en");
  submit("How is average length of stay calculated?");
  await setImmediate();
  assert.equal($(".assistant-message .note").textContent, catalog.en.translation);
  assert.equal($(".citation-id").textContent, citation.fragment);
  $(".citation summary").click();
  assert.equal($(".citation").open, true);
  assert.equal($(".original").lang, "fr");
  assert.equal($(".original").dir, "ltr");
  assert.match($(".original").textContent, /Somme des nuitées/);
});

test("montre un résultat partiel et l’absence de référence", async t => {
  const previous = { ...result.donnees.indicateurs.ati, valeur: null };
  const { $, submit } = await setup(t, () => ({
    ...result,
    statut: "partiel",
    statut_redaction: "repli",
    comparaison: {
      periode: { debut: "2023-01", fin: "2023-01" },
      reference: { indicateurs: { ati: previous } },
      ecarts: { ati: { absolu: null, pourcentage: null } },
    },
  }));
  submit("Show arrivals");
  await setImmediate();
  assert.equal($(".assistant-message .state").textContent, catalog.en.partiel);
  assert.match($(".kpi-table").textContent, /7,065.*—.*—/);
  assert.match($(".analysis-body").textContent, new RegExp(catalog.en.reference_missing));
  assert.match($(".analysis-body").textContent, new RegExp(catalog.en.repli));
});

test("historique des sélections, des langues et des comparaisons par parcours", async t => {
  const { $, change, submit, document } = await setup(t, () => result);
  $('[data-path="analyse"]').click();
  change("#start", "2025-06");
  change("#destination", "Casablanca");
  submit();
  await setImmediate();
  const first = $(".question-text");
  const expected = "Analyse les performances touristiques de Casablanca de juin à août 2025 pour le marché France.";
  assert.equal(first.textContent, expected);
  change("#compare", true);
  change("#start", "2024-12");
  change("#destination", "Agadir");
  for (const lang of Object.keys(catalog)) {
    change("#language", lang);
    submit();
    await setImmediate();
    const last = document.querySelector('[data-stream="analyse"] .exchange:last-child');
    assert.equal(last.dir, ["ar", "ary"].includes(lang) ? "rtl" : "ltr");
    const question = last.querySelector(".question-text").textContent;
    assert.match(question, /2024.*2025.*2024/);
    assert.ok(question.includes(catalog[lang].dimensions.Agadir));
    assert.doesNotMatch(question, /[{}]|undefined/);
  }
  $('[data-path="rapport"]').click();
  change("#language", "fr");
  change("#market", "");
  change("#destination", "");
  submit();
  await setImmediate();
  assert.match($('[data-stream="rapport"] .question-text').textContent, /note de synthèse.*toutes les destinations.*tous marchés confondus/);
  $('[data-path="analyse"]').click();
  assert.equal(first.textContent, expected);
  assert.equal(document.querySelectorAll('[data-stream="analyse"] .exchange').length, 7);
});

test("les graphiques conservent les unités et les valeurs transmises, zéro compris", async t => {
  const { $, submit, document } = await setup(t, () => ({
    ...result, graphiques: [
      { indicateur: "ati", axe: "mois", points: [["2025-06", 0], ["2025-07", 7065]] },
      { indicateur: "ati", axe: "destination", points: [["Agadir", 7065], ["Fès", 0]] },
      { indicateur: "ati", axe: "marche", points: [["France", 7065]] },
    ],
  }));
  submit("Show arrivals");
  await setImmediate();
  assert.equal(document.querySelectorAll(".chart").length, 2);
  assert.match($(".chart figcaption").textContent, /International arrivals.*arrivals/);
  assert.equal(document.querySelectorAll(".trend circle").length, 2);
  assert.match($(".point-list").textContent, /2025-06 · 0.*2025-07 · 7,065/);
  assert.deepEqual([...document.querySelectorAll(".bar-track div")].map(el => el.style.width), ["100%", "0%"]);
  assert.match($(".bar-row").textContent, /Agadir.*7,065/);
});

test("une panne réseau respecte la langue de la saisie, une demande structurée celle du menu", async t => {
  const { $, change, submit, document } = await setup(t, () => { throw new Error("hors ligne"); });
  for (const lang of Object.keys(catalog)) {
    change("#language", lang === "fr" ? "en" : "fr");
    submit(catalog[lang].numeric_query);
    await setImmediate();
    const last = document.querySelector('[data-stream="documentaire"] .exchange:last-child');
    assert.equal(last.querySelector(".state-error").textContent, catalog[lang].error);
    assert.equal(last.dir, ["ar", "ary"].includes(lang) ? "rtl" : "ltr");
  }
  change("#language", "es");
  $('[data-path="rapport"]').click();
  submit();
  await setImmediate();
  assert.equal($('[data-stream="rapport"] .state-error').textContent, catalog.es.error);
});

test("la traduction indisponible laisse le français dans la citation seule", async t => {
  const citation = { fichier: "formules.md", section: "Calcul de la DMS", fragment: "formules.md#dms" };
  const { $, submit } = await setup(t, () => ({
    statut: "ok", langue: "es", traduction: "indisponible", reponse: "Texte français",
    citations: [citation], extraits: [{ ...citation, texte: "Texte français" }],
  }));
  submit("¿Cómo se calcula la estancia media?");
  await setImmediate();
  assert.equal($(".assistant-message").lang, "es");
  assert.equal($(".assistant-message .reply").textContent, catalog.es.translation_unavailable);
  assert.equal($(".original").lang, "fr");
  assert.equal($(".citation .note").textContent, catalog.es.original);
});
