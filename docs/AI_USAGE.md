# AI usage log

The rules for the build phase allow AI help as long as every use is recorded here and the author can explain the result.
One row per use: date, task, tool, what it was used for, and how the result was checked.

| Date | Task | Who | Tool | Used for | How it was checked |
|---|---|---|---|---|---|
| 2026-12-11 | DEMO-38 (FE-10) | Akbope | Claude (Claude Code) | Help setting up the frontend: Vite/React/TS config, i18n setup, API client with token refresh, Dockerfile and nginx config; planning the commits | Read every file; `npm run build`, `npm run lint` and `npm run format:check` pass; checked that kk/ru/en have the same keys; ran the app and switched languages |
| 2026-12-11 | FE-11 | Akbope | Claude (Claude Code) | Help writing the login, register, projects and members screens, the route guard and the fake BE-06 API (MSW) used until the backend is ready | Read every file; build, lint and format checks pass; ran the whole flow in a browser (register, wrong password, create workspace and project, reload stays logged in, logout, add and remove a member, Kazakh labels) |
