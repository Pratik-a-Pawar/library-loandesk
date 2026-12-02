from loandesk.extensions import db
from loandesk.models import Loan


def test_librarian_can_open_review_queue(client, login):
    login(client, "librarian_1")
    assert client.get("/review").status_code == 200


def test_member_cannot_open_review_queue(client, login):
    login(client, "member_a")
    assert client.get("/review").status_code == 403


def test_anonymous_is_redirected_from_review_queue(client):
    response = client.get("/review")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_member_cannot_decide_request(app, client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "member_a")
    response = client.post(f"/loans/{loan_id}/decision", data={"decision": "approved"})
    assert response.status_code == 403
    with app.app_context():
        assert db.session.get(Loan, loan_id).status == "pending"


def test_librarian_can_approve_request(app, client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "librarian_1")
    response = client.post(f"/loans/{loan_id}/decision", data={"decision": "approved"})
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Loan, loan_id).status == "approved"


def test_librarian_cannot_use_member_routes(client, login):
    login(client, "librarian_1")
    assert client.get("/loans/new").status_code == 403
