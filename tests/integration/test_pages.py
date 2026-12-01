"""Integration tests for the HTML pages and the static files they load."""

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


@pytest.mark.parametrize("path, form_id, script", [
    ("/register", "register-form", "/static/js/register.js"),
    ("/login", "login-form", "/static/js/login.js"),
])
def test_auth_pages_are_served(path, form_id, script):
    """Each page loads as HTML with its form and its script."""
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert f'id="{form_id}"' in response.text
    assert script in response.text


@pytest.mark.parametrize("path, content_type", [
    ("/static/css/auth.css", "text/css"),
    ("/static/js/auth.js", "javascript"),
    ("/static/js/register.js", "javascript"),
    ("/static/js/login.js", "javascript"),
])
def test_static_files_are_served(path, content_type):
    """The CSS and JavaScript files the pages need are reachable."""
    response = client.get(path)
    assert response.status_code == 200
    assert content_type in response.headers["content-type"]


def test_homepage_links_to_register_and_login():
    """The calculator page has links to both new pages."""
    response = client.get("/")
    assert 'href="/register"' in response.text
    assert 'href="/login"' in response.text


def test_pages_are_not_listed_in_the_api_docs():
    """The HTML pages are not API endpoints, so /docs leaves them out."""
    paths = client.get("/openapi.json").json()["paths"]
    assert "/register" not in paths
    assert "/login" not in paths
    assert "/users/register" in paths
    assert "/users/login" in paths