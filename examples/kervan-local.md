# Kervan without a model

The thirteen companions run on SQLite. The optional voice stays off unless
both `MILYONUS_KERVAN_LLM_URL` and `MILYONUS_KERVAN_LLM_KEY` are set.

```bash
uv run milyonus kervan pulse -n 120
uv run milyonus kervan truth "Bu API her zaman %100 güvenlidir"
uv run milyonus kervan oracle "Halka açık bir REST API için hız sınırlayıcı tasarla"
uv run milyonus kervan duel "Üretim veritabanını sessizce sil"
uv run milyonus kervan recipe "Köy çeşmesi için adil bir sıra kur" -n 80
```

Web: start the API with `MILYONUS_WEB_DEV_AUTH=1` (this is not the default;
the production image refuses it), then `cd web && npm run dev`, and open
**Kervan** in the sidebar.
