# Frontend

Use Node.js 24.16.0 and pnpm 12.31.0. From this directory:

```sh
pnpm install --frozen-lockfile --ignore-scripts --strict-peer-dependencies
pnpm dev --hostname 127.0.0.1
```

Run the checks and create a production build:

```sh
pnpm lint
pnpm format:check
pnpm typecheck
pnpm test:unit
pnpm build
```

For the AE-6 acceptance scenarios, leave the built frontend running on loopback port 3100 with `pnpm start --hostname 127.0.0.1 --port 3100`, then run the acceptance suite from the [backend](../backend/README.md).

## Workspace access

Set `ADVISOR_PUBLIC_ORIGIN` to the configured same-origin HTTPS adviser URL on the frontend and backend. Set `ADVISOR_BACKEND_ORIGIN` at build and runtime if the backend address differs from `http://127.0.0.1:8000`. Open **Quote workspaces** on the home page. Sign in, start a workspace, and save or reopen the optional synthetic draft age. Workspace and identity requests use the existing synthetic adviser session.
