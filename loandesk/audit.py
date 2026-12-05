from flask_login import current_user

from .extensions import db
from .models import AuditEvent


def record(action, outcome, target="", username=None):
    if username is None:
        username = current_user.username if current_user.is_authenticated else "anonymous"
    event = AuditEvent(
        username=str(username)[:80],
        action=action,
        target=target,
        outcome=outcome,
    )
    db.session.add(event)
    db.session.commit()
    