from flask import Flask, render_template, request, redirect, url_for, session, send_file

import db
from auth import login_required
from pdf import build_circular

app = Flask(__name__)
app.secret_key = 'your_secret_key'

db.init_db()


@app.route('/')
def home():
    return redirect(url_for('login'))


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        if not db.create_user(request.form['email'], request.form['password']):
            return "Email already registered."
        return redirect(url_for('login'))

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        if not db.verify_user(email, request.form['password']):
            return "Invalid email or password."
        session['email'] = email
        return redirect(url_for('dashboard'))

    return render_template('login.html')


@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', email=session['email'])


@app.route('/logout')
def logout():
    session.pop('email', None)
    return redirect(url_for('login'))


@app.route('/create_circular', methods=['GET', 'POST'])
@login_required
def create_circular():
    if request.method == 'POST':
        filename = f"circular_{session['email'].split('@')[0]}.pdf"
        filepath = build_circular(
            request.form['title'],
            request.form['date'],
            request.form['content'],
            filename,
        )
        return send_file(filepath, as_attachment=True)

    return render_template('create_circular.html')


if __name__ == '__main__':
    app.run(debug=True)
