"""`milyonus kervan` — the thirteen companions, from the terminal."""

from __future__ import annotations

import json
import time

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.table import Table

from milyonus.brand import GLYPH
from milyonus.config.paths import data_root
from milyonus.kervan.bazaar import skill_catalog
from milyonus.kervan.council import compile_recipe, gate_oracle, stage_duel, weigh_claim
from milyonus.kervan.pulse import village_pulse
from milyonus.kervan.store import KervanStore

kervan_app = typer.Typer(help="Kervan — thirteen companions that travel with the imece.")
console = Console()


def _store() -> KervanStore:
    root = data_root() / "kervan"
    return KervanStore(root / "kervan.sqlite")


@kervan_app.command("pulse")
def pulse(agents: int = typer.Option(120, "-n", "--agents", min=17, max=100_000)) -> None:
    """Show how an imece of N agents sits in the village. Rings the bell in the ledger."""
    report = village_pulse(agents)
    store = _store()
    try:
        emek = store.award("pulse")
    finally:
        store.close()
    table = Table(title=f"{GLYPH} Köy Nabzı · {agents} ajan · {report['heat_tr']}")
    table.add_column("Blok")
    table.add_column("N", justify="right")
    table.add_column("Tür")
    for row in report["blocks"]:
        if row["count"] <= 0:
            continue
        table.add_row(row["label"], str(row["count"]), row["kind"])
    console.print(table)
    console.print(report["chronicle_tr"])
    console.print(f"Emek +{emek['awarded']} · {emek['rank_tr']} ({emek['points']})")


@kervan_app.command("truth")
def truth(claim: str = typer.Argument(..., help="The claim the circle should weigh")) -> None:
    """Weigh a claim with five local voices. No model key required."""
    report = weigh_claim(claim)
    store = _store()
    try:
        store.award("truth")
    finally:
        store.close()
    console.print(f"[bold]{report['verdict_tr']}[/bold] · güven {report['confidence']}")
    for voice in report["voices"]:
        console.print(f"  {voice['name_tr']}: {voice['line_tr']}")
    for missing in report["missing_tr"]:
        console.print(f"  eksik — {missing}")


@kervan_app.command("oracle")
def oracle(task: str = typer.Argument(..., help="The job to freeze at the three gates")) -> None:
    """Ask Kapı Kahini to freeze criteria, tests, and a blind checklist."""
    report = gate_oracle(task)
    store = _store()
    try:
        store.award("oracle")
    finally:
        store.close()
    console.print(f"Mercek: {', '.join(report['lenses'])}")
    console.print("[bold]Kapı 1 — dondurulmuş ölçüt[/bold]")
    for line in report["kapi1"]["frozen_tr"]:
        console.print(f"  • {line}")
    console.print("[bold]Kapı 2 — test[/bold]")
    for line in report["kapi2"]["tests_tr"]:
        console.print(f"  • {line}")
    console.print("[bold]Kapı 3 — kör liste[/bold]")
    for line in report["kapi3"]["checklist_tr"]:
        console.print(f"  • {line}")


@kervan_app.command("duel")
def duel(task: str = typer.Argument(..., help="The task Usta and Şüphe will argue")) -> None:
    """Stage a builder/critic duet. Risky tasks draw a veto."""
    report = stage_duel(task)
    store = _store()
    try:
        store.award("duel")
    finally:
        store.close()
    for line in report["lines"]:
        console.print(f"[bold]{line['speaker']}[/bold]  {line['text_tr']}")
    console.print(f"Hüküm: {report['verdict_tr']}")


@kervan_app.command("recipe")
def recipe(
    task: str = typer.Argument(..., help="The job to turn into a run recipe"),
    agents: int = typer.Option(120, "-n", "--agents", min=17, max=100_000),
) -> None:
    """Compile a shareable imece recipe and keep it in the local ledger."""
    report = compile_recipe(task, agents)
    store = _store()
    try:
        saved = store.save_recipe(report["title"], json.dumps(report, ensure_ascii=False))
        store.award("recipe")
    finally:
        store.close()
    console.print(Markdown(report["markdown_tr"]))
    console.print(f"Saklandı: {saved['id']}")


@kervan_app.command("bazaar")
def bazaar() -> None:
    """List the skill bazaar. Starred shelves come first."""
    store = _store()
    try:
        starred = store.starred_names()
    finally:
        store.close()
    rows = skill_catalog(data_root() / "skills", starred)
    table = Table(title=f"{GLYPH} Beceri Çarşısı")
    table.add_column("")
    table.add_column("Beceri")
    table.add_column("Raf")
    table.add_column("Ne işe yarar")
    for row in rows:
        table.add_row(
            "★" if row["starred"] else "·", row["name"], row["origin"], row["description"][:72]
        )
    console.print(table)
    console.print(f"{len(rows)} raf")


@kervan_app.command("emek")
def emek() -> None:
    """Show labor points, rank, badges, and streak."""
    store = _store()
    try:
        summary = store.emek()
    finally:
        store.close()
    console.print(
        f"{summary['rank_tr']} · {summary['points']} emek · seri {summary['streak_days']} gün"
    )
    if summary["badges"]:
        console.print("Rozet: " + ", ".join(badge["name_tr"] for badge in summary["badges"]))
    else:
        console.print("Henüz rozet yok — bir yol arkadaşına uğra.")


@kervan_app.command("oath")
def oath(
    title: str = typer.Option(..., "--title"),
    body: str = typer.Option(..., "--body"),
    witness: str = typer.Option("", "--witness"),
) -> None:
    """Cut an oath into the local board."""
    store = _store()
    try:
        made = store.create_oath(title, body, witness)
        summary = store.award("oath")
    finally:
        store.close()
    console.print(f"Yemin {made['id'][:8]} · {made['title']} · emek +{summary['awarded']}")


@kervan_app.command("capsule")
def capsule(
    title: str = typer.Option(..., "--title"),
    body: str = typer.Option(..., "--body"),
    hours: float = typer.Option(24, "--hours", min=0.01, max=24 * 365),
) -> None:
    """Seal a note that the ledger will not open before it is due."""
    from milyonus.kervan.store import load_seal_key

    unlock_at = time.time() + hours * 3600
    root = data_root() / "kervan"
    store = _store()
    try:
        key = load_seal_key(root)
        made = store.seal_capsule(title, body, unlock_at, key)
        store.award("capsule")
    finally:
        store.close()
    console.print(f"Mühür {made['id'][:8]} · {made['title']} · {int(hours)} saat sonra açılır")
