"""`milyonus web` — run the browser surface API."""

from __future__ import annotations

from pathlib import Path

import typer

web_app = typer.Typer(help="Browser surface (FastAPI + SSE). Requires the web extra.")


@web_app.command("start")
def web_start(
    host: str = typer.Option("127.0.0.1", help="Bind host"),
    port: int = typer.Option(8787, help="Bind port"),
    data: str = typer.Option("", help="Web data root (tenants under t/)"),
    static_dir: str = typer.Option(
        "", help="Directory containing built SPA assets (defaults to ./web/dist if present)"
    ),
    reload: bool = typer.Option(False, help="Dev auto-reload"),
) -> None:
    """Start the web API (surface #7), optionally serving the built React SPA."""
    from milyonus.web import require_web

    require_web()
    import uvicorn

    from milyonus.web.app import create_app

    resolved_static: Path | None = None
    if static_dir:
        resolved_static = Path(static_dir)
    else:
        for candidate in (Path.cwd() / "web" / "dist", Path(__file__).parents[3] / "web" / "dist"):
            if (candidate / "index.html").is_file():
                resolved_static = candidate
                break

    app = create_app(
        data_root=Path(data) if data else None,
        static_dir=resolved_static,
    )
    uvicorn.run(app, host=host, port=port, reload=reload)


@web_app.command("mail-test")
def mail_test(
    to: str = typer.Option(..., "--to", help="Mailbox that should receive the probe"),
) -> None:
    """Send one SMTP probe. No login token is created.

    Real delivery cannot be confirmed here without SMTP credentials. The command
    uses MILYONUS_SMTP_HOST, MILYONUS_SMTP_PORT, MILYONUS_SMTP_FROM, and optional
    MILYONUS_SMTP_USER / MILYONUS_SMTP_PASSWORD. Exit 1 when those are missing or
    the server rejects the message.
    """
    import os

    from milyonus.web.mailer import send_test_message

    required = ("MILYONUS_SMTP_HOST", "MILYONUS_SMTP_FROM")
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        typer.echo(
            "SMTP is not configured ("
            + ", ".join(missing)
            + "). No message was sent. This is not a failed delivery; credentials are absent."
        )
        raise typer.Exit(code=2)
    try:
        send_test_message(to)
    except Exception as exc:
        typer.echo(f"SMTP probe failed: {type(exc).__name__}: {exc}")
        raise typer.Exit(code=1) from exc
    typer.echo(f"SMTP accepted a delivery test for {to}. Confirm the mailbox to be sure.")
