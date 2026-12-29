import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, expect, test, vi } from "vitest";
import { workspaceRequest } from "../../src/app/workspaces/api";
import {
  chooseLifePreference,
  evaluateLifeQuote,
  readLifePreference,
  startLifeQuote,
} from "../../src/app/workspaces/life-quote-actions";
import {
  LifeQuote,
  LifeQuoteOutcome,
  LifeQuestionFields,
} from "../../src/app/workspaces/life-quote";
import { collectLifeAnswers } from "../../src/app/workspaces/life-answers";
import { useLifeQuote } from "../../src/app/workspaces/use-life-quote";

vi.mock(
  import("../../src/app/workspaces/use-life-quote"),
  async (original) => ({
    ...(await original()),
    useLifeQuote: vi.fn(),
  }),
);

vi.mock("../../src/app/workspaces/api", async (original) => ({
  ...(await original<typeof import("../../src/app/workspaces/api")>()),
  workspaceRequest: vi.fn(),
}));

const id = "1fc799ee-840f-4ffe-9e01-b4f0805b36f6";
const session = "4a82b4d2-6d9c-45f0-9958-b89a42a82923";
const request = vi.mocked(workspaceRequest);

const questions = [
  {
    id: "amount",
    label: "Requested cover",
    required: true,
    validation: {
      type: "integer" as const,
      minimum: 100,
      maximum: 300,
      multipleOf: 50,
      currency: "ZAR",
    },
  },
  {
    id: "term",
    label: "Term in years",
    required: true,
    validation: { type: "integer" as const, enum: [10, 20] },
  },
  {
    id: "answer",
    label: "Synthetic answer",
    required: true,
    validation: { type: "string" as const, enum: ["YES", "NO"] },
  },
];

beforeEach(() => request.mockReset());

test("starts or resumes Life in the selected workspace", async () => {
  request.mockResolvedValueOnce(
    Response.json({ id: session, snapshot_id: id }),
  );
  expect(await startLifeQuote(id)).toEqual({ session, snapshot: id });
  expect(request).toHaveBeenCalledWith(`/${id}/product-sessions`, {
    method: "POST",
    body: JSON.stringify({ product_id: "SYN_TERM_LIFE" }),
  });
});

test("renders the engine's labels, numeric constraints and options", () => {
  const html = renderToStaticMarkup(
    <LifeQuestionFields questions={questions} facts={{}} />,
  );
  expect(html).toContain('for="life-amount"');
  expect(html).toContain("Requested cover");
  expect(html).toContain('min="100" max="300" step="50"');
  expect(html).toContain('<option value="20">20</option>');
  expect(html).toContain('<option value="YES">YES</option>');
});

test("accumulates typed answers and blocks invalid or unchanged input", () => {
  const form = new FormData();
  form.set("amount", "150");
  form.set("term", "10");
  form.set("answer", "YES");
  const facts = { age: 35, amount: 150, term: 10, answer: "YES" };
  expect(collectLifeAnswers(questions, form, { age: 35 })).toEqual({ facts });
  expect(collectLifeAnswers(questions, form, facts)).toMatchObject({
    error: expect.stringContaining("Change"),
  });
  form.set("amount", "151");
  expect(collectLifeAnswers(questions, form, facts)).toMatchObject({
    error: expect.stringContaining("Requested cover"),
  });
});

test("shows exact source terms and omits absent fees", () => {
  const html = renderToStaticMarkup(
    <LifeQuoteOutcome
      outcome={{
        status: "QUOTED",
        quote: {
          currency: "ZAR",
          cover_amount: "1000000.00",
          term_years: 20,
          monthly_premium: "390.29",
          valid_until_exclusive: "2026-12-31",
          conditions: ["Synthetic terms"],
        },
      }}
    />,
  );
  for (const value of [
    "ZAR 390.29",
    "ZAR 1000000.00",
    "20 years",
    "2026-12-31",
    "Synthetic terms",
    "non-binding",
  ])
    expect(html).toContain(value);
  expect(html).not.toContain("Fee");
});

test.each([
  ["REFERRAL_REQUIRED", "Refer"],
  ["TECHNICAL_ERROR", "temporarily"],
] as const)(
  "displays a distinct action for %s and no price",
  (status, message) => {
    expect(
      renderToStaticMarkup(<LifeQuoteOutcome outcome={{ status }} />),
    ).toContain(message);
  },
);

