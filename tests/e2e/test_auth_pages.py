"""End-to-end tests for the register and login pages, driven through a real browser."""

import uuid

import pytest
import requests
from playwright.sync_api import expect

BASE_URL = "http://localhost:8000"
PASSWORD = "supersecret123"

# Every test in this file is an end-to-end test.
pytestmark = pytest.mark.e2e


def new_user():
    """Return a username and email that no earlier test run has used."""
    suffix = uuid.uuid4().hex[:8]
    return f"user_{suffix}", f"user_{suffix}@example.com"


def register_through_api(username, email, password=PASSWORD):
    """Create an account directly, for tests that start on the login page."""
    response = requests.post(f"{BASE_URL}/users/register", json={
        "username": username, "email": email, "password": password,
    })
    assert response.status_code == 201


def fill_registration(page, username, email, password, confirm=None):
    """Open the register page and type into every field."""
    page.goto(f"{BASE_URL}/register")
    page.get_by_label("Username").fill(username)
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_label("Confirm password").fill(password if confirm is None else confirm)


def log_in(page, email, password):
    """Open the login page, type the credentials, and submit."""
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Log in").click()


def saved_token(page):
    """Return the JWT the page saved in localStorage, or None."""
    return page.evaluate("() => localStorage.getItem('access_token')")


# ---------- Positive tests ----------

def test_register_with_valid_data_shows_success(page, fastapi_server):
    """A valid registration gets 201 from the server and a success message."""
    username, email = new_user()
    fill_registration(page, username, email, PASSWORD)

    with page.expect_response("**/users/register") as response_info:
        page.get_by_role("button", name="Create account").click()

    assert response_info.value.status == 201
    message = page.locator("#message")
    expect(message).to_have_text(f"Account created for {email}. You can now log in.")
    expect(message).to_have_class("message success")


def test_login_with_correct_credentials_stores_token(page, fastapi_server):
    """A correct login saves a JWT in localStorage and shows who is logged in."""
    username, email = new_user()
    register_through_api(username, email)

    log_in(page, email, PASSWORD)

    expect(page.locator("#welcome")).to_have_text(f"Logged in as {username} ({email}).")
    token = saved_token(page)
    assert token is not None
    assert token.count(".") == 2  # a JWT is header.payload.signature

    # The saved token works on a protected route outside the browser too.
    me = requests.get(f"{BASE_URL}/users/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["email"] == email


def test_saved_token_keeps_the_user_logged_in_after_reload(page, fastapi_server):
    """On page load, the saved token is sent to /users/me to restore the session."""
    username, email = new_user()
    register_through_api(username, email)
    log_in(page, email, PASSWORD)
    expect(page.locator("#welcome")).to_be_visible()

    page.reload()

    expect(page.locator("#welcome")).to_have_text(f"Logged in as {username} ({email}).")


def test_logout_clears_the_token(page, fastapi_server):
    """Logging out removes the JWT and shows the login form again."""
    username, email = new_user()
    register_through_api(username, email)
    log_in(page, email, PASSWORD)
    expect(page.locator("#welcome")).to_be_visible()

    page.get_by_role("button", name="Log out").click()

    expect(page.get_by_role("button", name="Log in")).to_be_visible()
    expect(page.locator("#message")).to_have_text("You have logged out.")
    assert saved_token(page) is None


# ---------- Negative tests ----------

def test_register_with_short_password_shows_error(page, fastapi_server):
    """The browser catches a short password and never sends the form."""
    username, email = new_user()
    fill_registration(page, username, email, "short")
    sent = []
    page.on("request", lambda request: sent.append(request.url) if "/users/register" in request.url else None)

    page.get_by_role("button", name="Create account").click()

    message = page.locator("#message")
    expect(message).to_have_text("Password must be at least 8 characters.")
    expect(message).to_have_class("message error")
    expect(page.get_by_label("Password", exact=True)).to_have_attribute("aria-invalid", "true")
    assert sent == []  # blocked in the browser, so nothing reached the server


def test_register_with_invalid_email_shows_error(page, fastapi_server):
    """An email without @ or a domain is rejected before sending."""
    username, _ = new_user()
    fill_registration(page, username, "not-an-email", PASSWORD)

    page.get_by_role("button", name="Create account").click()

    expect(page.locator("#message")).to_have_text("Enter a valid email address.")
    expect(page.get_by_label("Email")).to_have_attribute("aria-invalid", "true")


def test_register_with_mismatched_passwords_shows_error(page, fastapi_server):
    """The two password fields must match."""
    username, email = new_user()
    fill_registration(page, username, email, PASSWORD, confirm="different123")

    page.get_by_role("button", name="Create account").click()

    expect(page.locator("#message")).to_have_text("Passwords do not match.")


def test_register_with_taken_email_shows_server_error(page, fastapi_server):
    """The server rejects a duplicate email with 400, and the page shows its message."""
    username, email = new_user()
    register_through_api(username, email)
    other_username, _ = new_user()
    fill_registration(page, other_username, email, PASSWORD)

    with page.expect_response("**/users/register") as response_info:
        page.get_by_role("button", name="Create account").click()

    assert response_info.value.status == 400
    expect(page.locator("#message")).to_have_text("Username or email already registered.")


def test_login_with_wrong_password_shows_invalid_credentials(page, fastapi_server):
    """A wrong password gets 401 from the server and an error message on the page."""
    username, email = new_user()
    register_through_api(username, email)

    with page.expect_response("**/users/login") as response_info:
        log_in(page, email, "wrongpassword")

    assert response_info.value.status == 401
    message = page.locator("#message")
    expect(message).to_have_text("Invalid email or password.")
    expect(message).to_have_class("message error")
    assert saved_token(page) is None


def test_login_with_unknown_email_shows_the_same_message(page, fastapi_server):
    """An email with no account gets the same 401 message as a wrong password."""
    _, email = new_user()

    with page.expect_response("**/users/login") as response_info:
        log_in(page, email, PASSWORD)

    assert response_info.value.status == 401
    expect(page.locator("#message")).to_have_text("Invalid email or password.")
    assert saved_token(page) is None