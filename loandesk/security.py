from functools import wraps

from flask import abort, request
from flask_login import current_user

from .audit import record

def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if current_user.role != role:
                record("access_denied", "403", target=request.path)
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
