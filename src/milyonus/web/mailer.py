"""TLS-protected SMTP login delivery."""

import os
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import quote, urlencode


def login_link(token: str) -> str:
    """HTTPS link. The token sits in the fragment unless the legacy flag is on.

    Fragments are not sent to the server, proxies, or access logs. Set
    ``MILYONUS_WEB_LEGACY_QUERY_TOKEN=1`` to keep the old ``?login_token=`` query.
    """
    url = os.environ["MILYONUS_WEB_PUBLIC_URL"].rstrip("/")
    if not url.startswith("https://"):
        raise ValueError("public login URL must use HTTPS")
    if os.environ.get("MILYONUS_WEB_LEGACY_QUERY_TOKEN") == "1":
        return f"{url}/?{urlencode({'login_token': token})}"
    return f"{url}/#login_token={quote(token, safe='')}"


def send_login(email: str, token: str) -> None:
    message = EmailMessage()
    message["From"] = os.environ["MILYONUS_SMTP_FROM"]
    message["To"] = email
    message["Subject"] = "Milyonus sign in"
    message.set_content(f"Sign in (expires in one hour): {login_link(token)}")
    with smtplib.SMTP(
        os.environ["MILYONUS_SMTP_HOST"],
        int(os.environ.get("MILYONUS_SMTP_PORT", "587")),
        timeout=15,
    ) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if os.environ.get("MILYONUS_SMTP_USER"):
            smtp.login(os.environ["MILYONUS_SMTP_USER"], os.environ["MILYONUS_SMTP_PASSWORD"])
        smtp.send_message(message)


def send_test_message(email: str) -> None:
    """SMTP probe. Does not mint a login token. Requires the same SMTP env as send_login."""
    message = EmailMessage()
    message["From"] = os.environ["MILYONUS_SMTP_FROM"]
    message["To"] = email
    message["Subject"] = "Milyonus delivery test"
    message.set_content(
        "This is a Milyonus SMTP delivery test. It is not a sign-in link and carries no token."
    )
    with smtplib.SMTP(
        os.environ["MILYONUS_SMTP_HOST"],
        int(os.environ.get("MILYONUS_SMTP_PORT", "587")),
        timeout=15,
    ) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if os.environ.get("MILYONUS_SMTP_USER"):
            smtp.login(os.environ["MILYONUS_SMTP_USER"], os.environ["MILYONUS_SMTP_PASSWORD"])
        smtp.send_message(message)
