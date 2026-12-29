"use client";

import { useId } from "react";
import type { LifeFacts, LifeQuestion } from "./life-answers";
import type { LifeOutcome } from "./life-quote-actions";
import { ProductQuoteHistory } from "./product-quote-history";
import { lifeMessages, useLifeQuote } from "./use-life-quote";

export function LifeQuestionFields({
  questions,
  facts,
}: {
  questions: LifeQuestion[];
  facts: LifeFacts;
}) {
  return questions.map(({ id, label, required, validation }) => {
    const inputId = `life-${id}`;
    const value = Object.hasOwn(facts, id) ? facts[id] : "";
    const increment = validation.multipleOf;
    const numeric = validation.type === "integer";
    // HTML anchors its step to min, whereas the engine uses multiples of zero.
    const step = !numeric
      ? undefined
      : increment === undefined
        ? 1
        : (validation.minimum ?? 0) % increment === 0
          ? increment
          : 1;
    return (
      <div key={id}>
        <label htmlFor={inputId}>
          {label}
          {validation.currency && ` (${validation.currency})`}
        </label>
        {validation.enum ? (
          <select
            id={inputId}
            name={id}
            required={required}
            defaultValue={value}
          >
            <option value="">Choose an answer</option>
            {validation.enum.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        ) : (
          <input
            id={inputId}
            name={id}
            type={validation.type === "integer" ? "number" : "text"}
            min={validation.minimum}
            max={validation.maximum}
            step={step}
            aria-describedby={
              increment !== undefined ? `${inputId}-increment` : undefined
            }
            required={required}
            defaultValue={value}
          />
        )}
        {increment !== undefined && (
          <small id={`${inputId}-increment`}>
            Enter a multiple of {increment}.
          </small>
        )}
      </div>
    );
  });
}

export function LifeQuoteOutcome({ outcome }: { outcome: LifeOutcome }) {
  if (outcome.status !== "QUOTED") return <p>{lifeMessages[outcome.status]}</p>;
  const { quote } = outcome;
  return (
    <>
      <h3>Indicative Life quote</h3>
      <p>Synthetic and non-binding</p>
      <dl>
        <dt>Monthly premium</dt>
        <dd>
          {quote.currency} {quote.monthly_premium}
        </dd>
        <dt>Cover</dt>
        <dd>
          {quote.currency} {quote.cover_amount}
        </dd>
        <dt>Term</dt>
        <dd>{quote.term_years} years</dd>
        <dt>Valid before (UTC)</dt>
        <dd>
          <time dateTime={quote.valid_until_exclusive}>
            {quote.valid_until_exclusive}
          </time>
        </dd>
      </dl>
      {quote.conditions.length > 0 && (
        <>
          <h4>Conditions</h4>
          <ul>
            {quote.conditions.map((condition) => (
              <li key={condition}>{condition}</li>
            ))}
          </ul>
        </>
      )}
    </>
  );
}

export function LifeQuote({ workspace }: { workspace: string }) {
  const heading = useId();
  const {
    session,
    facts,
    questions,
    outcome,
    pending,
    message,
    questionSet,
    evaluationVersion,
    status,
    start,
    retry,
    answer,
    revise,
  } = useLifeQuote(workspace);

  return (
    <section aria-labelledby={heading}>
      <h3 id={heading}>Life quote</h3>
      <p ref={status} role="status" tabIndex={-1}>
        {message}
      </p>
      {!session && (
        <button type="button" disabled={pending} onClick={start}>
          Start Life quote
        </button>
      )}
      {(outcome?.status === "INFORMATION_REQUIRED" ||
        outcome?.status === "INVALID_REQUEST") &&
        questions.length > 0 && (
          <form key={questionSet} onSubmit={answer}>
            <fieldset disabled={pending}>
              <legend>Life quote questions</legend>
              <LifeQuestionFields questions={questions} facts={facts} />
              <button type="submit">Continue quote</button>
            </fieldset>
          </form>
        )}
      {outcome?.status === "TECHNICAL_ERROR" && session && (
        <button type="button" disabled={pending} onClick={retry}>
          Retry evaluation
        </button>
      )}
      {outcome?.status === "QUOTED" && <LifeQuoteOutcome outcome={outcome} />}
      <ProductQuoteHistory
        workspace={workspace}
        activeSession={session}
        evaluationVersion={evaluationVersion}
        quotePending={pending}
        onRevise={revise}
        renderOutcome={LifeQuoteOutcome}
      />
    </section>
  );
}
