"use client";

import { useRef, useState, type FormEvent } from "react";
import {
  evaluateEndowmentQuote,
  startEndowmentQuote,
} from "./endowment-actions";
import type { EndowmentInputs, EndowmentOutcome } from "./endowment-types";
import type { QuoteHistoryPage, QuoteRevision } from "./life-quote-actions";

type Session = { session: string; snapshot: string };
type Attempt = { id: string; session: Session; facts: EndowmentInputs };

export const endowmentMessages: Record<EndowmentOutcome["status"], string> = {
  QUOTED: "Indicative Endowment quote available.",
  INFORMATION_REQUIRED:
    "Complete the requested Endowment information to continue.",
  UNAVAILABLE: "The synthetic Endowment mock has no quote for these inputs.",
  INVALID_REQUEST: "Check the monthly contribution and term and try again.",
  TECHNICAL_ERROR:
    "Endowment quoting is temporarily unavailable. You can retry these inputs.",
  CONTEXT_CHANGED:
    "The quote context changed. Reopen the workspace or refresh quote history before trying again.",
  SESSION_UNAVAILABLE:
    "The Endowment session is unavailable. Reopen the workspace or sign in again.",
};

export function endowmentMessage(outcome: EndowmentOutcome): string {
  if (
    outcome.status === "INFORMATION_REQUIRED" &&
    outcome.questions.some((question) => question.id === "confirmed_age")
  )
    return "Confirm the age in workspace facts, then reopen the Endowment quote.";
  if (outcome.status === "TECHNICAL_ERROR" && outcome.correlation)
    return `${endowmentMessages.TECHNICAL_ERROR} Support reference ${outcome.correlation}.`;
  return endowmentMessages[outcome.status];
}

export function useEndowmentQuote(workspace: string) {
  const status = useRef<HTMLParagraphElement>(null);
  const busy = useRef(false);
  const lastAttempt = useRef<Attempt>(undefined);
  const [session, setSession] = useState<Session>();
  const [original, setOriginal] = useState<EndowmentInputs>();
  const [outcome, setOutcome] = useState<EndowmentOutcome>();
  const [message, setMessage] = useState("");
  const [pending, setPending] = useState(false);
  const [formVersion, setFormVersion] = useState(0);
  const [evaluationVersion, setEvaluationVersion] = useState(0);

  function announce(value: string) {
    setMessage(value);
    status.current?.focus();
  }

  async function run(facts: EndowmentInputs, retry?: Attempt) {
    if (busy.current) return;
    busy.current = true;
    setPending(true);
    setMessage("Evaluating Endowment quote…");
    lastAttempt.current = retry;
    try {
      let owned = session;
      if (!owned) {
        const started = await startEndowmentQuote(workspace);
        if ("error" in started) {
          announce(started.error);
          return;
        }
        owned = started;
        setSession(owned);
      }
      const attempt = retry ?? {
        id: crypto.randomUUID(),
        session: owned,
        facts,
      };
      lastAttempt.current = attempt;
      setEvaluationVersion((value) => value + 1);
      const result = await evaluateEndowmentQuote(
        workspace,
        attempt.session.session,
        attempt.session.snapshot,
        attempt.id,
        attempt.facts,
      );
      setOutcome(result);
      announce(endowmentMessage(result));
    } catch {
      if (lastAttempt.current) setOutcome({ status: "TECHNICAL_ERROR" });
      announce("Endowment quoting is temporarily unavailable. Try again.");
    } finally {
      setPending(false);
      busy.current = false;
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const contribution = form.get("monthly_contribution");
    const term = Number(form.get("term_years"));
    if (
      typeof contribution !== "string" ||
      !/^(0|[1-9][0-9]{0,8})\.[0-9]{2}$/.test(contribution) ||
      !Number.isInteger(term) ||
      term < 1 ||
      term > 60
    ) {
      announce(
        "Enter monthly contribution in ZAR with two decimal places and a term from 1 to 60 years.",
      );
      return;
    }
    void run({ monthly_contribution: contribution, term_years: term });
  }

  function revise(
    id: string,
    page: QuoteHistoryPage<EndowmentOutcome>,
    revision: QuoteRevision<EndowmentOutcome>,
  ) {
    if (busy.current || revision.outcome.status !== "QUOTED") return;
    const { monthly_contribution, term_years } = revision.facts;
    if (
      typeof monthly_contribution !== "string" ||
      typeof term_years !== "number"
    )
      return;
    setSession({ session: id, snapshot: page.current_snapshot_id });
    setOriginal({ monthly_contribution, term_years });
    setOutcome(undefined);
    setFormVersion((version) => version + 1);
    lastAttempt.current = undefined;
    announce(
      "Review the saved contribution and term, then submit the revised Endowment quote.",
    );
  }

  return {
    status,
    session,
    original,
    outcome,
    message,
    pending,
    formVersion,
    evaluationVersion,
    submit,
    revise,
    retry: () => {
      if (lastAttempt.current)
        void run(lastAttempt.current.facts, lastAttempt.current);
    },
  };
}
