"use client";

import { useRef, useState, type FormEvent } from "react";
import {
  collectLifeAnswers,
  type LifeFacts,
  type LifeQuestion,
} from "./life-answers";
import {
  evaluateLifeQuote,
  startLifeQuote,
  type LifeOutcome,
  type QuoteHistoryPage,
  type QuoteRevision,
} from "./life-quote-actions";

export const lifeMessages: Record<LifeOutcome["status"], string> = {
  INFORMATION_REQUIRED: "Answer the questions below to continue.",
  QUOTED: "Indicative Life quote available.",
  REFERRAL_REQUIRED: "Refer this case for review. No Life quote is available.",
  UNAVAILABLE: "Life quoting is unavailable for this request.",
  INVALID_REQUEST:
    "The quote answers could not be accepted. Review the requested answers and try again.",
  TECHNICAL_ERROR:
    "Life quoting is temporarily unavailable. You can retry these answers.",
  CONTEXT_CHANGED:
    "The quote context changed. Refresh quote history and review the inputs before evaluating again.",
  SESSION_UNAVAILABLE:
    "The Life quote session is unavailable. Reopen the workspace or sign in again.",
};

export function useLifeQuote(workspace: string) {
  const busy = useRef(false);
  const status = useRef<HTMLParagraphElement>(null);
  const [session, setSession] = useState<string>();
  const [snapshot, setSnapshot] = useState<string>();
  const [revalidate, setRevalidate] = useState(false);
  const lastRequest = useRef<string>(undefined);

  const [facts, setFacts] = useState<LifeFacts>({});
  const [questions, setQuestions] = useState<LifeQuestion[]>([]);
  const [outcome, setOutcome] = useState<LifeOutcome>();
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [questionSet, setQuestionSet] = useState(0);
  const [evaluationVersion, setEvaluationVersion] = useState(0);

  function announce(value: string) {
    setMessage(value);
    status.current?.focus();
  }

  async function run(
    currentSession?: string,
    answers: LifeFacts = {},
    currentSnapshot?: string,
    retryId?: string,
  ) {
    if (busy.current) return;
    busy.current = true;
    setPending(true);
    setMessage("Evaluating Life quote…");
    try {
      if (!currentSession || !currentSnapshot) {
        const started = await startLifeQuote(workspace);
        if ("error" in started) {
          announce(started.error);
          return;
        }
        currentSession = started.session;
        setSession(currentSession);
        currentSnapshot = started.snapshot;
        setSnapshot(currentSnapshot);
      }
      const requestId = retryId ?? crypto.randomUUID();
      lastRequest.current = requestId;
      setEvaluationVersion((version) => version + 1);
      const result = await evaluateLifeQuote(
        workspace,
        currentSession,
        answers,
        { snapshot: currentSnapshot, requestId },
      );
      setOutcome(result);
      setRevalidate(false);
      if (result.status !== "INVALID_REQUEST") setFacts(answers);
      if (result.status === "INFORMATION_REQUIRED") {
        setQuestions(result.questions);
        setQuestionSet((previous) => previous + 1);
      }
      announce(lifeMessages[result.status]);
    } catch {
      if (currentSession) {
        setFacts(answers);
        setOutcome({ status: "TECHNICAL_ERROR" });
        announce(lifeMessages.TECHNICAL_ERROR);
      } else {
        announce("The Life quote session could not be opened. Try again.");
      }
    } finally {
      setPending(false);
      busy.current = false;
    }
  }

  function answer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session || busy.current) return;
    const collected = collectLifeAnswers(
      questions,
      new FormData(event.currentTarget),
      facts,
      revalidate,
    );
    if ("error" in collected) announce(collected.error);
    else void run(session, collected.facts, snapshot);
  }

  function revise(
    currentSession: string,
    page: QuoteHistoryPage,
    revision: QuoteRevision,
  ) {
    if (busy.current) return;
    setSession(currentSession);
    setSnapshot(page.current_snapshot_id);
    setRevalidate(revision.snapshot_id !== page.current_snapshot_id);
    setFacts(revision.facts);
    setQuestions(page.edit_questions);
    setOutcome({
      status: "INFORMATION_REQUIRED",
      questions: page.edit_questions,
    });
    setQuestionSet((previous) => previous + 1);
    announce("Review the saved answers, then submit the revised Life quote.");
  }

  return {
    session,
    facts,
    questions,
    outcome,
    pending,
    message,
    questionSet,
    evaluationVersion,
    status,
    answer,
    start: () => void run(),
    retry: () => {
      if (lastRequest.current)
        void run(session, facts, snapshot, lastRequest.current);
    },
    revise,
  };
}