test("preserves technical and business statuses over the scoped route", async () => {
  request.mockResolvedValueOnce(
    Response.json({ status: "TECHNICAL_ERROR" }, { status: 503 }),
  );
  expect(
    await evaluateLifeQuote(
      id,
      session,
      { age: 35 },
      { snapshot: id, requestId: id },
    ),
  ).toEqual({
    status: "TECHNICAL_ERROR",
  });
  expect(request).toHaveBeenCalledWith(
    `/${id}/product-sessions/${session}/evaluate`,
    {
      method: "POST",
      body: JSON.stringify({
        facts: { age: 35 },
        snapshot_id: id,
        request_id: id,
      }),
    },
  );
  request.mockResolvedValueOnce(Response.json({ status: "REFERRAL_REQUIRED" }));
  expect(
    await evaluateLifeQuote(id, session, {}, { snapshot: id, requestId: id }),
  ).toEqual({
    status: "REFERRAL_REQUIRED",
  });
});

test("renders a focusable status and native submission controls for pending questions", () => {
  vi.mocked(useLifeQuote).mockReturnValue({
    session,
    facts: { amount: 150 },
    questions,
    outcome: { status: "INFORMATION_REQUIRED", questions },
    pending: true,
    message: "Evaluating Life quote…",
    questionSet: 1,
    evaluationVersion: 0,
    status: { current: null },
    answer: vi.fn(),
    start: vi.fn(),
    retry: vi.fn(),
    revise: vi.fn(),
  });
  const html = renderToStaticMarkup(<LifeQuote workspace={id} />);
  expect(html).toContain('role="status" tabindex="-1"');
  expect(html).toContain("Evaluating Life quote…");
  expect(html).toContain("<fieldset disabled");
  expect(html).toContain('aria-describedby="life-amount-increment"');
  expect(html).toContain('value="150"');
});

test("renders an explicit retry button for a transient fault", () => {
  vi.mocked(useLifeQuote).mockReturnValue({
    session,
    facts: {},
    questions: [],
    outcome: { status: "TECHNICAL_ERROR" },
    pending: false,
    message: "Life quoting is temporarily unavailable.",
    questionSet: 0,
    evaluationVersion: 0,
    status: { current: null },
    answer: vi.fn(),
    start: vi.fn(),
    retry: vi.fn(),
    revise: vi.fn(),
  });
  expect(renderToStaticMarkup(<LifeQuote workspace={id} />)).toContain(
    '<button type="button">Retry evaluation</button>',
  );
});

test("keeps revised evaluation context explicit and reports a stale snapshot", async () => {
  request.mockResolvedValueOnce(new Response(null, { status: 409 }));
  expect(
    await evaluateLifeQuote(
      id,
      session,
      { age: 35 },
      { snapshot: id, requestId: session },
    ),
  ).toEqual({ status: "CONTEXT_CHANGED" });
  expect(request).toHaveBeenCalledWith(
    `/${id}/product-sessions/${session}/evaluate`,
    {
      method: "POST",
      body: JSON.stringify({
        facts: { age: 35 },
        snapshot_id: id,
        request_id: session,
      }),
    },
  );
});

test("can explicitly re-evaluate the same product answers against changed confirmed facts", () => {
  const form = new FormData();
  form.set("amount", "150");
  const facts = { amount: 150 };
  expect(collectLifeAnswers(questions.slice(0, 1), form, facts, true)).toEqual({
    facts,
  });
});

test("reads and writes a preference only through the owned session contract", async () => {
  const preference = {
    version: null,
    current: null,
    valuation_date: "2026-12-29",
  };
  request.mockResolvedValueOnce(Response.json(preference));
  expect(await readLifePreference(id, session)).toEqual(preference);
  expect(request).toHaveBeenCalledWith(
    `/${id}/product-sessions/${session}/preference`,
  );
  request.mockResolvedValueOnce(new Response(null, { status: 409 }));
  expect(await chooseLifePreference(id, session, session, null, id)).toEqual({
    error: "changed",
  });
  expect(request).toHaveBeenLastCalledWith(
    `/${id}/product-sessions/${session}/preference`,
    {
      method: "POST",
      body: JSON.stringify({
        revision_id: session,
        expected_preference: null,
        request_id: id,
      }),
    },
  );
  expect(
    await chooseLifePreference(id, "foreign/path", session, null, id),
  ).toEqual({ error: "unavailable" });
  expect(request).toHaveBeenCalledTimes(2);
});
