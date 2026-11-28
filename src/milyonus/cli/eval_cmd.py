"""`milyonus eval ...` — run the task-level evaluation suite (observability)."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from milyonus.brand import GLYPH, PALETTE

eval_app = typer.Typer(help="Task-level evaluation and observability.")
console = Console()


@eval_app.command("run")
def eval_run() -> None:
    """Run TaskBench through the real agent and report metrics.

    Requires a provider key (live tasks). Each task runs in an isolated
    workspace, is scored programmatically, and production metrics are aggregated.
    """
    import asyncio

    from milyonus.config.env import load_env
    from milyonus.config.loader import ConfigError, load_config
    from milyonus.evaluation.runner import run_task
    from milyonus.evaluation.tasks import TASKS
    from milyonus.observability.report import aggregate

    load_env()
    try:
        load_config()
    except ConfigError as exc:
        console.print(f"[{PALETTE['risk']}]Config error:[/] {exc}")
        raise typer.Exit(code=1) from exc

    console.print(
        f"[bold {PALETTE['cyan_400']}]{GLYPH} TaskBench[/] [dim]running {len(TASKS)} tasks…[/]\n"
    )

    async def _all():
        traces = []
        for t in TASKS:
            tr = await run_task(t)
            badge = f"[{PALETTE['ok']}]✓[/]" if tr.success else f"[{PALETTE['risk']}]✗[/]"
            console.print(
                f"  {badge} [bold]{t.id}[/] [dim]{tr.outcome}[/] · "
                f"{tr.total_tokens} tok · {tr.n_tool_calls} tools · {tr.duration_s:.1f}s"
            )
            traces.append(tr)
        return traces

    traces = asyncio.run(_all())
    rep = aggregate(traces)

    table = Table(title=f"{GLYPH} Evaluation Report", show_header=False)
    table.add_column("Metric", style=PALETTE["chrome_200"])
    table.add_column("Value", justify="right")
    table.add_row("Tasks", str(rep.n_tasks))
    table.add_row("  succeeded", f"[{PALETTE['ok']}]{rep.n_success}[/]")
    table.add_row("  failed", f"[{PALETTE['risk']}]{rep.n_fail}[/]")
    table.add_row("Success rate", f"[bold]{rep.success_rate:.1%}[/]")
    table.add_row("Tool calls", str(rep.tool_calls))
    table.add_row("  tool errors", str(rep.tool_errors))
    table.add_row("  redundant calls", str(rep.redundant_tool_calls))
    table.add_row("Token (in/out)", f"{rep.input_tokens} / {rep.output_tokens}")
    table.add_row("Wall-clock", f"{rep.minutes:.2f} min")
    table.add_row("Cost", f"${rep.usd:.4f}{' (est.)' if rep.usd_estimated else ''}")
    table.add_row("Human intervention", str(rep.human_interventions))
    console.print()
    console.print(table)


@eval_app.command("matrix")
def eval_matrix(
    prepare: bool = typer.Option(
        False, "--prepare", help="Write a plan only. success_rate stays null."
    ),
    run: bool = typer.Option(False, "--run", help="Call models when a provider key is set."),
    tasks: int = typer.Option(3, "--tasks", min=1, max=50),
    repeats: int = typer.Option(2, "--repeats", min=1, max=20),
    agents: int = typer.Option(17, "--agents", min=17, max=120),
    max_tokens: int = typer.Option(200_000, "--max-tokens", min=10_000),
    out: str = typer.Option("docs/experiments/live-matrix", "--out"),
) -> None:
    """PLAN-5X matrix. Does not invent success rates when no provider key is set."""
    from pathlib import Path

    from milyonus.evaluation.live_matrix import execute_matrix, prepare_plan

    if prepare == run:
        console.print("Pass exactly one of --prepare or --run.")
        raise typer.Exit(code=1)
    dest = Path(out)
    if prepare:
        plan = prepare_plan(tasks=tasks, repeats=repeats, out_dir=dest)
        console.print(
            f"Plan written to {dest / 'plan.json'} · success_rate={plan['success_rate']} · not a measurement"
        )
        return
    summary = execute_matrix(
        tasks=tasks, repeats=repeats, out_dir=dest, agents=agents, max_tokens=max_tokens
    )
    if not summary.get("executed"):
        console.print(
            "No provider credential (OPENROUTER_API_KEY, ANTHROPIC_API_KEY, or "
            "OPENAI_API_KEY). Wrote a plan only. No success rate was recorded."
        )
        raise typer.Exit(code=2)
    console.print(
        f"Measured runs={summary['runs']} accepted={summary['accepted']} "
        f"success_rate={summary['success_rate']}"
    )


@eval_app.command("tasks")
def eval_tasks() -> None:
    """List evaluation tasks (without running)."""
    from milyonus.evaluation.tasks import TASKS

    for t in TASKS:
        console.print(f"[{PALETTE['cyan_400']}]{t.category}[/] · [bold]{t.id}[/]: {t.prompt}")
