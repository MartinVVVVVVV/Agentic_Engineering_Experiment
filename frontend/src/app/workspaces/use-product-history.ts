"use client";

import { useRef, useState, type MouseEvent } from "react";
import {
  chooseLifePreference,
  listProductSessions,
  readLifePreference,
  type LifePreference,
  readProductHistory,
  type ProductSessionPage,
  type QuoteHistoryPage,
  type ProductOutcome,
  type ProductId,
} from "./life-quote-actions";

export function useProductHistory<T extends ProductOutcome>(
  workspace: string,
  evaluationVersion: number,
  product: ProductId,
  name: string,
) {
  const status = useRef<HTMLParagraphElement>(null);
  const selecting = useRef(false);
  const attempt = useRef<{
    session: string;
    revision: string;
    version: string | null;
    id: string;
  }>(undefined);
  const [loaded, setLoaded] = useState<{
    evaluationVersion: number;
    preference: LifePreference;
  }>();
  const preference =
    loaded?.evaluationVersion === evaluationVersion
      ? loaded?.preference
      : undefined;

  const [sessions, setSessions] = useState<ProductSessionPage>();
  const [selected, setSelected] = useState<string>();
  const [page, setPage] = useState<QuoteHistoryPage<T>>();
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");

  async function loadSessions(offset = 0) {
    setPending(true);
    try {
      const result = await listProductSessions(workspace, offset, product);
      if (!result) throw new Error();
      setSessions((current) =>
        offset && current
          ? { ...result, sessions: [...current.sessions, ...result.sessions] }
          : result,
      );
      setNotice(
        result.sessions.length
          ? `${name} sessions loaded.`
          : `No saved ${name} sessions.`,
      );
    } catch {
      setNotice(`${name} sessions could not be loaded. Try again.`);
    } finally {
      setPending(false);
    }
  }

  async function loadHistory(session: string, offset = 0) {
    setSelected(session);
    if (!offset) {
      setPage(undefined);
      setLoaded(undefined);
    }
    setPending(true);
    try {
      const [result, preferred] = await Promise.all([
        readProductHistory<T>(workspace, session, offset, product),
        readLifePreference(workspace, session),
      ]);
      setLoaded(
        preferred ? { evaluationVersion, preference: preferred } : undefined,
      );
      if (!result) throw new Error();
      setPage((current) =>
        offset && current
          ? {
              ...result,
              revisions: [...current.revisions, ...result.revisions],
            }
          : result,
      );
      setNotice(
        result.revisions.length
          ? "Quote history loaded."
          : "This session has no evaluations yet.",
      );
    } catch {
      setNotice("Quote history could not be loaded. Try again.");
    } finally {
      setPending(false);
    }
  }

  async function selectPreferred(revision: string) {
    if (!selected || !preference || pending || selecting.current) return;
    selecting.current = true;
    setPending(true);
    try {
      let request = attempt.current;
      if (
        !request ||
        request.session !== selected ||
        request.revision !== revision ||
        request.version !== preference.version
      ) {
        request = {
          session: selected,
          revision,
          version: preference.version,
          id: crypto.randomUUID(),
        };
        attempt.current = request;
      }
      const result = await chooseLifePreference(
        workspace,
        selected,
        revision,
        request.version,
        request.id,
      );
      if ("error" in result) {
        if (result.error === "changed") {
          attempt.current = undefined;
          setLoaded(undefined);
          setNotice(
            "The quote or preference changed. Refresh quote history and review the latest results.",
          );
        } else {
          setNotice("The preference could not be saved. Try again.");
        }
      } else {
        attempt.current = undefined;
        setLoaded({ evaluationVersion, preference: result });
        setNotice("Preferred quote saved.");
      }
    } catch {
      setNotice("The preference could not be saved. Try again.");
    } finally {
      selecting.current = false;
      setPending(false);
      status.current?.focus();
    }
  }

  return {
    sessions,
    selected,
    page,
    pending,
    notice,
    status,
    preference,
    selectPreferred: (event: MouseEvent<HTMLButtonElement>) =>
      void selectPreferred(event.currentTarget.value),
    refreshSessions: () => void loadSessions(),
    nextSessions: () => {
      if (sessions?.next_offset != null)
        void loadSessions(sessions.next_offset);
    },
    select: (event: MouseEvent<HTMLButtonElement>) =>
      void loadHistory(event.currentTarget.value),
    refreshHistory: () => {
      if (selected) void loadHistory(selected);
    },
    nextHistory: () => {
      if (selected && page?.next_offset != null)
        void loadHistory(selected, page.next_offset);
    },
  };
}
