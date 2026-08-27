import sqlite3
import runpy
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def run_userdb(tmp_path):
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "userdb.py")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )


def assert_users_schema(database_path):
    with sqlite3.connect(database_path) as connection:
        columns = {
            row[1]: {"not_null": row[3], "primary_key": row[5]}
            for row in connection.execute("PRAGMA table_info(users)")
        }
        unique_indexes = connection.execute("PRAGMA index_list(users)").fetchall()
        sqlite_sequence = connection.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name='sqlite_sequence'"
        ).fetchone()

    assert columns == {
        "id": {"not_null": 0, "primary_key": 1},
        "email": {"not_null": 1, "primary_key": 0},
        "password": {"not_null": 1, "primary_key": 0},
    }
    assert any(index[2] for index in unique_indexes)
    assert sqlite_sequence == ("sqlite_sequence",)


def test_userdb_creates_schema_in_subprocess(tmp_path):
    result = run_userdb(tmp_path)

    assert result.returncode == 0
    assert (
        "User database (users.db) created successfully with 'users' table."
        in result.stdout
    )
    database_path = tmp_path / "users.db"
    assert database_path.exists()
    assert_users_schema(database_path)


def test_userdb_is_idempotent(tmp_path):
    first_result = run_userdb(tmp_path)
    second_result = run_userdb(tmp_path)

    assert first_result.returncode == 0
    assert second_result.returncode == 0
    assert (
        "User database (users.db) created successfully with 'users' table."
        in second_result.stdout
    )
    assert_users_schema(tmp_path / "users.db")


def test_userdb_module_execution_is_covered(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    runpy.run_path(str(REPO_ROOT / "userdb.py"), run_name="__main__")

    assert (
        "User database (users.db) created successfully with 'users' table."
        in capsys.readouterr().out
    )
    assert_users_schema(tmp_path / "users.db")
