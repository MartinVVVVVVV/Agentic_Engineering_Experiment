"use server";

import { isWorkspaceId, workspaceRequest } from "./api";
import { startQuoteSession } from "./life-quote-actions";
import type { EndowmentInputs, EndowmentOutcome } from "./endowment-types";

export async function startEndowmentQuote(workspace: string) {
  return startQuoteSession(workspace, "SYN_ENDOWMENT");
}

export async function evaluateEndowmentQuote(
  workspace: string,
  session: string,
  snapshot: string,
  requestId: string,
  facts: EndowmentInputs,
): Promise<EndowmentOutcome> {
  if (
    [workspace, session, snapshot, requestId].some(
      (value) => typeof value !== "string" || !isWorkspaceId(value),
    )
  )
    return { status: "SESSION_UNAVAILABLE" };

  const response = await workspaceRequest(
    `/${workspace}/product-sessions/${session}/evaluate`,
    {
      method: "POST",
      body: JSON.stringify({
        facts,
        snapshot_id: snapshot,
        request_id: requestId,
      }),
    },
  );
  if ([401, 403, 404].includes(response.status))
    return { status: "SESSION_UNAVAILABLE" };
  if (response.status === 409) return { status: "CONTEXT_CHANGED" };
  if (response.status >= 500) {
    const correlation = response.headers.get("x-correlation-id");
    return correlation && /^[0-9a-f]{32}$/.test(correlation)
      ? { status: "TECHNICAL_ERROR", correlation }
      : { status: "TECHNICAL_ERROR" };
  }
  if (!response.ok) return { status: "INVALID_REQUEST" };
  const outcome: EndowmentOutcome = await response.json();
  if (
    outcome.status === "QUOTED" ||
    outcome.status === "UNAVAILABLE" ||
    outcome.status === "INFORMATION_REQUIRED"
  )
    return outcome;
  return { status: "TECHNICAL_ERROR" };
}
