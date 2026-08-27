from functools import wraps

from flask import redirect, session, url_for


def login_required(view):
    """Redirect anonymous visitors to the login page."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if 'email' not in session:
            return redirect(url_for('login'))
        return view(*args, **kwargs)

    return wrapped
