# Observability

What ships today, and what is still operator-configured.

## Logs

The web process writes one JSON object per request on stdout
(`event`, `method`, `path`, `status`, `duration_ms`). Authorization,
cookie, and CSRF header values are not logged. There is no hosted
dashboard in this repository.

## Metrics

`GET /metrics` is Prometheus text. It stays open for local development.
When `MILYONUS_WEB_SECURE=1` or `MILYONUS_METRICS_TOKEN` is set, a session
cookie or `Authorization: Bearer <token>` is required.

The signed-in **Ops** panel in the web sidebar reads the same endpoint.
It shows the live process counters. It is not a historical dashboard.

## Traces

Set `MILYONUS_OTEL=1` and `OTEL_EXPORTER_OTLP_ENDPOINT`, and install the
extra:

```bash
uv sync --extra otel
```

If the SDK is missing, the process logs `otel.unavailable` and continues.

## Rate limits across processes

The default counter is SQLite (`BEGIN IMMEDIATE` on the shared WAL file).
`MILYONUS_REDIS_URL` plus `uv sync --extra redis` moves the counter to Redis.
İmece stop flags are rows in `run_stops`, so a second process can halt a run
it did not start.

## Token reservation

`imece.token_reserve` defaults to `0`, which keeps the historical admission
check (completed calls only). Set it above zero to hold that many tokens
for each in-flight call before the model returns. No live dollar or token
measurement of this switch is recorded here.
