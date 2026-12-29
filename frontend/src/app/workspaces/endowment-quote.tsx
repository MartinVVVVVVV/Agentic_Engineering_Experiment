"use client";

import { useId } from "react";
import type { EndowmentOutcome } from "./endowment-types";
import { ProductQuoteHistory } from "./product-quote-history";
import { endowmentMessage, useEndowmentQuote } from "./use-endowment-quote";

export function EndowmentQuoteOutcome({
  outcome,
}: {
  outcome: EndowmentOutcome;
}) {
  if (outcome.status !== "QUOTED") return <p>{endowmentMessage(outcome)}</p>;
  const { quote } = outcome;
  return (
    <>
      <h4>Indicative Endowment quote</h4>
      <p>Synthetic and non-binding. The illustration is non-guaranteed.</p>
      <dl>
        <dt>Source quote</dt>
        <dd>{quote.source_quote_id}</dd>
        <dt>Monthly contribution</dt>
        <dd>
          {quote.currency} {quote.monthly_contribution}
        </dd>
        <dt>Term</dt>
        <dd>{quote.term_years} years</dd>
        <dt>Maturity illustration</dt>
        <dd>
          {quote.currency} {quote.illustration}
        </dd>
        <dt>Valid before (UTC)</dt>
        <dd>
          <time dateTime={quote.valid_until_exclusive}>
            {quote.valid_until_exclusive}
          </time>
        </dd>
      </dl>
      <ul aria-label="Source conditions">
        {quote.conditions.map((condition) => (
          <li key={condition}>{condition}</li>
        ))}
      </ul>
    </>
  );
}

export function EndowmentQuote({ workspace }: { workspace: string }) {
  const heading = useId();
  const {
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
    retry,
  } = useEndowmentQuote(workspace);

  return (
    <section aria-labelledby={heading}>
      <h3 id={heading}>Endowment quote</h3>
      <p ref={status} role="status" tabIndex={-1}>
        {message}
      </p>
      <form onSubmit={submit} key={formVersion}>
        <fieldset disabled={pending}>
          <legend>Endowment inputs</legend>
          <label htmlFor={`${heading}-contribution`}>
            Monthly contribution in ZAR
          </label>
          <input
            id={`${heading}-contribution`}
            name="monthly_contribution"
            inputMode="decimal"
            pattern="[0-9]+[.][0-9]{2}"
            required
            defaultValue={original?.monthly_contribution}
          />
          <label htmlFor={`${heading}-term`}>Term in years</label>
          <input
            id={`${heading}-term`}
            name="term_years"
            type="number"
            min={1}
            max={60}
            step={1}
            required
            defaultValue={original?.term_years}
          />
          <button type="submit">Evaluate Endowment quote</button>
        </fieldset>
      </form>
      {outcome?.status === "TECHNICAL_ERROR" && (
        <button type="button" disabled={pending} onClick={retry}>
          Retry Endowment evaluation
        </button>
      )}
      {outcome?.status === "QUOTED" && (
        <EndowmentQuoteOutcome outcome={outcome} />
      )}
      <ProductQuoteHistory<EndowmentOutcome>
        workspace={workspace}
        product="SYN_ENDOWMENT"
        activeSession={session?.session}
        evaluationVersion={evaluationVersion}
        quotePending={pending}
        onRevise={revise}
        renderOutcome={EndowmentQuoteOutcome}
      />
    </section>
  );
}
