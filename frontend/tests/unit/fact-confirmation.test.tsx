import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, expect, test, vi } from "vitest";
import { workspaceRequest } from "../../src/app/workspaces/api";
import {
  confirmWorkspaceFacts,
  lookUpCustomer,
} from "../../src/app/workspaces/fact-actions";
import { FactConfirmation } from "../../src/app/workspaces/fact-confirmation";
import { useFactConfirmation } from "../../src/app/workspaces/use-fact-confirmation";

vi.mock("../../src/app/workspaces/api", async (original) => ({
  ...(await original<typeof import("../../src/app/workspaces/api")>()),
  workspaceRequest: vi.fn(),
}));
vi.mock("../../src/app/workspaces/use-fact-confirmation");

const id = "1fc799ee-840f-4ffe-9e01-b4f0805b36f6";
const reference = "4a82b4d2-6d9c-45f0-9958-b89a42a82923";
const workspace = { id, version: 1, status: "draft", draft_age: null };
const mockedRequest = vi.mocked(workspaceRequest);
const observation = {
  source: "synthetic-source",
  source_version: "1",
  observed_at: "2026-12-01T00:00:00Z",
  age: 35,
  freshness: "STALE" as const,
};

beforeEach(() => mockedRequest.mockReset());

test.each(["STALE", "FRESH", "MISSING"] as const)(
  "shows the native confirmation controls and %s provenance",
  (freshness) => {
    vi.mocked(useFactConfirmation).mockReturnValue({
      mode: "customer",
      observation: { ...observation, freshness },
      pending: false,
      message: "Review the source facts",
      status: { current: null },
      chooseCustomer: vi.fn(),
      chooseProspect: vi.fn(),
      lookup: vi.fn(),
      confirm: vi.fn(),
      clearCustomer: vi.fn(),
    });
    const html = renderToStaticMarkup(
      <FactConfirmation workspace={workspace} />,
    );
    expect(html).toContain('for="customer-reference"');
    expect(html).toContain('for="confirmed-age"');
    expect(html).toContain('role="status"');
    expect(html).toContain("Review the source facts");
    expect(html).toContain(observation.source);
    expect(html).toContain(freshness.toLowerCase());
    expect(html).toContain(`value="${freshness === "FRESH" ? "35" : ""}"`);
  },
);

test("explicit prospects can save no age and send no Customer facts", async () => {
  mockedRequest.mockResolvedValueOnce(Response.json({ version: 2 }));
  expect(await confirmWorkspaceFacts(id, 1, "")).toEqual({ version: 2 });
  expect(mockedRequest).toHaveBeenCalledWith(`/${id}/fact-confirmations`, {
    method: "POST",
    body: JSON.stringify({ mode: "prospect", version: 1, age: null }),
  });
  expect(await confirmWorkspaceFacts(id, 1, "121")).toMatchObject({
    error: expect.stringContaining("0 to 120"),
  });
  expect(mockedRequest).toHaveBeenCalledTimes(1);
});

test("does not echo the reference in the safe lookup failure", async () => {
  mockedRequest.mockResolvedValueOnce(
    Response.json({ detail: reference }, { status: 404 }),
  );
  expect(await lookUpCustomer(id, reference)).toEqual({
    error: "Customer facts are unavailable for this reference.",
  });
});
