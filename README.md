Circular Generator Web App

A Flask-based web application that allows authenticated users to create and download professional circulars in PDF format. Useful for schools, colleges, departments, and organizations to quickly generate official notices.

Features

- User Signup & Login with session handling
- Secure password storage using hashing
- Dashboard view with user-specific content
- Form to generate circulars with title, date, and content
- Auto-generation of PDF with proper formatting
- Signature section for "HOD of the Department"
- Downloadable circulars
- Minimal and clean user interface

Technologies Used

- Python 3
- Flask
- SQLite
- FPDF (for PDF generation)
- HTML & CSS (with Roboto font)
- Jinja2 templating

Running locally / Security

Create a virtual environment, install `requirements.txt`, and run the app with
`flask --app app run`. Set `FLASK_SECRET_KEY` in production; the app uses an
ephemeral key otherwise. `SESSION_COOKIE_SECURE` defaults to `1`, so set it to
`0` for local HTTP. `FLASK_DEBUG` defaults off and must never be enabled in
production. `DATABASE_PATH` and `GENERATED_DIR` can override the database and
generated PDF locations.

`users.db` is no longer tracked in git. Any password hashes previously
committed there should be considered exposed; the owner should rotate or reset
that account's password.

