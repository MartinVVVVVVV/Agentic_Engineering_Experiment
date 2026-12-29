"use server";

import { isWorkspaceId, workspaceRequest } from "./api";
import type { LifeFacts, LifeQuestion } from "./life-answers";

export type LifeOutcome =
  | { status: "INFORMATION_REQUIRED"; questions: LifeQuestion[] }
  | {
      status: "QUOTED";
      quote: {
        currency: string;
        cover_amount: string;
        term_years: number;
        monthly_premium: string;
        valid_until_exclusive: string;
        conditions: string[];
      };
    }
  | {
      status:
        | "REFERRAL_REQUIRED"
        | "UNAVAILABLE"
        | "INVALID_REQUEST"
        | "TECHNICAL_ERROR"
        | "SESSION_UNAVAILABLE"
        | "CONTEXT_CHANGED";
    };

export async function startLifeQuote(
  workspace: string,
): Promise<{ session: string; snapshot: string } | { error: string }> {
  if (typeof workspace !== "string" || !isWorkspaceId(workspace))
    return { error: "This workspace is unavailable." };
  const response = await workspaceRequest(`/${workspace}/product-sessions`, {
    method: "POST",
    body: JSON.stringify({ product_id: "SYN_TERM_LIFE" }),
  });
  if (response.status === 409)
    return {
      error: "Confirm the workspace facts before starting a Life quote.",
    };
  if (response.ok) {
    const product = await response.json();
    if (
      typeof product?.id === "string" &&
      isWorkspaceId(product.id) &&
      typeof product.snapshot_id === "string" &&
      isWorkspaceId(product.snapshot_id)
    ) {
      return { session: product.id, snapshot: product.snapshot_id };
    }
  }
  return { error: "The Life quote session could not be opened. Try again." };
}

export async function evaluateLifeQuote(
  workspace: string,
  session: string,
  facts: LifeFacts,
  attempt: { snapshot: string; requestId: string },
): Promise<LifeOutcome> {
  if (
    typeof workspace !== "string" ||
    typeof session !== "string" ||
    !isWorkspaceId(workspace) ||
    !isWorkspaceId(session)
  )
    return { status: "SESSION_UNAVAILABLE" };
  if (
    typeof attempt?.snapshot !== "string" ||
    !isWorkspaceId(attempt.snapshot) ||
    typeof attempt?.requestId !== "string" ||
    !isWorkspaceId(attempt.requestId)
  )
    return { status: "INVALID_REQUEST" };
  const result = await workspaceRequest(
    `/${workspace}/product-sessions/${session}/evaluate`,
    {
      method: "POST",
      body: JSON.stringify({
        facts,
        snapshot_id: attempt.snapshot,
        request_id: attempt.requestId,
      }),
    },
  );
  if ([401, 403, 404].includes(result.status))
    return { status: "SESSION_UNAVAILABLE" };
  if (result.status === 409) return { status: "CONTEXT_CHANGED" };
  if (result.status >= 500) return { status: "TECHNICAL_ERROR" };
  if (!result.ok) return { status: "INVALID_REQUEST" };
  const outcome: LifeOutcome = await result.json();
  if (outcome.status === "INFORMATION_REQUIRED" && outcome.questions?.length)
    return outcome;
  if (outcome.status === "QUOTED" && outcome.quote) return outcome;
  if (
    outcome.status === "REFERRAL_REQUIRED" ||
    outcome.status === "UNAVAILABLE"
  )
    return { status: outcome.status };
  return { status: "TECHNICAL_ERROR" };
}

export type LifeRevision = {
  id: string;
  snapshot_id: string;
  created_at: string;
  facts: LifeFacts;
  outcome: LifeOutcome;
};

export type LifeHistoryPage = {
  current_snapshot_id: string;
  revisions: LifeRevision[];
  edit_questions: LifeQuestion[];
  next_offset: number | null;
};

export type LifeSessionPage = {
  sessions: { id: string; snapshot_id: string; product_id: string }[];
  next_offset: number | null;
};

export async function listLifeSessions(
  workspace: string,
  offset: number,
): Promise<LifeSessionPage | null> {
  if (
    typeof workspace !== "string" ||
    !isWorkspaceId(workspace) ||
    !Number.isSafeInteger(offset) ||
    offset < 0
  )
    return null;
  const result = await workspaceRequest(
    `/${workspace}/product-sessions?offset=${offset}`,
  );
  return result.ok ? result.json() : null;
}

export async function readLifeHistory(
  workspace: string,
  session: string,
  offset: number,
): Promise<LifeHistoryPage | null> {
  if (
    typeof workspace !== "string" ||
    !isWorkspaceId(workspace) ||
    typeof session !== "string" ||
    !isWorkspaceId(session) ||
    !Number.isSafeInteger(offset) ||
    offset < 0
  )
    return null;
  const result = await workspaceRequest(
    `/${workspace}/product-sessions/${session}/revisions?offset=${offset}`,
  );
  return result.ok ? result.json() : null;
}

export type LifePreference = {
  version: string | null;
  valuation_date: string;
  current: {
    reference: string;
    revision_id: string;
    actor_adviser_id: string;
    selected_at: string;
  } | null;
};

export async function readLifePreference(
  workspace: string,
  session: string,
): Promise<LifePreference | null> {
  if (
    typeof workspace !== "string" ||
    !isWorkspaceId(workspace) ||
    typeof session !== "string" ||
    !isWorkspaceId(session)
  )
    return null;
  const result = await workspaceRequest(
    `/${workspace}/product-sessions/${session}/preference`,
  );
  return result.ok ? result.json() : null;
}

export async function chooseLifePreference(
  workspace: string,
  session: string,
  revision: string,
  expected: string | null,
  requestId: string,
): Promise<LifePreference | { error: "changed" | "unavailable" }> {
  if (
    [workspace, session, revision, requestId].some(
      (value) => typeof value !== "string" || !isWorkspaceId(value),
    ) ||
    (expected !== null &&
      (typeof expected !== "string" || !isWorkspaceId(expected)))
  )
    return { error: "unavailable" };
  const result = await workspaceRequest(
    `/${workspace}/product-sessions/${session}/preference`,
    {
      method: "POST",
      body: JSON.stringify({
        revision_id: revision,
        expected_preference: expected,
        request_id: requestId,
      }),
    },
  );
  if (!result.ok)
    return { error: result.status === 409 ? "changed" : "unavailable" };
  return result.json();
}
