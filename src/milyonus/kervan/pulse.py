"""Köy Nabzı — the village pulse of an imece at any scale."""

from __future__ import annotations

from typing import Any

from milyonus.imece.scale import COUNCIL_SIZE, allocate


def village_pulse(total: int) -> dict[str, Any]:
    """Distribute ``total`` agents and narrate the village in Turkish and English.

    IRADE's five seats stay outside the count, matching ``scale.allocate``.
    """
    allocation = allocate(total)
    blocks: list[dict[str, Any]] = []
    for spec, count in allocation.rows():
        blocks.append(
            {
                "key": spec.key,
                "label": spec.label,
                "count": count,
                "kind": spec.kind,
                "necessity": spec.necessity,
                "floor": spec.floor,
                "share": round(count / total, 4) if total else 0.0,
            }
        )
    by_key = {row["key"]: row for row in blocks}
    production = by_key["production"]["count"]
    framing = by_key["framing"]["count"]
    approval = by_key["approval"]["count"]
    red = by_key["red_team"]["count"]
    chronicle_tr = (
        f"{total} kişilik imece kuruldu. Ocağın başında {production} üretici duruyor; "
        f"Kapı 1'de {framing} çerçeveleyici soruyu donduruyor, "
        f"Kapı 3'te {approval} onay mercii süreci görmeden hükmü bekliyor. "
        f"Kırmızı takım {red} kişiyle ayrı duruyor — kimse kendi hatasını tek başına yakalamak zorunda değil."
    )
    chronicle_en = (
        f"An imece of {total} is gathered. {production} producers stand at the hearth; "
        f"{framing} framers at Gate 1 freeze the question, and "
        f"{approval} approvers at Gate 3 wait to judge without having seen the process. "
        f"The red team holds {red} seats apart — no layer has to catch its own mistakes alone."
    )
    heat = _heat(total)
    return {
        "agents": total,
        "council_outside": COUNCIL_SIZE,
        "heat": heat,
        "heat_tr": {"low": "ılıman", "medium": "sıcak", "high": "kızgın", "blaze": "alev"}[heat],
        "blocks": blocks,
        "chronicle_tr": chronicle_tr,
        "chronicle_en": chronicle_en,
        "min_floor_held": all(row["count"] >= row["floor"] for row in blocks),
    }


def _heat(total: int) -> str:
    if total < 40:
        return "low"
    if total < 200:
        return "medium"
    if total < 2000:
        return "high"
    return "blaze"
