import sqlite3
from pathlib import Path

from werkzeug.security import check_password_hash


def test_home_redirects_to_login(client):
    response = client.get("/")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_login_page_contains_form(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b'<form method="post">' in response.data
    assert b'name="email"' in response.data
    assert b'name="password"' in response.data


def test_signup_page_contains_form(client):
    response = client.get("/signup")

    assert response.status_code == 200
    assert b'<form method="post">' in response.data
    assert b'name="email"' in response.data
    assert b'name="password"' in response.data


def test_signup_creates_user_with_hashed_password(client):
    email = "alice@example.com"
    plaintext = "correct-password"

    response = client.post(
        "/signup",
        data={"email": email, "password": plaintext},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    with sqlite3.connect("users.db") as connection:
        stored_password = connection.execute(
            "SELECT password FROM users WHERE email=?", (email,)
        ).fetchone()[0]

    assert stored_password != plaintext
    assert check_password_hash(stored_password, plaintext)


def test_signup_rejects_duplicate_email(client):
    data = {"email": "alice@example.com", "password": "correct-password"}
    client.post("/signup", data=data)

    response = client.post("/signup", data=data)

    assert response.status_code == 200
    assert response.data == b"Email already registered."


def test_login_with_correct_credentials_sets_session(client, register_and_login):
    email, _ = register_and_login()

    with client.session_transaction() as session:
        assert session["email"] == email


def test_login_with_wrong_password_is_rejected(client, register_and_login):
    email, _ = register_and_login()

    response = client.post(
        "/login",
        data={"email": email, "password": "wrong-password"},
    )

    assert response.status_code == 200
    assert response.data == b"Invalid email or password."


def test_login_with_unknown_email_is_rejected(client):
    response = client.post(
        "/login",
        data={"email": "unknown@example.com", "password": "password"},
    )

    assert response.status_code == 200
    assert response.data == b"Invalid email or password."


def test_dashboard_redirects_unauthenticated_user_to_login(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_dashboard_shows_authenticated_email(client, register_and_login):
    email, _ = register_and_login()

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert email.encode() in response.data


def test_logout_clears_session_and_redirects_to_login(client, register_and_login):
    register_and_login()

    response = client.get("/logout")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    with client.session_transaction() as session:
        assert "email" not in session


def test_create_circular_redirects_unauthenticated_user_to_login(client):
    response = client.get("/create_circular")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_create_circular_page_contains_form(client, register_and_login):
    register_and_login()

    response = client.get("/create_circular")

    assert response.status_code == 200
    assert b'<form method="post">' in response.data
    assert b'name="title"' in response.data
    assert b'name="date"' in response.data
    assert b'name="content"' in response.data


def test_create_circular_returns_pdf_attachment(client, register_and_login):
    email, _ = register_and_login("alice@example.com")
    filename = "circular_alice.pdf"

    response = client.post(
        "/create_circular",
        data={
            "title": "Team Update",
            "date": "2024-01-15",
            "content": "The meeting is moved to Friday.",
        },
    )

    assert response.status_code == 200
    assert response.data.startswith(b"%PDF")
    assert response.headers["Content-Disposition"] == (
        f"attachment; filename={filename}"
    )
    assert email.split("@")[0] == "alice"
    assert Path("generated", filename).exists()


def test_init_db_is_idempotent_and_creates_users_table(app_module):
    app_module.init_db()
    app_module.init_db()

    with sqlite3.connect("users.db") as connection:
        table = connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name='users'"
        ).fetchone()

    assert table == ("users",)
