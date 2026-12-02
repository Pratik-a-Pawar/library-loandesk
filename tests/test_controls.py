from loandesk.extensions import db
from loandesk.models import Loan, User
from loandesk.seed import DEMO_PASSWORD


def test_note_of_500_characters_is_accepted(app, client, login, make_loan):
    loan_id = make_loan("member_a", note="original")
    login(client, "member_a")
    response = client.post(f"/loans/{loan_id}/edit", data={"note": "x" * 500})
    assert response.status_code == 302
    with app.app_context():
        assert len(db.session.get(Loan, loan_id).note) == 500


def test_note_of_501_characters_is_rejected(app, client, login, make_loan):
    loan_id = make_loan("member_a", note="original")
    login(client, "member_a")
    response = client.post(f"/loans/{loan_id}/edit", data={"note": "x" * 501})
    assert response.status_code == 200
    with app.app_context():
        assert db.session.get(Loan, loan_id).note == "original"


def test_note_is_escaped_on_the_detail_page(client, login, make_loan):
    loan_id = make_loan("member_a", note="<script>alert(1)</script>")
    login(client, "member_a")
    html = client.get(f"/loans/{loan_id}").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_passwords_are_stored_hashed(app):
    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(username="member_a"))
        assert user.password_hash != DEMO_PASSWORD
        assert DEMO_PASSWORD not in user.password_hash
        assert user.check_password(DEMO_PASSWORD)
        assert not user.check_password("wrong-password")


def test_wrong_password_does_not_sign_in(client):
    client.post(
        "/login",
        data={"username": "member_a", "password": "wrong-password"},
    )
    assert client.get("/loans").status_code == 302


def test_anonymous_is_redirected_to_login(client):
    response = client.get("/loans")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_librarian_can_reject_and_cannot_decide_twice(app, client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "librarian_1")
    first = client.post(f"/loans/{loan_id}/decision", data={"decision": "rejected"})
    second = client.post(f"/loans/{loan_id}/decision", data={"decision": "approved"})
    assert first.status_code == 302
    assert second.status_code == 409
    with app.app_context():
        assert db.session.get(Loan, loan_id).status == "rejected"


def test_invalid_decision_value_is_refused(app, client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "librarian_1")
    response = client.post(f"/loans/{loan_id}/decision", data={"decision": "banana"})
    assert response.status_code == 400
    with app.app_context():
        assert db.session.get(Loan, loan_id).status == "pending"
        