"""Kervan routes — thirteen local companions on the web surface.

Authenticated and tenant-isolated. SQLite lives under the tenant home and is
created on first use. No paid API is required.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from milyonus.imece.scale import ScaleError
from milyonus.kervan.bazaar import skill_catalog
from milyonus.kervan.council import compile_recipe, gate_oracle, stage_duel, weigh_claim
from milyonus.kervan.llm import optional_voice
from milyonus.kervan.pulse import village_pulse
from milyonus.kervan.sky import CANON_BONDS, CANON_SKY
from milyonus.kervan.sound import SOUND_PRESETS, preset_by_id
from milyonus.kervan.store import KervanStore, load_seal_key
from milyonus.web.auth import SessionPrincipal
from milyonus.web.runner import tenant_home

_CHORUS: tuple[tuple[str, str], ...] = (
    (
        "Kapı Bekçisi",
        "Bugün bir karar alınacaksa, onu alan kişi işi yapacak kişi olmasın.",
    ),
    (
        "Ocak",
        "Küçük bir yemin, büyük bir plandan daha çok iş bitirir.",
    ),
    (
        "Onay Merci",
        "Kapı 3, sürecin güzelliğine değil, sonucun kanıtına bakar.",
    ),
)

_MANTRAS: tuple[tuple[str, str], ...] = (
    (
        "Gece, ocağın söndüğü saat değil; kapıların hâlâ durduğu saattir.",
        "Night is not when the hearth goes out. It is when the gates are still standing.",
    ),
    (
        "Nöbet, her şeyi yapmak değildir. Nöbet, bir şeyi kaçırmamaktır.",
        "A watch is not doing everything. A watch is not missing the one thing.",
    ),
    (
        "Yarınki imece, bu gece mühürlenen söze benzer.",
        "Tomorrow's imece resembles the word sealed tonight.",
    ),
    (
        "Sessiz bir gök de bir karardır: hangi yıldızın yanacağına henüz karar verilmemiştir.",
        "A quiet sky is also a decision: which star to light has not been chosen yet.",
    ),
)


class PulseIn(BaseModel):
    agents: int = Field(default=120, ge=17, le=100_000)


class OathIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    body: str = Field(min_length=2, max_length=4_000)
    witness: str = Field(default="", max_length=80)


class OathProgressIn(BaseModel):
    progress: int = Field(ge=0, le=100)
    witness: str = Field(default="", max_length=80)


class ClaimIn(BaseModel):
    text: str = Field(min_length=2, max_length=8_000)
    enrich: bool = False


class TaskIn(BaseModel):
    task: str = Field(min_length=2, max_length=8_000)
    enrich: bool = False


class RecipeIn(BaseModel):
    task: str = Field(min_length=2, max_length=8_000)
    agents: int = Field(default=120, ge=17, le=100_000)
    save: bool = True


class CapsuleIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    body: str = Field(min_length=1, max_length=8_000)
    unlock_at: float


class WhisperIn(BaseModel):
    text: str = Field(min_length=2, max_length=500)


class StarIn(BaseModel):
    label: str = Field(min_length=1, max_length=48)
    x: float = Field(ge=0, le=100)
    y: float = Field(ge=0, le=100)
    kind: str = Field(default="custom", min_length=1, max_length=24)


class BondIn(BaseModel):
    a: str = Field(min_length=8, max_length=64)
    b: str = Field(min_length=8, max_length=64)
    label: str = Field(default="", max_length=40)


class StarSkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    starred: bool = True


class LoadoutIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    skills: list[str] = Field(min_length=1, max_length=12)


class MixIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    tempo: int = Field(ge=40, le=180)
    mood: str = Field(default="custom", max_length=24)
    notes: list[float] = Field(min_length=2, max_length=8)


class PlayIn(BaseModel):
    preset_id: str = Field(min_length=1, max_length=40)


class WatchIn(BaseModel):
    note: str = Field(default="", max_length=500)


def mount_kervan_routes(
    app: FastAPI,
    *,
    root: Path,
    current: Callable[..., SessionPrincipal],
) -> None:
    """Attach the thirteen Kervan companions."""

    def _open(principal: SessionPrincipal) -> tuple[Path, KervanStore]:
        home = tenant_home(root, principal.tenant_id)
        return home, KervanStore(home / "kervan.sqlite")

    @app.get("/v1/kervan/pulse")
    def kervan_pulse_preview(
        agents: int = 120, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        del principal
        if agents < 17 or agents > 100_000:
            raise HTTPException(422, "agents must be between 17 and 100000")
        try:
            return village_pulse(agents)
        except ScaleError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/v1/kervan/pulse")
    def kervan_pulse(
        body: PulseIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        try:
            pulse = village_pulse(body.agents)
        except ScaleError as exc:
            raise HTTPException(422, str(exc)) from exc
        _home, store = _open(principal)
        try:
            pulse["emek"] = store.award("pulse")
        finally:
            store.close()
        return pulse

    @app.get("/v1/kervan/oaths")
    def kervan_oaths(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            return {"oaths": store.list_oaths()}
        finally:
            store.close()

    @app.post("/v1/kervan/oaths")
    def kervan_oath_create(
        body: OathIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            oath = store.create_oath(body.title.strip(), body.body.strip(), body.witness.strip())
            emek = store.award("oath")
        finally:
            store.close()
        return {"oath": oath, "emek": emek}

    @app.post("/v1/kervan/oaths/{oath_id}/progress")
    def kervan_oath_progress(
        oath_id: str, body: OathProgressIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            oath = store.advance_oath(oath_id, body.progress, body.witness)
            if oath is None:
                raise HTTPException(404, "oath not found")
            emek = store.award("oath_step") if oath.pop("raised") else store.emek()
        finally:
            store.close()
        return {"oath": oath, "emek": emek}

    @app.post("/v1/kervan/truth")
    def kervan_truth(
        body: ClaimIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        weighed = weigh_claim(body.text)
        if body.enrich:
            weighed["llm"] = optional_voice(
                "Weigh this claim in one short village-council remark:\n" + body.text
            )
        else:
            weighed["llm"] = {
                "used": False,
                "text": "",
                "reason": "Enrichment was not requested. The local circle answered.",
            }
        _home, store = _open(principal)
        try:
            weighed["emek"] = store.award("truth")
        finally:
            store.close()
        return weighed

    @app.post("/v1/kervan/oracle")
    def kervan_oracle(
        body: TaskIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        oracle = gate_oracle(body.task)
        _home, store = _open(principal)
        try:
            oracle["emek"] = store.award("oracle")
        finally:
            store.close()
        return oracle

    @app.post("/v1/kervan/duel")
    def kervan_duel(body: TaskIn, principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        duel = stage_duel(body.task)
        if body.enrich:
            duel["llm"] = optional_voice(
                "Continue this builder/critic duet in at most 60 words:\n" + body.task
            )
        else:
            duel["llm"] = {
                "used": False,
                "text": "",
                "reason": "Enrichment was not requested. The local duet stands.",
            }
        _home, store = _open(principal)
        try:
            duel["emek"] = store.award("duel")
        finally:
            store.close()
        return duel

    @app.post("/v1/kervan/recipes")
    def kervan_recipe(
        body: RecipeIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        try:
            recipe = compile_recipe(body.task, body.agents)
        except ScaleError as exc:
            raise HTTPException(422, str(exc)) from exc
        _home, store = _open(principal)
        try:
            if body.save:
                saved = store.save_recipe(recipe["title"], json.dumps(recipe, ensure_ascii=False))
                recipe["id"] = saved["id"]
            recipe["emek"] = store.award("recipe")
        finally:
            store.close()
        return recipe

    @app.get("/v1/kervan/recipes")
    def kervan_recipes(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            return {"recipes": store.list_recipes()}
        finally:
            store.close()

    @app.get("/v1/kervan/recipes/{recipe_id}")
    def kervan_recipe_one(
        recipe_id: str, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            found = store.get_recipe(recipe_id)
        finally:
            store.close()
        if found is None:
            raise HTTPException(404, "recipe not found")
        payload = json.loads(found["payload"])
        payload["id"] = found["id"]
        return payload

    @app.get("/v1/kervan/bazaar")
    def kervan_bazaar(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        home, store = _open(principal)
        try:
            starred = store.starred_names()
            loadouts = store.list_loadouts()
        finally:
            store.close()
        return {"skills": skill_catalog(home / "skills", starred), "loadouts": loadouts}

    @app.post("/v1/kervan/bazaar/star")
    def kervan_star_skill(
        body: StarSkillIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        home, store = _open(principal)
        try:
            known = {row["name"] for row in skill_catalog(home / "skills", set())}
            if body.name not in known:
                raise HTTPException(404, "skill not on the bazaar shelves")
            star = store.set_star(body.name, body.starred)
            emek = store.award("bazaar_star") if body.starred else store.emek()
        finally:
            store.close()
        return {"star": star, "emek": emek}

    @app.post("/v1/kervan/bazaar/loadouts")
    def kervan_loadout(
        body: LoadoutIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        home, store = _open(principal)
        try:
            known = {row["name"] for row in skill_catalog(home / "skills", set())}
            skills = []
            for name in body.skills:
                if name not in known:
                    raise HTTPException(404, f"unknown skill: {name}")
                if name not in skills:
                    skills.append(name)
            loadout = store.save_loadout(body.name.strip(), skills)
            emek = store.award("loadout")
        finally:
            store.close()
        return {"loadout": loadout, "emek": emek}

    @app.get("/v1/kervan/capsules")
    def kervan_capsules(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        home, store = _open(principal)
        try:
            key = load_seal_key(home)
            return {"capsules": store.list_capsules(key)}
        finally:
            store.close()

    @app.post("/v1/kervan/capsules")
    def kervan_capsule(
        body: CapsuleIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        now = time.time()
        if body.unlock_at < now + 30:
            raise HTTPException(422, "unlock_at must be at least 30 seconds in the future")
        if body.unlock_at > now + 86400 * 365 * 10:
            raise HTTPException(422, "unlock_at is too far")
        home, store = _open(principal)
        try:
            key = load_seal_key(home)
            capsule = store.seal_capsule(body.title.strip(), body.body, body.unlock_at, key)
            emek = store.award("capsule")
        finally:
            store.close()
        return {"capsule": capsule, "emek": emek}

    @app.get("/v1/kervan/whispers")
    def kervan_whispers(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            return {"whispers": store.list_whispers()}
        finally:
            store.close()

    @app.post("/v1/kervan/whispers")
    def kervan_whisper(
        body: WhisperIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            whisper = store.add_whisper(body.text.strip(), chorus=False)
            emek = store.award("whisper")
        finally:
            store.close()
        return {"whisper": whisper, "emek": emek}

    @app.post("/v1/kervan/whispers/chorus")
    def kervan_chorus(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            created = 0
            if not store.has_chorus():
                for handle, text in _CHORUS:
                    store.add_whisper(text, chorus=True, handle=handle)
                    created += 1
            whispers = store.list_whispers()
        finally:
            store.close()
        return {"created": created, "whispers": whispers}

    @app.post("/v1/kervan/whispers/{whisper_id}/upvote")
    def kervan_upvote(
        whisper_id: str, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            whisper = store.upvote(whisper_id)
            if whisper is None:
                raise HTTPException(404, "whisper not found")
            emek = store.award("upvote")
        finally:
            store.close()
        return {"whisper": whisper, "emek": emek}

    @app.get("/v1/kervan/constellation")
    def kervan_sky(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            return store.graph()
        finally:
            store.close()

    @app.post("/v1/kervan/constellation/stars")
    def kervan_star(body: StarIn, principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            star = store.add_star(body.label.strip(), body.x, body.y, body.kind.strip())
            emek = store.award("constellation")
            graph = store.graph()
        finally:
            store.close()
        return {"star": star, "graph": graph, "emek": emek}

    @app.post("/v1/kervan/constellation/stars/{star_id}/fade")
    def kervan_fade(star_id: str, principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            faded = store.fade_star(star_id)
            if not faded:
                raise HTTPException(404, "star not found")
            return store.graph()
        finally:
            store.close()

    @app.post("/v1/kervan/constellation/bonds")
    def kervan_bond(body: BondIn, principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            bond = store.add_bond(body.a, body.b, body.label.strip())
            if bond is None:
                raise HTTPException(404, "both stars must still be in the sky")
            return {"bond": bond, "graph": store.graph()}
        finally:
            store.close()

    @app.post("/v1/kervan/constellation/ignite")
    def kervan_ignite(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            created = 0
            ids: dict[str, str] = {}
            for spec in CANON_SKY:
                found = store.find_star_by_label(str(spec["label"]))
                if found is None:
                    made = store.add_star(
                        str(spec["label"]), float(spec["x"]), float(spec["y"]), str(spec["kind"])
                    )
                    ids[str(spec["label"])] = made["id"]
                    created += 1
                else:
                    ids[str(spec["label"])] = found["id"]
            for left, right, label in CANON_BONDS:
                store.add_bond(ids[left], ids[right], label)
            emek = store.award("ignite") if created else store.emek()
            graph = store.graph()
        finally:
            store.close()
        graph["created"] = created
        graph["emek"] = emek
        return graph

    @app.get("/v1/kervan/sound")
    def kervan_sound(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            mixes = store.list_mixes()
        finally:
            store.close()
        return {"presets": [dict(preset) for preset in SOUND_PRESETS], "mixes": mixes}

    @app.post("/v1/kervan/sound/mixes")
    def kervan_mix(body: MixIn, principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        notes = []
        for note in body.notes:
            if note < 40 or note > 2000:
                raise HTTPException(422, "notes must be frequencies between 40 and 2000")
            notes.append(round(float(note), 2))
        _home, store = _open(principal)
        try:
            mix = store.save_mix(body.name.strip(), body.tempo, body.mood.strip(), notes)
        finally:
            store.close()
        return {"mix": mix}

    @app.post("/v1/kervan/sound/played")
    def kervan_played(
        body: PlayIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        if preset_by_id(body.preset_id) is None and not body.preset_id.startswith("mix:"):
            raise HTTPException(404, "unknown preset")
        _home, store = _open(principal)
        try:
            first = store.mark_played(body.preset_id)
            emek = store.award("sound") if first else store.emek()
        finally:
            store.close()
        return {"first": first, "emek": emek}

    @app.get("/v1/kervan/emek")
    def kervan_emek(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            return store.emek()
        finally:
            store.close()

    @app.get("/v1/kervan/watch")
    def kervan_watch(principal: SessionPrincipal = Depends(current)) -> dict[str, Any]:
        _home, store = _open(principal)
        try:
            counts = store.watch_counts()
            emek = store.emek()
        finally:
            store.close()
        mantra_tr, mantra_en = _MANTRAS[time.gmtime().tm_yday % len(_MANTRAS)]
        suggestions_tr: list[str] = []
        suggestions_en: list[str] = []
        if counts["open_oaths"]:
            suggestions_tr.append("Açık bir yemini bir adım ilerlet.")
            suggestions_en.append("Advance one open oath a step.")
        if counts["sealed_capsules"] == 0:
            suggestions_tr.append("Yarına bir zaman kapsülü mühürle.")
            suggestions_en.append("Seal a time capsule for tomorrow.")
        if emek["streak_days"] == 0:
            suggestions_tr.append("Bugün köy çanını çal; seri başlasın.")
            suggestions_en.append("Ring the village bell today so a streak can start.")
        if counts["stars"] == 0:
            suggestions_tr.append("Göğü yak — İmece takımyıldızı bir nefeste kurulur.")
            suggestions_en.append("Light the sky — the İmece constellation is one breath.")
        if not suggestions_tr:
            suggestions_tr.append("Defter duruyor. Nöbet, beklemektir de.")
            suggestions_en.append("The ledger is quiet. A watch is also waiting.")
        return {
            "mantra_tr": mantra_tr,
            "mantra_en": mantra_en,
            "shift_minutes": 25,
            **counts,
            "streak_days": emek["streak_days"],
            "points": emek["points"],
            "rank_tr": emek["rank_tr"],
            "rank_en": emek["rank_en"],
            "suggestions_tr": suggestions_tr,
            "suggestions_en": suggestions_en,
        }

    @app.post("/v1/kervan/watch")
    def kervan_kept(
        body: WatchIn, principal: SessionPrincipal = Depends(current)
    ) -> dict[str, Any]:
        note = body.note.strip() or "Nöbet tutuldu."
        _home, store = _open(principal)
        try:
            watch = store.log_watch(note)
            emek = store.award("watch")
        finally:
            store.close()
        return {"watch": watch, "emek": emek}
