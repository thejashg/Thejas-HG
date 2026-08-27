"""Create the users database without starting the web app."""
from db import DATABASE, init_db

init_db()

print(f"User database ({DATABASE}) created successfully with 'users' table.")
