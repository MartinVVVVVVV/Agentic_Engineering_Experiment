import { cookies, headers } from "next/headers";

export type Workspace = {
  id: string;
  status: string;
  draft_age: number | null;
  version: number;
};

export type WorkspacePage = {
  workspaces: Workspace[];
  next_offset: number | null;
};

const sessionCookie = "__Host-advisorone-session";

export function isWorkspaceId(value: string): boolean {
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
    value,
  );
}

export async function workspaceRequest(
  suffix = "",
  options: { method?: "POST" | "PUT"; body?: string } = {},
): Promise<Response> {
  const session = (await cookies()).get(sessionCookie)?.value;
  if (!session) return new Response(null, { status: 401 });

  const outgoing = new Headers({
    cookie: `${sessionCookie}=${encodeURIComponent(session)}`,
  });
  if (options.method) {
    const expected = process.env.ADVISOR_PUBLIC_ORIGIN?.replace(/\/$/, "");
    if (!expected || (await headers()).get("origin") !== expected) {
      return new Response(null, { status: 403 });
    }
    outgoing.set("origin", expected);
    if (options.body !== undefined)
      outgoing.set("content-type", "application/json");
  }
  const backend = process.env.ADVISOR_BACKEND_ORIGIN ?? "http://127.0.0.1:8000";
  try {
    return await fetch(`${backend}/api/v1/workspaces${suffix}`, {
      ...options,
      headers: outgoing,
      cache: "no-store",
      redirect: "error",
    });
  } catch {
    return new Response(null, { status: 503 });
  }
}
