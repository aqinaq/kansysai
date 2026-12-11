# KanSysAI frontend

Vite + React + TypeScript. Owner: Akbope (FE-10 … FE-18).

## Run

```bash
cp .env.example .env
npm install
npm run dev          # http://localhost:5173, /api is proxied to the backend on :8000
```

| Script                            | What it does                                                                                                                             |
| --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `npm run build`                   | type-check and build into `dist/`                                                                                                        |
| `npm run lint`                    | oxlint                                                                                                                                   |
| `npm run format` / `format:check` | Prettier                                                                                                                                 |
| `npm run gen:api`                 | generate `src/api/schema.d.ts` from the backend's `/api/v1/openapi.json` (needs the backend running, or `API_SPEC=path/to/openapi.json`) |

### Without the backend (fake API)

With `VITE_MOCK_API=true` in `.env` (the default in `.env.example`), a fake backend in `src/mocks/` answers `/api/v1` inside the browser, using the same paths, JSON and error format as BE-06. Log in as **demo@kansys.ai / demo1234**, or register a new user.
The fake data lives in localStorage; to reset it, run `localStorage.removeItem('kansysai-mock-db')` in the browser console.
When the real backend is running, set `VITE_MOCK_API=false` and restart `npm run dev`. The fake API is never part of the production build.

Docker: `docker build -t kansysai-web .`; nginx serves the app on port 80 and proxies `/api` to the `api` service.

## Structure

```
src/
  auth/       current user (useMe) and the route guard that sends logged-out users to /login
  mocks/      fake BE-06 API for development without the backend (MSW)
  api/        fetch client (token in memory, refresh cookie, one shared refresh), types, endpoints
  i18n/       kk / ru / en labels; the chosen language is saved in localStorage (FR-16)
  layout/     app shell with the sidebar from the October prototype
  components/ shared pieces: language switcher, loading / empty / error states
  pages/      one file per screen
  router.tsx  routes
```

No text is hard-coded in components: every label comes from `src/i18n/locales/*.json`.
