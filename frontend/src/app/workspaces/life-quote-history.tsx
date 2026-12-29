"use client";

import { useId, type ComponentType } from "react";
import type {
  LifeHistoryPage,
  LifeRevision,
  LifeOutcome,
} from "./life-quote-actions";
import { useLifeHistory } from "./use-life-history";

export function LifeQuoteHistory({
  workspace,
  onRevise,
  renderOutcome: Outcome,
}: {
  workspace: string;
  renderOutcome: ComponentType<{ outcome: LifeOutcome }>;
  onRevise: (
    session: string,
    page: LifeHistoryPage,
    revision: LifeRevision,
  ) => void;
}) {
  const heading = useId();
  const {
    sessions,
    selected,
    page,
    pending,
    notice,
    refreshSessions,
    nextSessions,
    select,
    refreshHistory,
    nextHistory,
  } = useLifeHistory(workspace);

  return (
    <section aria-labelledby={heading}>
      <h4 id={heading}>Life quote history</h4>
      <button type="button" disabled={pending} onClick={refreshSessions}>
        {sessions ? "Refresh saved sessions" : "Find saved Life sessions"}
      </button>
      <p role="status">{notice}</p>
      {sessions && sessions.sessions.length > 0 && (
        <ul>
          {sessions.sessions.map(({ id }, index) => (
            <li key={id}>
              <button
                type="button"
                disabled={pending}
                aria-pressed={selected === id}
                onClick={() => select(id)}
              >
                Open Life session {index + 1}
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
      {selected && page && (
        <ol>
          {page.revisions.map((revision) => (
            <li key={revision.id}>
              <p>
                <time dateTime={revision.created_at}>
                  {revision.created_at}
                </time>
              </p>
              {revision.snapshot_id !== page.current_snapshot_id && (
                <p>Earlier confirmed facts</p>
              )}
              <Outcome outcome={revision.outcome} />
              {revision.outcome.status === "QUOTED" &&
                page.edit_questions.length > 0 && (
                  <button
                    type="button"
                    disabled={pending}
                    onClick={() => onRevise(selected, page, revision)}
                  >
                    Edit inputs for this quote
                  </button>
                )}
            </li>
          ))}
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
