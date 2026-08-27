import logging
import sqlite3
import sys
from contextlib import closing


def main():
    try:
        with closing(sqlite3.connect('users.db')) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    password TEXT NOT NULL
                )
            ''')
            conn.commit()
    except sqlite3.Error as error:
        logging.error("Failed to create user database: %s", error)
        print(f"Failed to create user database: {error}", file=sys.stderr)
        sys.exit(1)

    print("User database (users.db) created successfully with 'users' table.")


if __name__ == '__main__':
    main()
