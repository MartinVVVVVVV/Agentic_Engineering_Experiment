"use server";

import { isWorkspaceId, workspaceRequest, type Workspace } from "./api";

export type Observation = {
  source: string;
  source_version: string;
  observed_at: string;
  age: number | null;
  freshness: "MISSING" | "FRESH" | "STALE";
};

export async function lookUpCustomer(
  id: string,
  reference: string,
): Promise<{ observation: Observation } | { error: string }> {
  if (!isWorkspaceId(id)) return { error: "This workspace is unavailable." };
  const result = await workspaceRequest(`/${id}/customer-lookup`, {
    method: "POST",
    body: JSON.stringify({ reference }),
  });
  if (result.ok) return { observation: await result.json() };
  if (result.status === 404)
    return { error: "Customer facts are unavailable for this reference." };
  if (result.status === 422)
    return { error: "Enter a valid synthetic customer reference." };
  return { error: "Customer lookup is unavailable. Try again." };
}

export async function confirmWorkspaceFacts(
  id: string,
  version: Workspace["version"],
  age: string,
  customer?: { reference: string; observation: Observation },
): Promise<{ version: number } | { error: string }> {
  if (!isWorkspaceId(id)) return { error: "This workspace is unavailable." };
  if (age !== "" && (!/^\d{1,3}$/.test(age) || Number(age) > 120)) {
    return { error: "Enter an age from 0 to 120 or leave it blank." };
  }
  const result = await workspaceRequest(`/${id}/fact-confirmations`, {
    method: "POST",
    body: JSON.stringify({
      mode: customer ? "customer" : "prospect",
      version,
      age: age === "" ? null : Number(age),
      ...customer,
    }),
  });
  if (result.ok) {
    const confirmed: { version: number } = await result.json();
    return { version: confirmed.version };
  }
  if (result.status === 409)
    return {
      error:
        "Facts or draft changed. Reopen the workspace and review the latest details.",
    };
  if (result.status === 404)
    return { error: "The workspace or Customer facts are unavailable." };
  return { error: "Facts could not be confirmed. Try again." };
}
