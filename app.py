from flask import Flask, render_template, request, redirect, url_for, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.exceptions import HTTPException
from fpdf import FPDF
from contextlib import closing
import logging
import os
import sqlite3

DATABASE = 'users.db'
GENERATED_DIR = 'generated'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s',
)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your_secret_key')


def get_connection():
    return sqlite3.connect(DATABASE)


# Initialize database
def init_db():
    try:
        with closing(get_connection()) as conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS users (
                            id INTEGER PRIMARY KEY,
                            email TEXT UNIQUE,
                            password TEXT
                        )''')
            conn.commit()
    except sqlite3.Error:
        app.logger.exception("Failed to initialize database %s", DATABASE)
        raise


init_db()


@app.route('/')
def home():
    return redirect(url_for('login'))


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not email or not password:
            return "Email and password are required.", 400

        try:
            with closing(get_connection()) as conn:
                conn.execute(
                    "INSERT INTO users (email, password) VALUES (?, ?)",
                    (email, generate_password_hash(password)),
                )
                conn.commit()
        except sqlite3.IntegrityError:
            app.logger.info("Signup rejected, email already registered")
            return "Email already registered.", 409
        except sqlite3.Error:
            app.logger.exception("Signup failed while writing to the database")
            return "Could not complete signup, please try again later.", 500

        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password_input = request.form.get('password', '')
        if not email or not password_input:
            return "Email and password are required.", 400

        try:
            with closing(get_connection()) as conn:
                cursor = conn.execute(
                    "SELECT password FROM users WHERE email=?", (email,)
                )
                result = cursor.fetchone()
        except sqlite3.Error:
            app.logger.exception("Login failed while reading from the database")
            return "Could not complete login, please try again later.", 500

        if result and check_password_hash(result[0], password_input):
            session['email'] = email
            return redirect(url_for('dashboard'))

        return "Invalid email or password.", 401

    return render_template('login.html')


@app.route('/dashboard')
def dashboard():
    if 'email' in session:
        return render_template('dashboard.html', email=session['email'])
    else:
        return redirect(url_for('login'))


@app.route('/logout')
def logout():
    session.pop('email', None)
    return redirect(url_for('login'))


@app.route('/create_circular', methods=['GET', 'POST'])
def create_circular():
    if 'email' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        date = request.form.get('date', '').strip()
        if not title or not content or not date:
            return "Title, date and content are required.", 400

        try:
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", 'B', 16)
            pdf.cell(0, 10, "Circular", ln=True, align='C')

            pdf.set_font("Arial", 'B', 14)
            pdf.cell(0, 10, f"Title: {title}", ln=True)
            pdf.set_font("Arial", '', 12)
            pdf.multi_cell(0, 10, f"Date: {date}\n\n{content}")

            filename = f"circular_{session['email'].split('@')[0]}.pdf"
            filepath = os.path.join(GENERATED_DIR, filename)
            os.makedirs(GENERATED_DIR, exist_ok=True)
            pdf.output(filepath)
        except OSError:
            app.logger.exception("Could not write circular PDF to %s", GENERATED_DIR)
            return "Could not save the circular, please try again later.", 500
        except Exception:
            app.logger.exception("Circular PDF generation failed")
            return "Could not generate the circular, please try again later.", 500

        return send_file(filepath, as_attachment=True)

    return'''
<!DOCTYPE html>
<html>
<head>
    <title>Create Circular</title>
    <link href="https://fonts.googleapis.com/css2?family=Roboto&display=swap" rel="stylesheet">
    <style>
        body {
            font-family: 'Roboto', sans-serif;
            background: #f0f2f5;
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
        }
        .circular-form {
            background: #ffffff;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.1);
            width: 100%;
            max-width: 500px;
        }
        .circular-form h2 {
            margin-bottom: 20px;
            text-align: center;
            color: #333;
        }
        .circular-form label {
            display: block;
            margin-bottom: 8px;
            font-weight: 500;
        }
        .circular-form input[type="text"],
        .circular-form input[type="date"],
        .circular-form textarea {
            width: 100%;
            padding: 10px;
            margin-bottom: 20px;
            border: 1px solid #ccc;
            border-radius: 6px;
            font-size: 14px;
        }
        .circular-form input[type="submit"] {
            background-color: #4CAF50;
            color: white;
            padding: 12px 20px;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            width: 100%;
            font-size: 16px;
        }
        .circular-form input[type="submit"]:hover {
            background-color: #45a049;
        }
    </style>
</head>
<body>
    <div class="circular-form">
        <h2>Create a Circular</h2>
        <form method="post">
            <label for="title">Title:</label>
            <input type="text" name="title" required>

            <label for="date">Date:</label>
            <input type="date" name="date" required>

            <label for="content">Content:</label>
            <textarea name="content" rows="8" required></textarea>

            <input type="submit" value="Generate Circular">
        </form>
    </div>
</body>
</html>
'''


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    if isinstance(error, HTTPException):
        return error
    app.logger.exception("Unhandled error while serving %s", request.path)
    return "An unexpected error occurred, please try again later.", 500


if __name__ == '__main__':
    app.run(debug=True)
