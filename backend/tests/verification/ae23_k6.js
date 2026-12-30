import { Counter, Trend } from "k6/metrics";
import http from "k6/http";
import { randomBytes } from "k6/crypto";
import exec from "k6/execution";

const base = "https://127.0.0.1:18443";
const root = "/api/v1/workspaces";
const phase = __ENV.AE23_PHASE;
const runtime = __ENV.AE23_RUNTIME;
if (!["cold", "warmup", "measured"].includes(phase) || !runtime) {
  throw new Error("Set the AE-23 phase and disposable runtime directory");
}

const tokens = JSON.parse(open(`${runtime}/sessions.json`));
const fixture = JSON.parse(open("../fixtures/synthetic_life_pricing.json"));
if (tokens.length !== 20 || new Set(tokens).size !== 20) {
  throw new Error("Expected 20 authenticated synthetic sessions");
}
const lifeEvaluation = new Trend("life_evaluation_ms", true);
const lifeJourney = new Trend("life_journey_ms", true);
const endowmentJourney = new Trend("endowment_journey_ms", true);
const completed = new Counter("journeys_completed");
const unexpected = new Counter("journeys_unexpected");
const measured = phase === "measured";
const vuCount = measured ? 10 : 1;
const perVu = measured ? 3 : 1;
const scenario = (callback) => ({
  executor: "per-vu-iterations",
  vus: vuCount,
  iterations: perVu,
  maxDuration: "2m",
  gracefulStop: "0s",
  exec: callback,
});
export const options = {
  scenarios: { life: scenario("life"), endowment: scenario("endowment") },
  insecureSkipTLSVerify: true,
  maxRedirects: 0,
  summaryTrendStats: ["count", "avg", "min", "med", "p(95)", "max"],
  thresholds: {
    journeys_completed: [`count==${measured ? 60 : 2}`],
    journeys_unexpected: ["count==0"],
    ...(measured
      ? {
          life_evaluation_ms: ["p(95)<=500"],
          life_journey_ms: ["p(95)<=2000"],
          endowment_journey_ms: ["p(95)<=5000"],
        }
      : {}),
  },
};

function uuid() {
  const bytes = new Uint8Array(randomBytes(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = Array.from(bytes, (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
  return [
    hex.slice(0, 8),
    hex.slice(8, 12),
    hex.slice(12, 16),
    hex.slice(16, 20),
    hex.slice(20),
  ].join("-");
}

function post(path, payload, status, stage) {
  const token = tokens[exec.vu.idInTest - 1];
  if (!path.startsWith(root) || path.includes("://")) throw new Error(stage);
  const response = http.post(base + path, JSON.stringify(payload), {
    headers: {
      "Content-Type": "application/json",
      Origin: base,
      Cookie: `__Host-advisorone-session=${token}`,
    },
    tags: { name: stage },
    timeout: "6s",
  });
  if (response.status !== status)
    throw new Error(`${stage} HTTP ${response.status}`);
  return response;
}

function journey(isLife) {
  try {
    const start = Date.now();
    const workspace = post(root, {}, 201, "workspace_create").json();
    const path = `${root}/${workspace.id}`;
    const snapshot = post(
      path + "/fact-confirmations",
      {
        mode: "prospect",
        version: workspace.version,
        age: 35,
      },
      201,
      "confirm_prospect",
    ).json();
    const session = post(
      path + "/product-sessions",
      {
        product_id: isLife ? "SYN_TERM_LIFE" : "SYN_ENDOWMENT",
      },
      200,
      "open_product",
    ).json();
    const evaluate = `${path}/product-sessions/${session.id}/evaluate`;
    if (isLife) {
      const questions = post(
        evaluate,
        {
          facts: {},
          snapshot_id: snapshot.snapshot_id,
          request_id: uuid(),
        },
        200,
        "life_questions",
      );
      if (questions.json("status") !== "INFORMATION_REQUIRED")
        throw new Error("life questions");
      lifeEvaluation.add(questions.timings.duration);
    }
    const result = post(
      evaluate,
      {
        facts: isLife
          ? fixture.defaults
          : { monthly_contribution: "1000.00", term_years: 5 },
        snapshot_id: snapshot.snapshot_id,
        request_id: uuid(),
      },
      200,
      isLife ? "life_evaluate" : "endowment_evaluate",
    );
    const quote = result.json("quote");
    if (
      result.json("status") !== "QUOTED" ||
      (isLife
        ? quote.monthly_premium !== "390.29"
        : quote.illustration !== "60000.00")
    ) {
      throw new Error("unexpected quote outcome");
    }
    if (isLife) lifeEvaluation.add(result.timings.duration);
    (isLife ? lifeJourney : endowmentJourney).add(Date.now() - start);
    completed.add(1);
    unexpected.add(0);
  } catch (error) {
    unexpected.add(1);
    console.error(error.message);
  }
}
export function life() {
  journey(true);
}
export function endowment() {
  journey(false);
}

export function handleSummary(data) {
  const names = [
    "life_evaluation_ms",
    "life_journey_ms",
    "endowment_journey_ms",
    "journeys_completed",
    "journeys_unexpected",
  ];
  const safe = Object.fromEntries(
    names.map((name) => [name, data.metrics[name] || null]),
  );
  return {
    stdout: JSON.stringify(safe, null, 2) + "\n",
    [`${runtime}/${phase}.json`]: JSON.stringify(safe, null, 2) + "\n",
  };
}
