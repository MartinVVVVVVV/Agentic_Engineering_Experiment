"use server";

import { redirect } from "next/navigation";
import { isWorkspaceId, workspaceRequest, type Workspace } from "./api";

export async function startWorkspace(): Promise<never> {
  const result = await workspaceRequest("", { method: "POST" });
  if (!result.ok) redirect("/workspaces?notice=unavailable");
  const workspace: Workspace = await result.json();
  redirect(`/workspaces?${new URLSearchParams({ id: workspace.id })}`);
}

export async function saveWorkspace(form: FormData): Promise<never> {
  const id = form.get("id");
  if (typeof id !== "string" || !isWorkspaceId(id))
    redirect("/workspaces?notice=invalid");

  const version = form.get("version");
  const draftAge = form.get("draft_age");
  const query = new URLSearchParams({ id });
  if (
    typeof version !== "string" ||
    !/^\d+$/.test(version) ||
    !Number.isSafeInteger(Number(version)) ||
    typeof draftAge !== "string" ||
    (draftAge !== "" && !/^\d{1,3}$/.test(draftAge))
  ) {
    query.set("notice", "invalid");
    redirect(`/workspaces?${query}`);
  }
  const result = await workspaceRequest(`/${id}`, {
    method: "PUT",
    body: JSON.stringify({
      version: Number(version),
      draft_age: draftAge === "" ? null : Number(draftAge),
    }),
  });
  const notice = result.ok
    ? "saved"
    : result.status === 409
      ? "stale"
      : result.status === 422
        ? "invalid"
        : "unavailable";
  query.set("notice", notice);
  redirect(`/workspaces?${query}`);
}
