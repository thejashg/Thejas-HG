from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def flask_app(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    import app as app_module

    app_module.app.template_folder = str(REPO_ROOT)
    app_module.app.root_path = str(tmp_path)
    app_module.app.config.update(TESTING=True)
    app_module.init_db()
    return app_module.app


@pytest.fixture
def app_module(flask_app):
    import app

    return app


@pytest.fixture
def client(flask_app):
    return flask_app.test_client()


@pytest.fixture
def register_and_login(client):
    def _register_and_login(email="alice@example.com", password="correct-password"):
        signup_response = client.post(
            "/signup",
            data={"email": email, "password": password},
        )
        assert signup_response.status_code == 302
        assert signup_response.headers["Location"].endswith("/login")

        login_response = client.post(
            "/login",
            data={"email": email, "password": password},
        )
        assert login_response.status_code == 302
        assert login_response.headers["Location"].endswith("/dashboard")
        return email, password

    return _register_and_login
