# Milyonus Web (surface #7)

Vite + React 19 SPA for the browser product described in `PLAN-WEB.md`.

## Run

```bash
# API
uv sync --extra web --extra dev
uv run milyonus web start --host 127.0.0.1 --port 8787

# UI
cd web && npm install && npm run dev
```

Open http://localhost:5173. Set `MILYONUS_WEB_DEV_AUTH=1` and a
`MILYONUS_WEB_SECRET` of at least 32 characters to receive the magic-link token
in the API response. That flag is off unless you set it. The production image
refuses `MILYONUS_WEB_DEV_AUTH=1`.

End-to-end: `npm run e2e` (Playwright: login, approval, Kervan).
