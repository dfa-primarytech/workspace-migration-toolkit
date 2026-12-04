"""Signing in asks only for non-sensitive permissions, unless macros are wanted.

Apps Script is a sensitive scope. Asking for it on every sign-in showed each new
school's staff Google's "hasn't verified this app" screen.
Only a person converting a workbook with macros asks for it.
"""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

from starlette.testclient import TestClient
from workspace_toolkit.auth import SCOPE, SCRIPT_SCOPE
from workspace_toolkit.web import create_app

from .test_web import configured


def scopes_asked(path: str) -> list[str]:
    settings = configured()
    client = TestClient(create_app(settings), base_url=settings.base_url)
    response = client.get(path, follow_redirects=False)
    return parse_qs(urlsplit(response.headers["location"]).query)["scope"][0].split()


def test_the_usual_sign_in_does_not_ask_for_apps_script():
    asked = scopes_asked("/auth/start")

    assert SCOPE in asked
    assert SCRIPT_SCOPE not in asked


def test_a_person_who_wants_macros_is_asked_for_apps_script_too():
    asked = scopes_asked("/auth/start?macros=1")

    assert SCOPE in asked and SCRIPT_SCOPE in asked


def test_the_page_offers_the_macros_sign_in():
    settings = configured()
    client = TestClient(create_app(settings), base_url=settings.base_url)

    assert "/auth/start?macros=1" in client.get("/").text
