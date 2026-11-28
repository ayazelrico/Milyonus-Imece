"""Detect code deliveries that Kapı 3 must not accept on model judgement alone."""

from __future__ import annotations

import re

# Conservative on purpose: ordinary questions ("what is 2+2?", "task") must not match.
_CODE_TASK = re.compile(
    r"(```|"
    r"^\s*(?:def|class|function|fn|const|let)\s+\w+|"
    r"\bpython\b|"
    r"\b(?:implement|write|code|program)\b.{0,60}\b(?:function|class|script|api|endpoint|program)\b|"
    r"\b(?:kodla|fonksiyon yaz|betik yaz)\b)",
    re.IGNORECASE | re.MULTILINE | re.DOTALL,
)


def is_code_task(text: str) -> bool:
    """True when the request is asking for a code deliverable."""
    return bool(_CODE_TASK.search(text or ""))


def executable_verification(label: str | None) -> bool:
    """True when a gate report was produced by an isolated Python backend."""
    return str(label or "").startswith("python:")
