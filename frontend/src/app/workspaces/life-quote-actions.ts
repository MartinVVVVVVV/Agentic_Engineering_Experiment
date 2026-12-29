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
        | "SESSION_UNAVAILABLE";
    };

export async function startLifeQuote(
  workspace: string,
): Promise<{ session: string } | { error: string }> {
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
    const session = (await response.json())?.id;
    if (typeof session === "string" && isWorkspaceId(session))
      return { session };
  }
  return { error: "The Life quote session could not be opened. Try again." };
}

export async function evaluateLifeQuote(
  workspace: string,
  session: string,
  facts: LifeFacts,
): Promise<LifeOutcome> {
  if (
    typeof workspace !== "string" ||
    typeof session !== "string" ||
    !isWorkspaceId(workspace) ||
    !isWorkspaceId(session)
  )
    return { status: "SESSION_UNAVAILABLE" };
  const result = await workspaceRequest(
    `/${workspace}/product-sessions/${session}/evaluate`,
    {
      method: "POST",
      body: JSON.stringify({ facts }),
    },
  );
  if ([401, 403, 404].includes(result.status))
    return { status: "SESSION_UNAVAILABLE" };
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
