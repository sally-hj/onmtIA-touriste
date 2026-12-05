import { check, sleep } from "k6";
import exec from "k6/execution";
import http from "k6/http";
import { Rate } from "k6/metrics";

const mode = __ENV.MODE || "simule";
if (!["simule", "reel"].includes(mode)) throw new Error("MODE doit valoir simule ou reel.");

const simulated = mode === "simule";
const base = simulated ? "http://127.0.0.1:8015" : "http://127.0.0.1:8016";
const steps = { palier_1: 1, palier_3: 3, palier_6: 6 };
const iterationsPerVU = 10;
const realRequests = [
  { phase: "premier", type: "kpi" },
  { phase: "chaud", type: "kpi" },
  { phase: "chaud", type: "kpi" },
  { phase: "chaud", type: "kpi" },
  { phase: "premier", type: "rag" },
  { phase: "chaud", type: "rag" },
  { phase: "chaud", type: "rag" },
];
const iterations = simulated
  ? iterationsPerVU * Object.values(steps).reduce((total, vus) => total + vus, 0)
  : realRequests.length;
const requestBudget = 1 + 2 * iterations;
const businessErrors = new Rate("erreurs_contenu");

const scenarios = simulated
  ? Object.fromEntries(Object.entries(steps).map(([name, vus], index) => [name, {
      executor: "per-vu-iterations", vus, iterations: iterationsPerVU,
      startTime: `${index * 5}s`, maxDuration: "4s", gracefulStop: "0s",
    }]))
  : { bout_en_bout: {
      executor: "per-vu-iterations", vus: 1, iterations,
      maxDuration: "4m", gracefulStop: "0s",
    } };

const tagsToReport = simulated
  ? Object.keys(steps).flatMap(phase => ["health", "chat"].map(endpoint => ({ phase, endpoint })))
  : ["kpi", "rag"].flatMap(type => ["premier", "chaud"].map(phase => ({ phase, endpoint: "chat", type })));

const thresholds = {
  http_reqs: [`count>=${requestBudget}`, `count<=${requestBudget}`],
  http_req_failed: [simulated ? "rate<0.01" : "rate==0"],
  erreurs_contenu: ["rate==0"],
  "http_req_duration{endpoint:health}": ["p(95)<150"],
};
for (const tags of tagsToReport) {
  const filter = Object.entries(tags).map(pair => pair.join(":")).join(",");
  const expectedCount = simulated ? steps[tags.phase] * iterationsPerVU : (
    realRequests.filter(item => item.phase === tags.phase && item.type === tags.type).length
  );
  thresholds[`http_reqs{${filter}}`] = [`count==${expectedCount}`];
  thresholds[`http_req_failed{${filter}}`] = ["rate==0"];
  thresholds[`http_req_duration{${filter}}`] = [
    simulated ? (tags.endpoint === "health" ? "p(95)<150" : "p(95)<500") : (
      tags.phase === "chaud" ? "p(95)<10000" : "max<55000"
    ),
  ];
}

export const options = {
  scenarios,
  thresholds,
  maxRedirects: 0,
  summaryTrendStats: ["avg", "min", "med", "max", "p(95)"],
};

function json(response) {
  try { return response.json(); } catch (_) { return null; }
}

export function setup() {
  const probe = http.get(`${base}/openapi.json`, {
    timeout: "3s", tags: { endpoint: "identite" },
  });
  const schema = json(probe);
  const title = simulated ? "ONMT IA Touriste (simulation k6)" : "ONMT IA Touriste";
  if (probe.status !== 200 || schema?.info?.title !== title ||
      !schema?.paths?.["/health"]?.get || !schema?.paths?.["/chat"]?.post) {
    exec.test.abort("Instance ONMT attendue absente sur le port local du profil.");
  }
}

const kpi = { question: "Croise les ATI, les sièges et le budget engagé à Marrakech en août 2025 pour le marché France." };
const rag = { question: "Comment calcule-t-on la durée moyenne de séjour (DMS) ?" };

function validateKpi(body) {
  const indicators = body?.donnees?.indicateurs;
  const ati = indicators?.ati;
  return body?.route === "chiffree" && body.statut === "ok" &&
    ["ok", "repli"].includes(body.statut_redaction) &&
    ati?.valeur === 1261 && ati.unite === "arrivées" &&
    ati.filtres?.marche === "France" && ati.filtres?.debut === "2025-08" &&
    ati.sources?.some(source => source.fichier.endsWith("performance.qvd") && source.champs.includes("ati")) &&
    indicators?.sieges?.valeur === 3003 && indicators?.budget_engage?.valeur === 340416 &&
    (!simulated || body.redaction === "modele");
}

function validateRag(body) {
  const text = body?.reponse ?? "";
  const formula = (text.includes("somme(nuitees)") && text.includes("somme(ati)")) ||
    (text.includes("total des nuitées") && text.includes("total des arrivées"));
  return body?.route === "documentaire" && body.statut === "ok" &&
    body.citations?.some(citation => ["formules.md#dms", "glossaire.md#dms"].includes(citation.fragment)) &&
    formula;
}

export default function () {
  const plan = simulated ? { phase: exec.scenario.name, type: "kpi" } :
    realRequests[exec.scenario.iterationInTest];
  const healthTags = { endpoint: "health", phase: plan.phase };
  const health = http.get(`${base}/health`, { tags: healthTags, timeout: "3s" });
  businessErrors.add(!check(health, {
    "/health HTTP 200": response => response.status === 200,
    "/health status ok": response => json(response)?.status === "ok",
  }), healthTags);

  const chatTags = { endpoint: "chat", phase: plan.phase, type: plan.type };
  const response = http.post(`${base}/chat`, JSON.stringify(plan.type === "rag" ? rag : kpi), {
    headers: { "Content-Type": "application/json" },
    tags: chatTags,
    timeout: simulated ? "2s" : "55s",
  });
  const body = json(response);
  const passed = check(response, {
    "/chat HTTP 200": result => result.status === 200,
    [`/chat ${plan.type} preuves attendues`]: () => plan.type === "rag" ? validateRag(body) : validateKpi(body),
  });
  businessErrors.add(!passed, chatTags);
  if (!passed) console.warn(JSON.stringify({
    phase: plan.phase, type: plan.type, http: response.status, route: body?.route,
    statut: body?.statut, statut_redaction: body?.statut_redaction,
    citations: body?.citations?.map(citation => citation.fragment),
  }));

  if (simulated) sleep(0.15);
}

export function handleSummary(data) {
  const lines = [
    `Profil ${mode} | budget ${requestBudget} requêtes | ${data.metrics.http_reqs?.values.count ?? 0} observées`,
    `Erreurs HTTP ${data.metrics.http_req_failed?.values.rate ?? "n/d"} | erreurs de contenu ${data.metrics.erreurs_contenu?.values.rate ?? "n/d"}`,
  ];
  for (const tags of tagsToReport) {
    const filter = Object.entries(tags).map(pair => pair.join(":")).join(",");
    const duration = data.metrics[`http_req_duration{${filter}}`]?.values;
    const count = data.metrics[`http_reqs{${filter}}`]?.values.count ?? 0;
    if (duration) lines.push(`${filter} | n=${count} | p95=${duration["p(95)"].toFixed(2)} ms`);
  }
  return {
    stdout: `${lines.join("\n")}\n`,
    [`artifacts/phase5/k6-${mode}.json`]: JSON.stringify(data, null, 2),
  };
}
