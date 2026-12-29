import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, expect, test, vi } from "vitest";
import { workspaceRequest } from "../../src/app/workspaces/api";
import {
  evaluateEndowmentQuote,
  startEndowmentQuote,
} from "../../src/app/workspaces/endowment-actions";
import {
  EndowmentQuote,
  EndowmentQuoteOutcome,
} from "../../src/app/workspaces/endowment-quote";
import {
  listProductSessions,
  readProductHistory,
} from "../../src/app/workspaces/life-quote-actions";
import { useEndowmentQuote } from "../../src/app/workspaces/use-endowment-quote";

vi.mock("../../src/app/workspaces/api", async (original) => ({
  ...(await original<typeof import("../../src/app/workspaces/api")>()),
  workspaceRequest: vi.fn(),
}));
vi.mock(
  import("../../src/app/workspaces/use-endowment-quote"),
  async (original) => ({
    ...(await original()),
    useEndowmentQuote: vi.fn(),
  }),
);

const workspace = "1fc799ee-840f-4ffe-9e01-b4f0805b36f6";
const session = "4a82b4d2-6d9c-45f0-9958-b89a42a82923";
const facts = { monthly_contribution: "1000.00", term_years: 5 };
const request = vi.mocked(workspaceRequest);

beforeEach(() => request.mockReset());

test("shows the exact source illustration, terms and expiry and omits absent fees", () => {
  const html = renderToStaticMarkup(
    <EndowmentQuoteOutcome
      outcome={{
        status: "QUOTED",
        quote: {
          ...facts,
          source_quote_id: "SYN-ENDOWMENT-001",
          currency: "ZAR",
          illustration: "60000.00",
          valid_until_exclusive: "2028-01-01",
          conditions: ["ILLUSTRATION_NOT_GUARANTEED"],
        },
      }}
    />,
  );
  for (const value of [
    "SYN-ENDOWMENT-001",
    "ZAR 1000.00",
    "ZAR 60000.00",
    "5 years",
    "2028-01-01",
    "ILLUSTRATION_NOT_GUARANTEED",
    "non-guaranteed",
  ])
    expect(html).toContain(value);
  expect(html).not.toContain("Fee");
});

test("routes missing shared age to workspace confirmation", () => {
  const html = renderToStaticMarkup(
    <EndowmentQuoteOutcome
      outcome={{
        status: "INFORMATION_REQUIRED",
        questions: [
          { id: "confirmed_age", label: "Confirmed age", type: "integer" },
        ],
      }}
    />,
  );
  expect(html).toContain("Confirm the age in workspace facts");
  expect(html).not.toContain("illustration");
});

test("uses labelled product options and exposes an explicit fault retry", () => {
  vi.mocked(useEndowmentQuote).mockReturnValue({
    status: { current: null },
    session: { session, snapshot: workspace },
    original: facts,
    outcome: { status: "TECHNICAL_ERROR" },
    message: "Endowment quoting is temporarily unavailable.",
    pending: false,
    formVersion: 0,
    evaluationVersion: 1,
    submit: vi.fn(),
    revise: vi.fn(),
    retry: vi.fn(),
  });
  const html = renderToStaticMarkup(<EndowmentQuote workspace={workspace} />);
  expect(html).toContain("Monthly contribution in ZAR");
  expect(html).toContain("Term in years");
  expect(html).toContain("Retry Endowment evaluation");
  expect(html).toContain("Endowment quote history");
  expect(html).not.toContain("confirmed_age");
});

test("uses the scoped Endowment routes and surfaces only a safe fault reference", async () => {
  request.mockResolvedValueOnce(
    Response.json({ id: session, snapshot_id: workspace }),
  );
  expect(await startEndowmentQuote(workspace)).toEqual({
    session,
    snapshot: workspace,
  });
  expect(request).toHaveBeenLastCalledWith(`/${workspace}/product-sessions`, {
    method: "POST",
    body: JSON.stringify({ product_id: "SYN_ENDOWMENT" }),
  });
  const correlation = "a".repeat(32);
  request.mockResolvedValueOnce(
    new Response(null, {
      status: 503,
      headers: { "X-Correlation-ID": correlation },
    }),
  );
  expect(
    await evaluateEndowmentQuote(workspace, session, workspace, session, facts),
  ).toEqual({ status: "TECHNICAL_ERROR", correlation });
  expect(request).toHaveBeenLastCalledWith(
    `/${workspace}/product-sessions/${session}/evaluate`,
    {
      method: "POST",
      body: JSON.stringify({
        facts,
        snapshot_id: workspace,
        request_id: session,
      }),
    },
  );

  request.mockResolvedValueOnce(
    Response.json({ sessions: [], next_offset: null }),
  );
  await listProductSessions(workspace, 0, "SYN_ENDOWMENT");
  expect(request).toHaveBeenLastCalledWith(
    `/${workspace}/product-sessions?offset=0&product_id=SYN_ENDOWMENT`,
  );
  request.mockResolvedValueOnce(
    Response.json({ product_id: "SYN_TERM_LIFE", revisions: [] }),
  );
  expect(
    await readProductHistory(workspace, session, 0, "SYN_ENDOWMENT"),
  ).toBeNull();
});
