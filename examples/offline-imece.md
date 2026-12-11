# Offline imece

Run the real orchestrator (Kapı 1, IRADE, Kapı 2, Kapı 3) with scripted
answers. No provider key is read and no success rate is claimed.

```bash
uv run milyonus imece mock "Explain why a village shares one well" --agents 17
```

The JSON report sets `measured` and `benchmark` to false. A non-zero exit
means the scripted pipeline itself did not accept the answer, which is a
wiring failure, not a model score.

See also `examples/kervan-local.md`.
