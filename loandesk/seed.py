import click
from flask.cli import with_appcontext

from .extensions import db
from .models import Book, User

# Accepted risk (Bandit B105): synthetic demo-only password for local dummy accounts.
DEMO_PASSWORD = "Dummy-Pass-123"  # nosec B105
DEMO_USERS = [("member_a", "member"), ("member_b", "member"), ("librarian_1", "librarian")]
DEMO_BOOKS = ["Demo Book One", "Demo Book Two", "Demo Book Three"]


def seed_demo_data():
    if db.session.scalar(db.select(User).limit(1)) is not None:
        return False

    for username, role in DEMO_USERS:
        user = User(username=username, role=role)
        user.set_password(DEMO_PASSWORD)
        db.session.add(user)

    for title in DEMO_BOOKS:
        db.session.add(Book(title=title))

    db.session.commit()
    return True


@click.command("seed-demo")
@with_appcontext
def seed_demo_command():
    if seed_demo_data():
        click.echo("Demo users and books created.")
    else:
        click.echo("Data already present; nothing changed.")
