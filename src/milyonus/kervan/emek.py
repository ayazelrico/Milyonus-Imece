"""Emek Defteri — ranks, badges, and streaks for labor given to the imece."""

from __future__ import annotations

from typing import Any

# Points granted by each companion. Daily-once actions are enforced by the store.
POINTS: dict[str, int] = {
    "pulse": 5,
    "oath": 15,
    "oath_step": 4,
    "truth": 8,
    "oracle": 8,
    "bazaar_star": 4,
    "loadout": 8,
    "capsule": 12,
    "duel": 8,
    "sound": 3,
    "recipe": 10,
    "whisper": 6,
    "upvote": 1,
    "constellation": 5,
    "ignite": 12,
    "watch": 15,
}

DAILY_ONCE = frozenset({"watch"})

RANKS: tuple[tuple[int, str, str, str], ...] = (
    (0, "cirak", "Çırak", "Apprentice"),
    (25, "yoldas", "Yoldaş", "Companion"),
    (80, "usta", "Usta", "Master"),
    (200, "agha", "Köy Ağası", "Village Elder"),
    (500, "kervanbasi", "Kervanbaşı", "Caravan Master"),
    (1000, "efsane", "İmece Efsanesi", "Legend of the İmece"),
)

BADGES: tuple[tuple[str, str, str, str], ...] = (
    ("pulse", "first-bell", "İlk Çan", "First Bell"),
    ("oath", "first-oath", "İlk Yemin", "First Oath"),
    ("truth", "first-circle", "İlk Çember", "First Circle"),
    ("oracle", "first-oracle", "İlk Kahin", "First Oracle"),
    ("bazaar_star", "first-star", "İlk Yıldız (Çarşı)", "First Bazaar Star"),
    ("loadout", "first-loadout", "İlk Heybe", "First Loadout"),
    ("capsule", "first-capsule", "İlk Mühür", "First Seal"),
    ("duel", "first-duel", "İlk Düet", "First Duet"),
    ("sound", "first-voice", "İlk Ses", "First Voice"),
    ("recipe", "first-recipe", "İlk Tarif", "First Recipe"),
    ("whisper", "first-whisper", "İlk Fısıltı", "First Whisper"),
    ("constellation", "first-sky", "İlk Gök", "First Sky"),
    ("ignite", "sky-keeper", "Göğü Yakan", "Sky Keeper"),
    ("watch", "first-watch", "İlk Nöbet", "First Watch"),
)


def rank_for(points: int) -> dict[str, Any]:
    """Return the current rank and the next threshold, if any."""
    current = RANKS[0]
    nxt: tuple[int, str, str, str] | None = None
    for index, row in enumerate(RANKS):
        if points >= row[0]:
            current = row
            nxt = RANKS[index + 1] if index + 1 < len(RANKS) else None
    return {
        "rank_id": current[1],
        "rank_tr": current[2],
        "rank_en": current[3],
        "next_rank_tr": None if nxt is None else nxt[2],
        "next_rank_en": None if nxt is None else nxt[3],
        "next_at": None if nxt is None else nxt[0],
    }


def badges_for(actions: set[str]) -> list[dict[str, str]]:
    unlocked: list[dict[str, str]] = []
    for action, badge_id, name_tr, name_en in BADGES:
        if action in actions:
            unlocked.append(
                {"id": badge_id, "action": action, "name_tr": name_tr, "name_en": name_en}
            )
    return unlocked


def streak_ending(days: list[str], today: str) -> int:
    """Count a consecutive UTC-day streak that includes today or yesterday."""
    have = set(days)
    if today not in have:
        year, month, day = (int(part) for part in today.split("-"))
        from datetime import date, timedelta

        yesterday = (date(year, month, day) - timedelta(days=1)).isoformat()
        if yesterday not in have:
            return 0
        cursor = yesterday
    else:
        cursor = today
    from datetime import date, timedelta

    count = 0
    y, m, d = (int(part) for part in cursor.split("-"))
    current = date(y, m, d)
    while current.isoformat() in have:
        count += 1
        current -= timedelta(days=1)
    return count


def summarize_emek(
    *,
    points: int,
    actions: set[str],
    days: list[str],
    today: str,
    recent: list[dict[str, Any]],
) -> dict[str, Any]:
    summary = rank_for(points)
    summary.update(
        {
            "points": points,
            "badges": badges_for(actions),
            "streak_days": streak_ending(days, today),
            "recent": recent,
        }
    )
    return summary
