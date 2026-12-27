"use client";

import type { Workspace } from "./api";
import { useFactConfirmation } from "./use-fact-confirmation";

export function FactConfirmation({ workspace }: { workspace: Workspace }) {
  const {
    mode,
    observation,
    pending,
    message,
    status,
    chooseCustomer,
    chooseProspect,
    lookup,
    confirm,
    clearCustomer,
  } = useFactConfirmation(workspace);
  return (
    <section aria-labelledby="fact-confirmation">
      <h2 id="fact-confirmation">Confirm customer or prospect facts</h2>
      <fieldset disabled={pending}>
        <legend>Choose the customer type</legend>
        <label>
          <input
            name="customer-mode"
            type="radio"
            checked={mode === "customer"}
            onChange={chooseCustomer}
          />
          Existing customer
        </label>{" "}
        <label>
          <input
            name="customer-mode"
            type="radio"
            checked={mode === "prospect"}
            onChange={chooseProspect}
          />
          Prospect
        </label>
      </fieldset>
      {mode === "customer" && (
        <form onSubmit={lookup}>
          <fieldset disabled={pending}>
            <label htmlFor="customer-reference">
              Synthetic customer reference
            </label>
            <input
              id="customer-reference"
              name="reference"
              required
              maxLength={36}
              onChange={clearCustomer}
            />
            <button type="submit">Look up customer</button>
          </fieldset>
        </form>
      )}
      <p ref={status} role="status" tabIndex={-1}>
        {message}
      </p>
      {observation && (
        <dl>
          <dt>Source age</dt>
          <dd>{observation.age ?? "Unanswered"}</dd>
          <dt>Source and version</dt>
          <dd>
            {observation.source} · {observation.source_version}
          </dd>
          <dt>Observed at</dt>
          <dd>{observation.observed_at}</dd>
          <dt>Freshness</dt>
          <dd>{observation.freshness.toLowerCase()}</dd>
        </dl>
      )}
      {(mode === "prospect" || observation) && (
        <form onSubmit={confirm}>
          <fieldset disabled={pending}>
            <label htmlFor="confirmed-age">
              Confirmed age in years (optional)
            </label>
            <input
              id="confirmed-age"
              name="confirmed-age"
              type="number"
              min={0}
              max={120}
              step={1}
              defaultValue={
                observation?.freshness === "FRESH"
                  ? (observation.age ?? "")
                  : ""
              }
            />
            <button type="submit">Confirm and save facts</button>
          </fieldset>
        </form>
      )}
    </section>
  );
}
