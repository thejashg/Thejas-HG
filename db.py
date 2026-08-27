import sqlite3
from contextlib import contextmanager

from werkzeug.security import check_password_hash, generate_password_hash

DATABASE = 'users.db'


@contextmanager
def get_cursor(commit=False):
    """Yield a cursor, committing on success and always closing the connection."""
    conn = sqlite3.connect(DATABASE)
    try:
        yield conn.cursor()
        if commit:
            conn.commit()
    finally:
        conn.close()


def init_db():
    with get_cursor(commit=True) as c:
        c.execute('''CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        email TEXT NOT NULL UNIQUE,
                        password TEXT NOT NULL
                    )''')


def create_user(email, password):
    """Store a new user with a hashed password. Returns False if the email exists."""
    try:
        with get_cursor(commit=True) as c:
            c.execute(
                "INSERT INTO users (email, password) VALUES (?, ?)",
                (email, generate_password_hash(password)),
            )
    except sqlite3.IntegrityError:
        return False
    return True


def verify_user(email, password):
    with get_cursor() as c:
        c.execute("SELECT password FROM users WHERE email=?", (email,))
        result = c.fetchone()
    return bool(result) and check_password_hash(result[0], password)
