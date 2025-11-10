from functools import wraps
from flask import abort, session, redirect, url_for

def role_required(roles):
    """
    Decorator to enforce role-based access
    :param roles: list of allowed roles, e.g. ['user', 'admin-manual']
    """
    if isinstance(roles, str):
        roles = [roles]

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user' not in session:
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                return abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator
