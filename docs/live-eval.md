# PLAN-5X live matrix

Repeatable real-model program: N tasks × M repeats. Each finished run is one
JSON file. `aggregate.json` is written only after those runs. A plan file is
not a result: `success_rate` stays `null` and `measured` is `false`.

This repository does not contain a measured matrix from 2026-11-28. The
environment that added the harness had none of the provider keys below, so no
success rate and no dollar figure were recorded.

## Credentials

Set one of:

| Variable | Provider |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter (OpenAI-compatible base URL in config) |
| `ANTHROPIC_API_KEY` | Anthropic |
| `OPENAI_API_KEY` | OpenAI |

Also configure `~/.milyonus/config.toml` (`docs/config.example.toml`). Code
tasks in the built-in set use `verification=python` (Docker or macOS sandbox).

## Cost

No measured USD is stated here. Each run is capped by `imece.max_tokens`
(default 2,000,000 tokens for a normal imece run). The matrix CLI defaults to
`--max-tokens 200000` and `--agents 17` so a dispatched job stays smaller than
a full 120-agent run. The invoice from the provider is the cost record. The
harness stores `tokens` and `cost_usd` from the orchestrator when a run
actually finishes; those fields are omitted from plans.

## Commands

```bash
# Plan only. Writes plan.json with success_rate null. No model calls.
uv run milyonus eval matrix --prepare --tasks 3 --repeats 2 \
  --out docs/experiments/live-matrix-plan

# Real runs. Exits 2 when no provider key is set and writes no rates.
uv run milyonus eval matrix --run --tasks 3 --repeats 2 \
  --out docs/experiments/live-matrix-$(date -u +%F)
```

Exit `0` after a real run or a prepare. Exit `2` from `--run` when credentials
are missing. Exit `1` on a bad argument.

GitHub Actions workflow `.github/workflows/live-eval.yml` is
`workflow_dispatch` only. Choose `prepare` (default) or `run`. The `run` mode
expects one of the provider secrets on the repository.

## Code deliveries and Kapı 3

`imece.code_verification` defaults to `require`. A request classified as code
(`imece/code_task.py`) is not accepted by Kapı 3 unless the final gate report
came from isolated Python (`verification` starts with `python:`).

| Value | Behavior |
|---|---|
| `require` | Default. Model-judged code deliveries cannot be accepted. |
| `auto` | A code request upgrades `verification` from `model` to `python` for that run. |
| `allow_model` | Escape hatch. Previous model-judged acceptance stays available. |

Existing config files keep loading: the new key is optional. Set
`code_verification = "allow_model"` next to `verification = "model"` to keep
the old acceptance rule. Non-code prompts are unchanged.
