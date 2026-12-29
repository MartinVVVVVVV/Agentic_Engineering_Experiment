"use client";

import { useState } from "react";
import {
  listLifeSessions,
  readLifeHistory,
  type LifeSessionPage,
  type LifeHistoryPage,
} from "./life-quote-actions";

export function useLifeHistory(workspace: string) {
  const [sessions, setSessions] = useState<LifeSessionPage>();
  const [selected, setSelected] = useState<string>();
  const [page, setPage] = useState<LifeHistoryPage>();
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");

  async function loadSessions(offset = 0) {
    setPending(true);
    try {
      const result = await listLifeSessions(workspace, offset);
      if (!result) throw new Error();
      setSessions((current) =>
        offset && current
          ? { ...result, sessions: [...current.sessions, ...result.sessions] }
          : result,
      );
      setNotice(
        result.sessions.length
          ? "Life sessions loaded."
          : "No saved Life sessions.",
      );
    } catch {
      setNotice("Life sessions could not be loaded. Try again.");
    } finally {
      setPending(false);
    }
  }

  async function loadHistory(session: string, offset = 0) {
    setSelected(session);
    if (!offset) setPage(undefined);
    setPending(true);
    try {
      const result = await readLifeHistory(workspace, session, offset);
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

  return {
    sessions,
    selected,
    page,
    pending,
    notice,
    refreshSessions: () => void loadSessions(),
    nextSessions: () => {
      if (sessions?.next_offset != null)
        void loadSessions(sessions.next_offset);
    },
    select: (id: string) => void loadHistory(id),
    refreshHistory: () => {
      if (selected) void loadHistory(selected);
    },
    nextHistory: () => {
      if (selected && page?.next_offset != null)
        void loadHistory(selected, page.next_offset);
    },
  };
}
