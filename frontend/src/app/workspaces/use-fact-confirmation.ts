"use client";

import { useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import {
  confirmWorkspaceFacts,
  lookUpCustomer,
  type Observation,
} from "./fact-actions";
import type { Workspace } from "./api";

type Customer = { reference: string; observation: Observation };

export function useFactConfirmation(workspace: Workspace) {
  const router = useRouter();
  const [mode, setMode] = useState<"customer" | "prospect">();
  const [customer, setCustomer] = useState<Customer>();
  const [version, setVersion] = useState(workspace.version);
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const status = useRef<HTMLParagraphElement>(null);

  function announce(value: string) {
    setMessage(value);
    status.current?.focus();
  }

  function choose(value: "customer" | "prospect") {
    setMode(value);
    setCustomer(undefined);
    setMessage("");
  }

  async function lookup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const reference = String(
      new FormData(event.currentTarget).get("reference"),
    );
    setCustomer(undefined);
    setPending(true);
    try {
      const result = await lookUpCustomer(workspace.id, reference);
      if ("error" in result) {
        announce(result.error);
      } else {
        setCustomer({ reference, observation: result.observation });
        announce("Source facts loaded. Review and confirm the permitted age.");
      }
    } catch {
      announce("Customer lookup is unavailable. Try again.");
    } finally {
      setPending(false);
    }
  }

  async function confirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (mode === "customer" && !customer) return;
    const age = String(new FormData(event.currentTarget).get("confirmed-age"));
    setPending(true);
    try {
      const result = await confirmWorkspaceFacts(
        workspace.id,
        Math.max(version, workspace.version),
        age,
        customer,
      );
      if ("error" in result) {
        announce(result.error);
      } else {
        setVersion(result.version);
        announce("Confirmed facts saved.");
        router.refresh();
      }
    } catch {
      announce("Facts could not be confirmed. Try again.");
    } finally {
      setPending(false);
    }
  }

  return {
    mode,
    observation: customer?.observation,
    pending,
    message,
    status,
    chooseCustomer: () => choose("customer"),
    chooseProspect: () => choose("prospect"),
    lookup,
    confirm,
    clearCustomer: () => setCustomer(undefined),
  };
}
