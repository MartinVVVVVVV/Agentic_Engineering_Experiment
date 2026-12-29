import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, expect, test, vi } from "vitest";
import Workspaces from "../../src/app/workspaces/page";
import { workspaceRequest } from "../../src/app/workspaces/api";

vi.mock("../../src/app/workspaces/api", async (original) => ({
  ...(await original<typeof import("../../src/app/workspaces/api")>()),
  workspaceRequest: vi.fn(),
}));
vi.mock("../../src/app/workspaces/actions", () => ({
  startWorkspace: vi.fn(),
  saveWorkspace: vi.fn(),
}));

vi.mock("next/navigation", () => ({ useRouter: () => ({ refresh: vi.fn() }) }));

const request = vi.mocked(workspaceRequest);
const workspace = {
  id: "1fc799ee-840f-4ffe-9e01-b4f0805b36f6",
  status: "draft",
  version: 2,
  draft_age: 39,
};

beforeEach(() => request.mockReset());

async function render(query: Record<string, string> = {}) {
  return renderToStaticMarkup(
    await Workspaces({ searchParams: Promise.resolve(query) }),
  );
}

test("shows sign-in and availability clearly", async () => {
  request.mockResolvedValueOnce(new Response(null, { status: 401 }));
  expect(await render()).toContain('href="/api/v1/auth/login"');
  request.mockResolvedValueOnce(new Response(null, { status: 503 }));
  expect(await render()).toContain("Workspaces are temporarily unavailable");
});

test("provides native reopen and save controls with an announced draft status", async () => {
  request.mockResolvedValueOnce(
    Response.json({ workspaces: [workspace], next_offset: 20 }),
  );
  request.mockResolvedValueOnce(Response.json(workspace));
  const html = await render({ id: workspace.id, notice: "saved" });
  expect(html).toContain(`href="/workspaces?id=${workspace.id}"`);
  expect(html).toContain('for="draft-age"');
  expect(html).toContain('name="version" value="2"');
  expect(html).toContain('role="status"');
  expect(html).toContain("Draft saved");
  expect(html).toContain("Save draft");
  expect(html).toContain("Existing customer");
  expect(html).toContain("Prospect");
  expect(html).toContain("Endowment quote");
  expect(html).toContain('type="radio"');
  expect(html).toContain('href="/workspaces?offset=20"');
});

test("shows a recoverable message when the requested workspace is no longer available", async () => {
  request.mockResolvedValueOnce(
    Response.json({ workspaces: [], next_offset: null }),
  );
  request.mockResolvedValueOnce(new Response(null, { status: 404 }));
  const html = await render({
    id: workspace.id,
    notice: "stale",
    offset: "20",
  });
  expect(html).toContain("No saved workspaces on this page");
  expect(html).toContain("This workspace is unavailable");
  expect(html).toContain("The draft changed");
  expect(html).toContain("Previous workspaces");
});
