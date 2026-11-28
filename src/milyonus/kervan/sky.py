"""Takımyıldız — the canonical night sky of the imece, and cluster math."""

from __future__ import annotations

from typing import Any

# x, y are percentages of the sky (0–100). kind is a hue hint for the UI.
CANON_SKY: tuple[dict[str, Any], ...] = (
    {"label": "İmece", "x": 50, "y": 58, "kind": "hearth"},
    {"label": "IRADE", "x": 50, "y": 28, "kind": "will"},
    {"label": "Kapı 1", "x": 24, "y": 40, "kind": "gate"},
    {"label": "Kapı 2", "x": 76, "y": 40, "kind": "gate"},
    {"label": "Kapı 3", "x": 50, "y": 80, "kind": "gate"},
    {"label": "Gözlemci", "x": 16, "y": 72, "kind": "watch"},
    {"label": "İnsan", "x": 84, "y": 72, "kind": "human"},
)

CANON_BONDS: tuple[tuple[str, str, str], ...] = (
    ("İmece", "IRADE", "karar"),
    ("Kapı 1", "İmece", "çerçeve"),
    ("İmece", "Kapı 2", "gerçek"),
    ("Kapı 2", "Kapı 3", "kanıt"),
    ("Gözlemci", "İmece", "nöbet"),
    ("İnsan", "Kapı 3", "son söz"),
    ("IRADE", "Kapı 1", "ölçüt"),
)


def cluster_ids(star_ids: list[str], bonds: list[tuple[str, str]]) -> list[list[str]]:
    """Connected components. Isolated stars are their own clusters."""
    parent = {star_id: star_id for star_id in star_ids}

    def find(node: str) -> str:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    known = set(star_ids)
    for left, right in bonds:
        if left not in known or right not in known or left == right:
            continue
        ra, rb = find(left), find(right)
        if ra != rb:
            parent[rb] = ra
    groups: dict[str, list[str]] = {}
    for star_id in star_ids:
        groups.setdefault(find(star_id), []).append(star_id)
    return list(groups.values())
