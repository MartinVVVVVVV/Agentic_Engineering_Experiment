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
  SESSION_UNAVAILABLE:
    "The Life quote session is unavailable. Reopen the workspace or sign in again.",
};

export function useLifeQuote(workspace: string) {
  const busy = useRef(false);
  const status = useRef<HTMLParagraphElement>(null);
  const [session, setSession] = useState<string>();
  const [facts, setFacts] = useState<LifeFacts>({});
  const [questions, setQuestions] = useState<LifeQuestion[]>([]);
  const [outcome, setOutcome] = useState<LifeOutcome>();
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [questionSet, setQuestionSet] = useState(0);

  function announce(value: string) {
    setMessage(value);
    status.current?.focus();
  }

  async function run(currentSession?: string, answers: LifeFacts = {}) {
    if (busy.current) return;
    busy.current = true;
    setPending(true);
    setMessage("Evaluating Life quote…");
    try {
      if (!currentSession) {
        const started = await startLifeQuote(workspace);
        if ("error" in started) {
          announce(started.error);
          return;
        }
        currentSession = started.session;
        setSession(currentSession);
      }
      const result = await evaluateLifeQuote(
        workspace,
        currentSession,
        answers,
      );
      setOutcome(result);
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
    );
    if ("error" in collected) announce(collected.error);
    else void run(session, collected.facts);
  }

  return {
    session,
    facts,
    questions,
    outcome,
    pending,
    message,
    questionSet,
    status,
    answer,
    start: () => void run(),
    retry: () => void run(session, facts),
  };
}
