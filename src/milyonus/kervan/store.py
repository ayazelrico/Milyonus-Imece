"""Tenant-local Kervan ledger. SQLite is created on first open; nothing is dropped.

Capsules are sealed with a per-tenant HMAC key so a casual listing does not show
the body before ``unlock_at``. Fading a star keeps the row.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from milyonus.kervan.emek import DAILY_ONCE, POINTS, summarize_emek
from milyonus.kervan.sky import cluster_ids

_SCHEMA = """
CREATE TABLE IF NOT EXISTS oaths (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    witness TEXT NOT NULL DEFAULT '',
    progress INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS capsules (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    ciphertext TEXT NOT NULL,
    mac TEXT NOT NULL,
    unlock_at REAL NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS whispers (
    id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    handle TEXT NOT NULL,
    chorus INTEGER NOT NULL DEFAULT 0,
    upvotes INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS stars (
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    x REAL NOT NULL,
    y REAL NOT NULL,
    kind TEXT NOT NULL,
    faded INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS bonds (
    id TEXT PRIMARY KEY,
    a TEXT NOT NULL,
    b TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS skill_stars (
    name TEXT PRIMARY KEY,
    starred INTEGER NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS loadouts (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    skills TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS recipes (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    payload TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS watches (
    id TEXT PRIMARY KEY,
    note TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS emek (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    points INTEGER NOT NULL,
    day TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sound_mixes (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tempo INTEGER NOT NULL,
    mood TEXT NOT NULL,
    notes TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sound_plays (
    preset_id TEXT PRIMARY KEY,
    created_at REAL NOT NULL
);
"""


def _day(now: float) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now))


def _new_id() -> str:
    return uuid.uuid4().hex


class KervanStore:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # --- emek -----------------------------------------------------------

    def award(self, action: str, *, now: float | None = None) -> dict[str, Any]:
        points = POINTS[action]
        moment = time.time() if now is None else now
        day = _day(moment)
        with self._lock:
            if action in DAILY_ONCE:
                existing = self._conn.execute(
                    "SELECT 1 FROM emek WHERE action = ? AND day = ?",
                    (action, day),
                ).fetchone()
                if existing is not None:
                    summary = self._summary_unlocked(moment)
                    summary["awarded"] = 0
                    return summary
            self._conn.execute(
                "INSERT INTO emek (action, points, day, created_at) VALUES (?, ?, ?, ?)",
                (action, points, day, moment),
            )
            self._conn.commit()
            summary = self._summary_unlocked(moment)
        summary["awarded"] = points
        return summary

    def emek(self, *, now: float | None = None) -> dict[str, Any]:
        moment = time.time() if now is None else now
        with self._lock:
            return self._summary_unlocked(moment)

    def _summary_unlocked(self, now: float) -> dict[str, Any]:
        row = self._conn.execute("SELECT COALESCE(SUM(points), 0) AS pts FROM emek").fetchone()
        actions = {
            str(item["action"])
            for item in self._conn.execute("SELECT DISTINCT action FROM emek").fetchall()
        }
        days = [
            str(item["day"])
            for item in self._conn.execute("SELECT DISTINCT day FROM emek").fetchall()
        ]
        recent_rows = self._conn.execute(
            "SELECT action, points, created_at FROM emek ORDER BY id DESC LIMIT 8"
        ).fetchall()
        recent = [
            {
                "action": str(item["action"]),
                "points": int(item["points"]),
                "at": float(item["created_at"]),
            }
            for item in recent_rows
        ]
        summary = summarize_emek(
            points=int(row["pts"]),
            actions=actions,
            days=days,
            today=_day(now),
            recent=recent,
        )
        summary["awarded"] = 0
        return summary

    # --- oaths ----------------------------------------------------------

    def create_oath(self, title: str, body: str, witness: str) -> dict[str, Any]:
        oath_id = _new_id()
        moment = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO oaths (id, title, body, witness, progress, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, 0, ?, ?)",
                (oath_id, title, body, witness, moment, moment),
            )
            self._conn.commit()
        return self._oath_row(oath_id)

    def list_oaths(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM oaths ORDER BY updated_at DESC").fetchall()
        return [_oath_dict(row) for row in rows]

    def advance_oath(self, oath_id: str, progress: int, witness: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM oaths WHERE id = ?", (oath_id,)).fetchone()
            if row is None:
                return None
            previous = int(row["progress"])
            nxt = max(previous, min(100, progress))
            witness_text = witness.strip() or str(row["witness"])
            self._conn.execute(
                "UPDATE oaths SET progress = ?, witness = ?, updated_at = ? WHERE id = ?",
                (nxt, witness_text, time.time(), oath_id),
            )
            self._conn.commit()
            updated = self._conn.execute("SELECT * FROM oaths WHERE id = ?", (oath_id,)).fetchone()
        assert updated is not None
        payload = _oath_dict(updated)
        payload["raised"] = nxt > previous
        return payload

    def _oath_row(self, oath_id: str) -> dict[str, Any]:
        with self._lock:
            row = self._conn.execute("SELECT * FROM oaths WHERE id = ?", (oath_id,)).fetchone()
        assert row is not None
        return _oath_dict(row)

    # --- capsules -------------------------------------------------------

    def seal_capsule(self, title: str, body: str, unlock_at: float, key: bytes) -> dict[str, Any]:
        capsule_id = _new_id()
        ciphertext, mac = _seal(key, capsule_id, body)
        moment = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO capsules (id, title, ciphertext, mac, unlock_at, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (capsule_id, title, ciphertext, mac, unlock_at, moment),
            )
            self._conn.commit()
        return self._capsule_public(capsule_id, key, moment)

    def list_capsules(self, key: bytes, *, now: float | None = None) -> list[dict[str, Any]]:
        moment = time.time() if now is None else now
        with self._lock:
            rows = self._conn.execute("SELECT * FROM capsules ORDER BY unlock_at ASC").fetchall()
        return [_capsule_dict(row, key, moment) for row in rows]

    def _capsule_public(self, capsule_id: str, key: bytes, now: float) -> dict[str, Any]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM capsules WHERE id = ?", (capsule_id,)
            ).fetchone()
        assert row is not None
        return _capsule_dict(row, key, now)

    # --- whispers -------------------------------------------------------

    def add_whisper(self, text: str, *, chorus: bool, handle: str | None = None) -> dict[str, Any]:
        whisper_id = _new_id()
        moment = time.time()
        epithet = handle or _epithet()
        with self._lock:
            self._conn.execute(
                "INSERT INTO whispers (id, text, handle, chorus, upvotes, created_at) "
                "VALUES (?, ?, ?, ?, 0, ?)",
                (whisper_id, text, epithet, 1 if chorus else 0, moment),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM whispers WHERE id = ?", (whisper_id,)
            ).fetchone()
        assert row is not None
        return _whisper_dict(row)

    def list_whispers(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM whispers ORDER BY upvotes DESC, created_at DESC"
            ).fetchall()
        return [_whisper_dict(row) for row in rows]

    def upvote(self, whisper_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM whispers WHERE id = ?", (whisper_id,)
            ).fetchone()
            if row is None:
                return None
            self._conn.execute(
                "UPDATE whispers SET upvotes = upvotes + 1 WHERE id = ?",
                (whisper_id,),
            )
            self._conn.commit()
            updated = self._conn.execute(
                "SELECT * FROM whispers WHERE id = ?", (whisper_id,)
            ).fetchone()
        assert updated is not None
        return _whisper_dict(updated)

    def has_chorus(self) -> bool:
        with self._lock:
            row = self._conn.execute("SELECT 1 FROM whispers WHERE chorus = 1 LIMIT 1").fetchone()
        return row is not None

    # --- constellation --------------------------------------------------

    def add_star(self, label: str, x: float, y: float, kind: str) -> dict[str, Any]:
        star_id = _new_id()
        moment = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO stars (id, label, x, y, kind, faded, created_at) VALUES (?, ?, ?, ?, ?, 0, ?)",
                (star_id, label, x, y, kind, moment),
            )
            self._conn.commit()
        return {"id": star_id, "label": label, "x": x, "y": y, "kind": kind, "faded": False}

    def find_star_by_label(self, label: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM stars WHERE label = ? AND faded = 0 ORDER BY created_at ASC LIMIT 1",
                (label,),
            ).fetchone()
        return None if row is None else _star_dict(row)

    def fade_star(self, star_id: str) -> bool:
        with self._lock:
            cur = self._conn.execute(
                "UPDATE stars SET faded = 1 WHERE id = ? AND faded = 0", (star_id,)
            )
            self._conn.commit()
            return cur.rowcount > 0

    def add_bond(self, a: str, b: str, label: str) -> dict[str, Any] | None:
        with self._lock:
            left = self._conn.execute(
                "SELECT id FROM stars WHERE id = ? AND faded = 0", (a,)
            ).fetchone()
            right = self._conn.execute(
                "SELECT id FROM stars WHERE id = ? AND faded = 0", (b,)
            ).fetchone()
            if left is None or right is None or a == b:
                return None
            existing = self._conn.execute(
                "SELECT * FROM bonds WHERE (a = ? AND b = ?) OR (a = ? AND b = ?)",
                (a, b, b, a),
            ).fetchone()
            if existing is not None:
                return _bond_dict(existing)
            bond_id = _new_id()
            moment = time.time()
            self._conn.execute(
                "INSERT INTO bonds (id, a, b, label, created_at) VALUES (?, ?, ?, ?, ?)",
                (bond_id, a, b, label, moment),
            )
            self._conn.commit()
            row = self._conn.execute("SELECT * FROM bonds WHERE id = ?", (bond_id,)).fetchone()
        assert row is not None
        return _bond_dict(row)

    def graph(self) -> dict[str, Any]:
        with self._lock:
            star_rows = self._conn.execute(
                "SELECT * FROM stars WHERE faded = 0 ORDER BY created_at ASC"
            ).fetchall()
            bond_rows = self._conn.execute("SELECT * FROM bonds ORDER BY created_at ASC").fetchall()
        stars = [_star_dict(row) for row in star_rows]
        known = {star["id"] for star in stars}
        bonds = [
            _bond_dict(row)
            for row in bond_rows
            if str(row["a"]) in known and str(row["b"]) in known
        ]
        clusters = cluster_ids(
            [star["id"] for star in stars], [(bond["a"], bond["b"]) for bond in bonds]
        )
        return {
            "stars": stars,
            "bonds": bonds,
            "clusters": clusters,
            "cluster_count": len(clusters),
        }

    # --- bazaar shelves -------------------------------------------------

    def starred_names(self) -> set[str]:
        with self._lock:
            rows = self._conn.execute("SELECT name FROM skill_stars WHERE starred = 1").fetchall()
        return {str(row["name"]) for row in rows}

    def set_star(self, name: str, starred: bool) -> dict[str, Any]:
        with self._lock:
            self._conn.execute(
                "INSERT INTO skill_stars (name, starred, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(name) DO UPDATE SET starred = excluded.starred, updated_at = excluded.updated_at",
                (name, 1 if starred else 0, time.time()),
            )
            self._conn.commit()
        return {"name": name, "starred": starred}

    def save_loadout(self, name: str, skills: list[str]) -> dict[str, Any]:
        loadout_id = _new_id()
        payload = ",".join(skills)
        with self._lock:
            self._conn.execute(
                "INSERT INTO loadouts (id, name, skills, created_at) VALUES (?, ?, ?, ?)",
                (loadout_id, name, payload, time.time()),
            )
            self._conn.commit()
        return {"id": loadout_id, "name": name, "skills": skills}

    def list_loadouts(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM loadouts ORDER BY created_at DESC").fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            raw = str(row["skills"])
            skills = [part for part in raw.split(",") if part]
            out.append({"id": str(row["id"]), "name": str(row["name"]), "skills": skills})
        return out

    # --- recipes --------------------------------------------------------

    def save_recipe(self, title: str, payload: str) -> dict[str, str]:
        recipe_id = _new_id()
        with self._lock:
            self._conn.execute(
                "INSERT INTO recipes (id, title, payload, created_at) VALUES (?, ?, ?, ?)",
                (recipe_id, title, payload, time.time()),
            )
            self._conn.commit()
        return {"id": recipe_id, "title": title}

    def list_recipes(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, title, created_at FROM recipes ORDER BY created_at DESC"
            ).fetchall()
        return [
            {
                "id": str(row["id"]),
                "title": str(row["title"]),
                "created_at": float(row["created_at"]),
            }
            for row in rows
        ]

    def get_recipe(self, recipe_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        if row is None:
            return None
        return {
            "id": str(row["id"]),
            "title": str(row["title"]),
            "payload": str(row["payload"]),
            "created_at": float(row["created_at"]),
        }

    # --- night watch ----------------------------------------------------

    def log_watch(self, note: str) -> dict[str, Any]:
        watch_id = _new_id()
        moment = time.time()
        with self._lock:
            self._conn.execute(
                "INSERT INTO watches (id, note, created_at) VALUES (?, ?, ?)",
                (watch_id, note, moment),
            )
            self._conn.commit()
        return {"id": watch_id, "note": note, "created_at": moment}

    def watch_counts(self, *, now: float | None = None) -> dict[str, Any]:
        moment = time.time() if now is None else now
        soon = moment + 7 * 86400
        with self._lock:
            open_oaths = self._conn.execute(
                "SELECT COUNT(*) AS n FROM oaths WHERE progress < 100"
            ).fetchone()
            sealed = self._conn.execute(
                "SELECT COUNT(*) AS n FROM capsules WHERE unlock_at > ?",
                (moment,),
            ).fetchone()
            soon_rows = self._conn.execute(
                "SELECT id, title, unlock_at FROM capsules WHERE unlock_at > ? AND unlock_at <= ? "
                "ORDER BY unlock_at ASC",
                (moment, soon),
            ).fetchall()
            stars = self._conn.execute("SELECT COUNT(*) AS n FROM stars WHERE faded = 0").fetchone()
            starred = self._conn.execute(
                "SELECT COUNT(*) AS n FROM skill_stars WHERE starred = 1"
            ).fetchone()
            kept = self._conn.execute("SELECT COUNT(*) AS n FROM watches").fetchone()
            last = self._conn.execute(
                "SELECT created_at FROM watches ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        return {
            "open_oaths": int(open_oaths["n"]),
            "sealed_capsules": int(sealed["n"]),
            "unlocking_soon": [
                {
                    "id": str(row["id"]),
                    "title": str(row["title"]),
                    "remaining_s": max(0, int(float(row["unlock_at"]) - moment)),
                }
                for row in soon_rows
            ],
            "stars": int(stars["n"]),
            "starred_skills": int(starred["n"]),
            "kept_watches": int(kept["n"]),
            "last_watch_at": None if last is None else float(last["created_at"]),
        }

    # --- sound mixes ----------------------------------------------------

    def save_mix(self, name: str, tempo: int, mood: str, notes: list[float]) -> dict[str, Any]:
        mix_id = _new_id()
        payload = ",".join(str(note) for note in notes)
        with self._lock:
            self._conn.execute(
                "INSERT INTO sound_mixes (id, name, tempo, mood, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (mix_id, name, tempo, mood, payload, time.time()),
            )
            self._conn.commit()
        return {"id": mix_id, "name": name, "tempo": tempo, "mood": mood, "notes": notes}

    def list_mixes(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM sound_mixes ORDER BY created_at DESC"
            ).fetchall()
        out: list[dict[str, Any]] = []
        for row in rows:
            notes = [float(part) for part in str(row["notes"]).split(",") if part]
            out.append(
                {
                    "id": str(row["id"]),
                    "name": str(row["name"]),
                    "tempo": int(row["tempo"]),
                    "mood": str(row["mood"]),
                    "notes": notes,
                }
            )
        return out

    def mark_played(self, preset_id: str) -> bool:
        """Return True the first time a preset is heard."""
        with self._lock:
            existing = self._conn.execute(
                "SELECT 1 FROM sound_plays WHERE preset_id = ?",
                (preset_id,),
            ).fetchone()
            if existing is not None:
                return False
            self._conn.execute(
                "INSERT INTO sound_plays (preset_id, created_at) VALUES (?, ?)",
                (preset_id, time.time()),
            )
            self._conn.commit()
        return True


def load_seal_key(home: Path) -> bytes:
    """Per-tenant 32-byte key. Created once, mode 0600."""
    key_path = home / ".kervan_seal.key"
    if key_path.is_symlink():
        raise RuntimeError("kervan seal key path is a symlink")
    if key_path.is_file():
        data = key_path.read_bytes()
        if len(data) >= 32:
            return data[:32]
    home.mkdir(parents=True, exist_ok=True)
    secret = secrets.token_bytes(32)
    fd = os.open(str(key_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(secret)
    return secret


def _seal(key: bytes, capsule_id: str, body: str) -> tuple[str, str]:
    raw = body.encode("utf-8")
    stream = _keystream(key, capsule_id, len(raw))
    hidden = bytes(a ^ b for a, b in zip(raw, stream, strict=True))
    ciphertext = base64.b64encode(hidden).decode("ascii")
    mac = hmac.new(key, f"{capsule_id}:{ciphertext}".encode(), hashlib.sha256).hexdigest()
    return ciphertext, mac


def _open_seal(key: bytes, capsule_id: str, ciphertext: str, mac: str) -> str | None:
    expected = hmac.new(key, f"{capsule_id}:{ciphertext}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, mac):
        return None
    try:
        hidden = base64.b64decode(ciphertext.encode("ascii"), validate=True)
    except Exception:
        return None
    stream = _keystream(key, capsule_id, len(hidden))
    return bytes(a ^ b for a, b in zip(hidden, stream, strict=True)).decode("utf-8")


def _keystream(key: bytes, capsule_id: str, size: int) -> bytes:
    chunks: list[bytes] = []
    counter = 0
    while sum(len(chunk) for chunk in chunks) < size:
        chunks.append(hmac.new(key, f"{capsule_id}:{counter}".encode(), hashlib.sha256).digest())
        counter += 1
    return b"".join(chunks)[:size]


def _oath_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "title": str(row["title"]),
        "body": str(row["body"]),
        "witness": str(row["witness"]),
        "progress": int(row["progress"]),
        "created_at": float(row["created_at"]),
        "updated_at": float(row["updated_at"]),
    }


def _capsule_dict(row: sqlite3.Row, key: bytes, now: float) -> dict[str, Any]:
    unlock_at = float(row["unlock_at"])
    sealed = now < unlock_at
    body: str | None = None
    seal_ok = True
    if not sealed:
        body = _open_seal(key, str(row["id"]), str(row["ciphertext"]), str(row["mac"]))
        seal_ok = body is not None
    return {
        "id": str(row["id"]),
        "title": str(row["title"]),
        "created_at": float(row["created_at"]),
        "unlock_at": unlock_at,
        "sealed": sealed,
        "seal_ok": seal_ok,
        "body": body,
        "remaining_s": max(0, int(unlock_at - now)),
    }


def _whisper_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "text": str(row["text"]),
        "handle": str(row["handle"]),
        "chorus": bool(row["chorus"]),
        "upvotes": int(row["upvotes"]),
        "created_at": float(row["created_at"]),
    }


def _star_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "label": str(row["label"]),
        "x": float(row["x"]),
        "y": float(row["y"]),
        "kind": str(row["kind"]),
        "faded": bool(row["faded"]),
    }


def _bond_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "a": str(row["a"]),
        "b": str(row["b"]),
        "label": str(row["label"]),
    }


_EPITHETS = (
    "Gece Bekçisi",
    "Değirmenci",
    "Çoban",
    "Nalbant",
    "Dokumacı",
    "Fırıncı",
    "Yıldız Sayıcı",
    "Kapı Koruyucusu",
    "Kervan Yoldaşı",
    "Ocak Bekçisi",
)


def _epithet() -> str:
    return f"{secrets.choice(_EPITHETS)} #{secrets.token_hex(2)}"
