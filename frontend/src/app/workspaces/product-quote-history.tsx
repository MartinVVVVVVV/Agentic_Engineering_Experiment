"use client";

import { useId, type ComponentType } from "react";
import type {
  QuoteHistoryPage,
  QuoteRevision,
  ProductOutcome,
  LifeOutcome,
  ProductId,
} from "./life-quote-actions";
import { useProductHistory } from "./use-product-history";

export function ProductQuoteHistory<T extends ProductOutcome = LifeOutcome>({
  workspace,
  product = "SYN_TERM_LIFE",
  activeSession,
  evaluationVersion = 0,
  quotePending = false,
  onRevise,
  renderOutcome: Outcome,
}: {
  workspace: string;
  product?: ProductId;
  activeSession?: string;
  evaluationVersion?: number;
  quotePending?: boolean;
  renderOutcome: ComponentType<{ outcome: T }>;
  onRevise: (
    session: string,
    page: QuoteHistoryPage<T>,
    revision: QuoteRevision<T>,
  ) => void;
}) {
  const heading = useId();
  const name = product === "SYN_TERM_LIFE" ? "Life" : "Endowment";
  const {
    sessions,
    selected,
    page,
    pending,
    notice,
    status,
    preference,
    selectPreferred,
    refreshSessions,
    nextSessions,
    select,
    refreshHistory,
    nextHistory,
  } = useProductHistory<T>(workspace, evaluationVersion, product, name);
  const current = !quotePending && preference?.current;

  return (
    <section aria-labelledby={heading}>
      <h4 id={heading}>{name} quote history</h4>
      <button type="button" disabled={pending} onClick={refreshSessions}>
        {sessions ? "Refresh saved sessions" : `Find saved ${name} sessions`}
      </button>
      <p ref={status} role="status" tabIndex={-1}>
        {notice}
      </p>
      {activeSession && activeSession !== selected && (
        <button
          type="button"
          disabled={pending || quotePending}
          value={activeSession}
          onClick={select}
        >
          Open current {name} session
        </button>
      )}
      {sessions && sessions.sessions.length > 0 && (
        <ul>
          {sessions.sessions.map(({ id }, index) => (
            <li key={id}>
              <button
                type="button"
                disabled={pending}
                aria-pressed={selected === id}
                value={id}
                onClick={select}
              >
                Open {name} session {index + 1}
              </button>
            </li>
          ))}
        </ul>
      )}
      {sessions?.next_offset != null && (
        <button type="button" disabled={pending} onClick={nextSessions}>
          More saved sessions
        </button>
      )}
      {selected && (
        <button type="button" disabled={pending} onClick={refreshHistory}>
          Refresh quote history
        </button>
      )}
      {current ? (
        <p>
          Handoff reference <code>{current.reference}</code>
        </p>
      ) : !quotePending && preference?.version ? (
        <p>
          Choose a valid re-evaluated quote to make a handoff reference
          available.
        </p>
      ) : null}
      {selected && page && (
        <ol>
          {page.revisions.map((revision) => {
            const quote =
              revision.outcome.status === "QUOTED"
                ? revision.outcome.quote
                : undefined;
            const expired =
              !!quote &&
              !!preference &&
              quote.valid_until_exclusive <= preference.valuation_date;
            const currentFacts =
              revision.snapshot_id === page.current_snapshot_id;
            const preferred = current && current.revision_id === revision.id;
            return (
              <li key={revision.id}>
                <p>
                  <time dateTime={revision.created_at}>
                    {revision.created_at}
                  </time>
                </p>
                {!currentFacts && <p>Earlier confirmed facts</p>}
                {expired && <p>Expired</p>}
                {preferred && <p>Preferred quote</p>}
                <Outcome outcome={revision.outcome} />
                {preference &&
                  quote &&
                  !expired &&
                  currentFacts &&
                  !preferred && (
                    <button
                      type="button"
                      disabled={pending || quotePending}
                      value={revision.id}
                      onClick={selectPreferred}
                    >
                      Select as preferred quote
                    </button>
                  )}
                {revision.outcome.status === "QUOTED" &&
                  (product === "SYN_ENDOWMENT" ||
                    page.edit_questions.length > 0) && (
                    <button
                      type="button"
                      disabled={pending}
                      onClick={() => onRevise(selected, page, revision)}
                    >
                      Edit inputs for this quote
                    </button>
                  )}
              </li>
            );
          })}
        </ol>
      )}
      {selected && page?.next_offset != null && (
        <button type="button" disabled={pending} onClick={nextHistory}>
          Older evaluations
        </button>
      )}
    </section>
  );
}
