import { beforeEach, expect, test, vi } from "vitest";
import {
  saveWorkspace,
  startWorkspace,
} from "../../src/app/workspaces/actions";
import { workspaceRequest } from "../../src/app/workspaces/api";

vi.mock("next/navigation", () => ({
  redirect: (path: string) => {
    throw new Error(path);
  },
}));
vi.mock("../../src/app/workspaces/api", async (original) => ({
  ...(await original<typeof import("../../src/app/workspaces/api")>()),
  workspaceRequest: vi.fn(),
}));

const id = "1fc799ee-840f-4ffe-9e01-b4f0805b36f6";
const request = vi.mocked(workspaceRequest);

beforeEach(() => request.mockReset());

test("opens a newly created draft", async () => {
  request.mockResolvedValueOnce(Response.json({ id }, { status: 201 }));
  await expect(startWorkspace()).rejects.toThrow(`/workspaces?id=${id}`);
  expect(request).toHaveBeenCalledWith("", { method: "POST" });
});

test("saves the editable age and source version", async () => {
  const form = new FormData();
  form.set("id", id);
  form.set("version", "2");
  form.set("draft_age", "38");
  request.mockResolvedValueOnce(new Response(null, { status: 200 }));
  await expect(saveWorkspace(form)).rejects.toThrow("notice=saved");
  expect(request).toHaveBeenCalledWith(`/${id}`, {
    method: "PUT",
    body: JSON.stringify({ version: 2, draft_age: 38 }),
  });
  request.mockResolvedValueOnce(new Response(null, { status: 409 }));
  await expect(saveWorkspace(form)).rejects.toThrow("notice=stale");
});

test("rejects malformed draft actions without contacting the backend", async () => {
  const form = new FormData();
  form.set("id", "unrecognised");
  await expect(saveWorkspace(form)).rejects.toThrow("notice=invalid");
  form.set("id", id);
  form.set("version", "1");
  form.set("draft_age", "invalid");
  await expect(saveWorkspace(form)).rejects.toThrow("notice=invalid");
  expect(request).not.toHaveBeenCalled();
});
