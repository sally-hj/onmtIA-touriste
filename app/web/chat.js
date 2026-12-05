const form = document.querySelector("#chat");
const input = document.querySelector("#question");
const status = document.querySelector("#status");
const button = document.querySelector("#submit");
const answers = document.querySelector("#answers");
const formatter = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 4 });
const labels = {
  ati: "Arrivées internationales", nuitees: "Nuitées", dms: "Durée moyenne de séjour",
  croissance: "Croissance des arrivées", sieges: "Sièges aériens",
  budget_engage: "Budget engagé", budget_par_arrivee: "Budget par arrivée",
  arrivees_par_siege: "Arrivées par siège",
};
const statusLabels = {
  clarification: "Précision nécessaire", refus: "Extraits insuffisants",
  sans_donnees: "Aucune valeur disponible", partiel: "Résultats partiels",
  delai_fournisseur: "Délai du modèle dépassé", fournisseur_indisponible: "Modèle indisponible",
  sources_indisponibles: "Sources indisponibles", aucune_ligne: "Aucune ligne",
  aucune_ligne_reference: "Aucune ligne de référence", division_par_zero: "Dénominateur nul",
  repli: "Rendu de secours",
};

function add(parent, tag, text, className) {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  parent.append(element);
  return element;
}

function displayEvidence(parent, data) {
  for (const [key, indicator] of Object.entries(data.indicateurs)) {
    const evidence = add(parent, "details", "");
    const value = indicator.valeur === null
      ? statusLabels[indicator.statut]
      : `${formatter.format(indicator.valeur)} ${indicator.unite}`;
    add(evidence, "summary", `${labels[key]} — ${value}`);
    const { debut, fin, destination, marche, reference } = indicator.filtres;
    add(evidence, "p", `${debut} à ${fin} · ${destination ?? "Toutes destinations"} · ${marche ?? "Tous marchés"}`);
    if (reference) add(evidence, "p", `Référence du ${reference.debut} au ${reference.fin}`);
    add(evidence, "p", indicator.formule);
    const files = add(evidence, "ul", "");
    for (const source of indicator.sources) {
      const filename = source.fichier.split("/").at(-1);
      add(files, "li", `${filename} · ${source.champs.join(", ")}`);
    }
  }
}

function displayResult(parent, data) {
  if (data.statut !== "ok") add(parent, "p", statusLabels[data.statut] ?? data.statut);
  add(parent, "p", data.reponse, "reply");
  if (data.donnees) displayEvidence(parent, data.donnees);
  for (const citation of data.citations) {
    const details = add(parent, "details", "");
    add(details, "summary", `${citation.section} · ${citation.fragment}`);
    const excerpt = data.extraits.find(item => item.fragment === citation.fragment);
    if (excerpt) add(details, "p", excerpt.texte, "reply");
  }
  if (statusLabels[data.statut_redaction]) {
    const source = data.donnees ? "Les valeurs proviennent du calcul Python." : "Le texte vient des extraits cités.";
    add(parent, "p", `${statusLabels[data.statut_redaction]}. ${source}`);
  }
}

document.querySelectorAll("[data-question]").forEach(example => {
  example.addEventListener("click", () => {
    input.value = example.dataset.question;
    input.focus();
  });
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question || button.disabled) return;
  button.disabled = true;
  status.textContent = "Recherche en cours…";
  const exchange = add(answers, "article", "", "exchange");
  add(exchange, "h2", question);
  try {
    const response = await fetch("/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await response.json();
    if (typeof data.reponse !== "string") {
      add(exchange, "p", "La question ou les filtres sont invalides.");
    } else {
      displayResult(exchange, data);
    }
  } catch {
    add(exchange, "p", "Le serveur du chat est inaccessible. Réessayez.");
  } finally {
    button.disabled = false;
    status.textContent = "";
    input.focus();
  }
});
