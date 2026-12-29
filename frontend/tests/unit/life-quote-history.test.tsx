import { renderToStaticMarkup } from "react-dom/server";
import { expect, test, vi } from "vitest";
import { ProductQuoteHistory } from "../../src/app/workspaces/product-quote-history";
import { useProductHistory } from "../../src/app/workspaces/use-product-history";

vi.mock("../../src/app/workspaces/use-product-history");

const workspace = "1fc799ee-840f-4ffe-9e01-b4f0805b36f6";
const session = "4a82b4d2-6d9c-45f0-9958-b89a42a82923";
const today = "2026-12-29T16:10:00Z";
const controls = {
  preference: undefined,
  status: { current: null },
  selectPreferred: vi.fn(),
  refreshSessions: vi.fn(),
  nextSessions: vi.fn(),
  select: vi.fn(),
  refreshHistory: vi.fn(),
  nextHistory: vi.fn(),
};
const render = () =>
  renderToStaticMarkup(
    <ProductQuoteHistory
      workspace={workspace}
      onRevise={vi.fn()}
      renderOutcome={({ outcome }) => <p>{outcome.status}</p>}
    />,
  );

test("provides a native control to open authorised saved sessions", () => {
  vi.mocked(useProductHistory).mockReturnValue({
    ...controls,
    notice: "",
    pending: false,
    selected: undefined,
    page: undefined,
    sessions: undefined,
  });
  expect(render()).toContain(
    '<button type="button">Find saved Life sessions</button>',
  );
});

test("shows saved revisions and an editing action only for a priced outcome", () => {
  vi.mocked(useProductHistory).mockReturnValue({
    ...controls,
    notice: "Quote history loaded.",
    pending: false,
    selected: session,
    sessions: {
      sessions: [
        { id: session, snapshot_id: session, product_id: "SYN_TERM_LIFE" },
      ],
      next_offset: 20,
    },
    page: {
      current_snapshot_id: workspace,
      next_offset: 20,
      edit_questions: [
        {
          id: "age",
          label: "Age",
          required: true,
          validation: { type: "integer" },
        },
      ],
      revisions: [
        {
          id: session,
          snapshot_id: session,
          created_at: today,
          facts: { age: 35 },
          outcome: {
            status: "QUOTED",
            quote: {
              currency: "ZAR",
              cover_amount: "1000000.00",
              term_years: 20,
              monthly_premium: "390.29",
              valid_until_exclusive: "2027-01-23",
              conditions: [],
            },
          },
        },
        {
          id: workspace,
          snapshot_id: workspace,
          created_at: today,
          facts: {},
          outcome: { status: "INFORMATION_REQUIRED", questions: [] },
        },
      ],
    },
  });
  const html = render();
  expect(html).toContain('aria-pressed="true"');
  expect(html).toContain("Earlier confirmed facts");
  expect(html).toContain("More saved sessions");
  expect(html).toContain("Older evaluations");
  expect(html.match(/Edit inputs for this quote/g)).toHaveLength(1);
  expect(html).toContain("INFORMATION_REQUIRED");
});

test("shows the current handoff reference and labels an expired revision", () => {
  const quote = {
    currency: "ZAR",
    cover_amount: "1000000.00",
    term_years: 20,
    monthly_premium: "390.29",
    valid_until_exclusive: "2027-01-23",
    conditions: [],
  };
  const reference = "c87f9019-d45b-4713-b82a-fc335d46c04c";
  vi.mocked(useProductHistory).mockReturnValue({
    ...controls,
    notice: "",
    pending: false,
    selected: session,
    sessions: undefined,
    selectPreferred: vi.fn(),
    preference: {
      version: session,
      valuation_date: "2027-01-23",
      current: {
        reference,
        revision_id: session,
        actor_adviser_id: "owner",
        selected_at: today,
      },
    },
    page: {
      current_snapshot_id: workspace,
      next_offset: null,
      edit_questions: [],
      revisions: [
        {
          id: session,
          snapshot_id: workspace,
          created_at: today,
          facts: {},
          outcome: {
            status: "QUOTED",
            quote: { ...quote, valid_until_exclusive: "2027-02-02" },
          },
        },
        {
          id: workspace,
          snapshot_id: workspace,
          created_at: today,
          facts: {},
          outcome: { status: "QUOTED", quote },
        },
      ],
    },
  });
  const html = render();
  expect(html).toContain("Handoff reference");
  expect(html).toContain(reference);
  expect(html).toContain("Expired");
  expect(html).toContain("Preferred quote");
});
