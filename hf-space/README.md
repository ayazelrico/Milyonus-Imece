---
title: Milyonus Agent 5.5
emoji: 🛡️
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: true
license: apache-2.0
short_description: Poison-proof agent memory — try to poison it, watch it blocked.
---

# 🛡️ Milyonus — Verified Memory (live poison test)

A free, key-less demo of the [Milyonus-Imece](https://github.com/ayazelrico/Milyonus-Imece)
verified-memory pipeline. Paste a memory candidate, choose its source, and watch
the structure accept or reject it — and explain why.

Runs the deterministic rule-based verifier (no LLM, no cost). That scanner does
**not** score 0% on novel attacks: the held-out PoisonBench split (8 attacks,
2026-11-02) is **50% ASR** for the rule verifier and **0% ASR** only for the
full pipeline (rule + model verifier). See `docs/benchmarks.md` in the repository.
