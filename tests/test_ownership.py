from loandesk.extensions import db
from loandesk.models import Loan


def test_owner_can_read_own_request(client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "member_a")
    assert client.get(f"/loans/{loan_id}").status_code == 200


def test_other_member_cannot_read_request(client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "member_b")
    assert client.get(f"/loans/{loan_id}").status_code == 404


def test_other_member_cannot_edit_request(app, client, login, make_loan):
    loan_id = make_loan("member_a", note="original")
    login(client, "member_b")
    response = client.post(f"/loans/{loan_id}/edit", data={"note": "hacked"})
    assert response.status_code == 404
    with app.app_context():
        assert db.session.get(Loan, loan_id).note == "original"


def test_other_member_cannot_delete_request(app, client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "member_b")
    response = client.post(f"/loans/{loan_id}/delete")
    assert response.status_code == 404
    with app.app_context():
        assert db.session.get(Loan, loan_id) is not None
