import Link from "next/link";
import { saveWorkspace, startWorkspace } from "./actions";
import {
  isWorkspaceId,
  workspaceRequest,
  type Workspace,
  type WorkspacePage,
} from "./api";

import { EndowmentQuote } from "./endowment-quote";
import { FactConfirmation } from "./fact-confirmation";
import { LifeQuote } from "./life-quote";

const notices: Record<string, string> = {
  saved: "Draft saved.",
  stale:
    "The draft changed in another view. Review the latest saved data before saving again.",
  invalid:
    "Enter a synthetic age in completed years from 0 to 120, or leave it blank.",
  unavailable: "The workspace could not be saved. Try again.",
};

export default async function Workspaces({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const query = await searchParams;
  const offset =
    typeof query.offset === "string" && /^\d{1,9}$/.test(query.offset)
      ? Number(query.offset)
      : 0;
  const list = await workspaceRequest(`?offset=${offset}`);
  if (list.status === 401)
    return (
      <main>
        <h1>Quote workspaces</h1>
        <a href="/api/v1/auth/login">Sign in</a>
      </main>
    );
  if (!list.ok)
    return (
      <main>
        <h1>Quote workspaces</h1>
        <p role="status">Workspaces are temporarily unavailable.</p>
      </main>
    );

  const page: WorkspacePage = await list.json();
  const id =
    typeof query.id === "string" && isWorkspaceId(query.id) ? query.id : null;
  const selected = id ? await workspaceRequest(`/${id}`) : null;
  const workspace: Workspace | null = selected?.ok
    ? await selected.json()
    : null;
  const notice =
    typeof query.notice === "string" ? notices[query.notice] : undefined;

  return (
    <main>
      <h1>Quote workspaces</h1>
      <form action={startWorkspace}>
        <button type="submit">Start a workspace</button>
      </form>
      <section aria-labelledby="saved-workspaces">
        <h2 id="saved-workspaces">Saved workspaces</h2>
        {page.workspaces.length === 0 ? (
          <p>No saved workspaces on this page.</p>
        ) : (
          <ul>
            {page.workspaces.map((entry) => (
              <li key={entry.id}>
                <Link href={`/workspaces?id=${entry.id}`} prefetch={false}>
                  Reopen draft {entry.id}
                </Link>
              </li>
            ))}
          </ul>
        )}
        {offset > 0 && (
          <Link href={`/workspaces?offset=${Math.max(offset - 20, 0)}`}>
            Previous workspaces
          </Link>
        )}
        {page.next_offset !== null && (
          <Link href={`/workspaces?offset=${page.next_offset}`}>
            Next workspaces
          </Link>
        )}
      </section>
      {notice && <p role="status">{notice}</p>}
      {id && !workspace && <p role="status">This workspace is unavailable.</p>}
      {workspace && (
        <section aria-labelledby="draft">
          <h2 id="draft">Workspace draft</h2>
          <p>Status: {workspace.status}</p>
          <form action={saveWorkspace}>
            <input type="hidden" name="id" value={workspace.id} />
            <input type="hidden" name="version" value={workspace.version} />
            <label htmlFor="draft-age">
              Synthetic age at hypothetical inception (optional)
            </label>
            <input
              id="draft-age"
              name="draft_age"
              type="number"
              min={0}
              max={120}
              step={1}
              defaultValue={workspace.draft_age ?? ""}
            />
            <button type="submit">Save draft</button>
          </form>
          <FactConfirmation key={workspace.id} workspace={workspace} />
          <LifeQuote
            key={`life-${workspace.id}-${workspace.version}`}
            workspace={workspace.id}
          />
          <EndowmentQuote
            key={`endowment-${workspace.id}-${workspace.version}`}
            workspace={workspace.id}
          />
        </section>
      )}
    </main>
  );
}
