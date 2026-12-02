from loandesk.extensions import db
from loandesk.models import Book, Loan, User


def first_book_id(app):
    with app.app_context():
        return db.session.scalar(db.select(Book.id).order_by(Book.id))


def test_member_can_request_a_book(app, client, login):
    login(client, "member_a")
    response = client.post(
        "/loans/new",
        data={"book_id": first_book_id(app), "note": "Please hold"},
    )
    assert response.status_code == 302
    with app.app_context():
        loan = db.session.scalar(db.select(Loan))
        assert loan.user.username == "member_a"
        assert loan.status == "pending"
        assert loan.note == "Please hold"


def test_forged_user_id_is_ignored(app, client, login):
    with app.app_context():
        other_id = db.session.scalar(db.select(User.id).filter_by(username="member_b"))
    login(client, "member_a")
    client.post(
        "/loans/new",
        data={"book_id": first_book_id(app), "note": "x", "user_id": other_id},
    )
    with app.app_context():
        loan = db.session.scalar(db.select(Loan))
        assert loan.user.username == "member_a"


def test_loans_page_lists_only_own_requests(client, login, make_loan):
    own_id = make_loan("member_b")
    other_id = make_loan("member_a")
    login(client, "member_b")
    html = client.get("/loans").get_data(as_text=True)
    assert f'/loans/{own_id}"' in html
    assert f'/loans/{other_id}"' not in html


def test_member_can_edit_own_pending_note(app, client, login, make_loan):
    loan_id = make_loan("member_a", note="original")
    login(client, "member_a")
    response = client.post(f"/loans/{loan_id}/edit", data={"note": "updated"})
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Loan, loan_id).note == "updated"


def test_member_can_delete_own_pending_request(app, client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "member_a")
    response = client.post(f"/loans/{loan_id}/delete")
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(Loan, loan_id) is None


def test_decided_request_cannot_be_edited_or_deleted(app, client, login, make_loan):
    loan_id = make_loan("member_a", note="original")
    with app.app_context():
        db.session.get(Loan, loan_id).status = "approved"
        db.session.commit()
    login(client, "member_a")
    edit = client.post(f"/loans/{loan_id}/edit", data={"note": "changed"})
    delete = client.post(f"/loans/{loan_id}/delete")
    assert edit.status_code == 409
    assert delete.status_code == 409
    with app.app_context():
        loan = db.session.get(Loan, loan_id)
        assert loan.note == "original"
        assert loan.status == "approved"
        