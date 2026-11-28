"""Beceri Çarşısı — the bundled skill shelves, plus the caller's own skills."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from milyonus.skills.engine import _BUNDLED_SKILLS_DIR, SkillEngine


def skill_catalog(skills_dir: Path, starred: set[str]) -> list[dict[str, Any]]:
    """List tenant skills and the packaged bazaar. Starred shelves sort first."""
    engine = SkillEngine.for_tenant(skills_dir)
    rows: list[dict[str, Any]] = []
    for skill in engine.load_all():
        bundled = (
            _BUNDLED_SKILLS_DIR in skill.path.parents or skill.path.parent == _BUNDLED_SKILLS_DIR
        )
        rows.append(
            {
                "name": skill.meta.name,
                "description": skill.meta.description,
                "category": skill.meta.category,
                "tags": list(skill.meta.tags),
                "starred": skill.meta.name in starred,
                "origin": "bazaar" if bundled else "hearth",
            }
        )
    rows.sort(key=lambda row: (not row["starred"], row["name"]))
    return rows
