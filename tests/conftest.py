import re

import pytest

from loandesk import create_app
from loandesk.extensions import db
from loandesk.models import Book, Loan, User
from loandesk.seed import DEMO_PASSWORD, seed_demo_data


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "test-only-secret-key")
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "WTF_CSRF_ENABLED": False,
        }
    )
    with app.app_context():
        seed_demo_data()
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login():
    def do_login(client, username):
        response = client.post(
            "/login", data={"username": username, "password": DEMO_PASSWORD}
        )
        assert response.status_code == 302
        return response

    return do_login


@pytest.fixture
def make_loan(app):
    def create(username, note="Please hold a copy"):
        with app.app_context():
            user = db.session.scalar(db.select(User).filter_by(username=username))
            book = db.session.scalar(db.select(Book).order_by(Book.id))
            loan = Loan(user_id=user.id, book_id=book.id, note=note)
            db.session.add(loan)
            db.session.commit()
            return loan.id

    return create


@pytest.fixture
def csrf_token(app):
    def get(client, path="/loans"):
        app.config["WTF_CSRF_ENABLED"] = True
        html = client.get(path).get_data(as_text=True)
        return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)

    return get
