import re

import pytest

from loandesk.extensions import db
from loandesk.models import Loan
from loandesk.seed import DEMO_PASSWORD

POST_CASES = [
    (None, "/login", {"username": "member_a", "password": DEMO_PASSWORD}),
    ("member_a", "/logout", {}),
    ("member_a", "/loans/new", {"book_id": "1", "note": "hi"}),
    ("member_a", "/loans/{id}/edit", {"note": "changed"}),
    ("member_a", "/loans/{id}/delete", {}),
    ("librarian_1", "/loans/{id}/decision", {"decision": "approved"}),
]

FORM_PAGES = [
    (None, "/login"),
    ("member_a", "/loans"),
    ("member_a", "/loans/new"),
    ("member_a", "/loans/{id}"),
    ("member_a", "/loans/{id}/edit"),
    ("librarian_1", "/review"),
]


@pytest.mark.parametrize("username, path, data", POST_CASES)
def test_post_without_token_is_rejected(
    app, client, login, make_loan, username, path, data
):
    loan_id = make_loan("member_a")
    if username:
        login(client, username)
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post(path.format(id=loan_id), data=data)
    assert response.status_code == 400
    with app.app_context():
        loan = db.session.get(Loan, loan_id)
        assert loan.status == "pending"
        assert loan.note == "Please hold a copy"
        assert db.session.scalar(db.select(db.func.count(Loan.id))) == 1


@pytest.mark.parametrize("username, path", FORM_PAGES)
def test_every_form_carries_a_token(app, client, login, make_loan, username, path):
    loan_id = make_loan("member_a")
    if username:
        login(client, username)
    app.config["WTF_CSRF_ENABLED"] = True
    html = client.get(path.format(id=loan_id)).get_data(as_text=True)
    assert "<form" in html
    assert html.count("<form") == html.count('name="csrf_token"')


def test_post_with_valid_token_is_accepted(app, client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "member_a")
    app.config["WTF_CSRF_ENABLED"] = True
    page = client.get(f"/loans/{loan_id}/edit").get_data(as_text=True)
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page).group(1)
    response = client.post(
        f"/loans/{loan_id}/edit", data={"note": "changed", "csrf_token": token}
    )
    assert response.status_code == 302
