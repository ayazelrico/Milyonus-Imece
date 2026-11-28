"""İmece Sesi — generative presets. The browser plays them; nothing is fetched."""

from __future__ import annotations

from typing import Any

SOUND_PRESETS: tuple[dict[str, Any], ...] = (
    {
        "id": "hearth",
        "name_tr": "Ocak",
        "name_en": "Hearth",
        "tempo": 72,
        "mood": "warm",
        "notes": [196.0, 247.0, 294.0, 330.0, 392.0],
        "duration": 4.8,
    },
    {
        "id": "gate",
        "name_tr": "Kapı",
        "name_en": "Gate",
        "tempo": 60,
        "mood": "stern",
        "notes": [220.0, 277.0, 330.0, 440.0],
        "duration": 5.2,
    },
    {
        "id": "swarm",
        "name_tr": "Sürü",
        "name_en": "Swarm",
        "tempo": 108,
        "mood": "bright",
        "notes": [330.0, 392.0, 494.0, 587.0, 659.0],
        "duration": 3.6,
    },
    {
        "id": "night",
        "name_tr": "Gece",
        "name_en": "Night",
        "tempo": 52,
        "mood": "still",
        "notes": [146.8, 174.6, 220.0, 261.6],
        "duration": 6.4,
    },
    {
        "id": "bazaar",
        "name_tr": "Çarşı",
        "name_en": "Bazaar",
        "tempo": 96,
        "mood": "lively",
        "notes": [262.0, 311.0, 349.0, 392.0, 466.0, 523.0],
        "duration": 4.2,
    },
    {
        "id": "kervan",
        "name_tr": "Yol",
        "name_en": "Road",
        "tempo": 80,
        "mood": "journey",
        "notes": [174.6, 220.0, 261.6, 349.2, 440.0],
        "duration": 5.5,
    },
)


def preset_by_id(preset_id: str) -> dict[str, Any] | None:
    for preset in SOUND_PRESETS:
        if preset["id"] == preset_id:
            return dict(preset)
    return None
