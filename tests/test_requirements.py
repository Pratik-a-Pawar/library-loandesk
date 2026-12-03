import pytest


from loandesk.extensions import db
from loandesk.models import Book, Loan, User
from werkzeug.security import check_password_hash
from loandesk.seed import DEMO_PASSWORD

SIGNED_OUT_PAGES = ["/loans", "/loans/{id}", "/loans/new", "/loans/{id}/edit"]
SIGNED_OUT_FORMS = [
    ("/loans/new", {"book_id": "1", "note": "sneaky"}),
    ("/loans/{id}/edit", {"note": "sneaky"}),
    ("/loans/{id}/delete", {}),
]


@pytest.mark.parametrize("path", SIGNED_OUT_PAGES)
def test_sr01_signed_out_page_redirects_to_sign_in(client, make_loan, path):
    loan_id = make_loan("member_a")
    response = client.get(path.format(id=loan_id))
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


@pytest.mark.parametrize("path, data", SIGNED_OUT_FORMS)
def test_sr01_signed_out_form_redirects_and_changes_nothing(
    app, client, make_loan, csrf_token, path, data
):
    loan_id = make_loan("member_a", note="original")
    data = {**data, "csrf_token": csrf_token(client, "/login")}
    response = client.post(path.format(id=loan_id), data=data)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
    with app.app_context():
        assert db.session.scalar(db.select(db.func.count(Loan.id))) == 1
        assert db.session.get(Loan, loan_id).note == "original"


@pytest.mark.parametrize("action", ["view", "edit", "delete"])
def test_sr02_other_members_request_is_hidden_with_valid_token(
    app, client, login, make_loan, csrf_token, action
):
    loan_id = make_loan("member_b", note="original")
    login(client, "member_a")
    token = csrf_token(client)
    url = f"/loans/{loan_id}"
    if action == "view":
        response = client.get(url)
    elif action == "edit":
        response = client.post(
            url + "/edit", data={"note": "hacked", "csrf_token": token}
        )
    else:
        response = client.post(url + "/delete", data={"csrf_token": token})
    assert response.status_code == 404
    with app.app_context():
        loan = db.session.get(Loan, loan_id)
        assert loan is not None
        assert loan.note == "original"
        assert loan.status == "pending"


@pytest.mark.parametrize("decision", ["approved", "rejected"])
def test_sr03_member_decision_is_forbidden_with_valid_token(
    app, client, login, make_loan, csrf_token, decision
):
    loan_id = make_loan("member_a")
    login(client, "member_a")
    token = csrf_token(client)
    response = client.post(
        f"/loans/{loan_id}/decision",
        data={"decision": decision, "csrf_token": token},
    )
    assert response.status_code == 403
    with app.app_context():
        assert db.session.get(Loan, loan_id).status == "pending"


BAD_TOKEN_FORMS = [{}, {"csrf_token": "not-a-real-token"}]


@pytest.mark.parametrize("bad", BAD_TOKEN_FORMS)
def test_sr04_login_with_bad_token_stays_signed_out(app, client, bad):
    app.config["WTF_CSRF_ENABLED"] = True
    data = {"username": "member_a", "password": DEMO_PASSWORD, **bad}
    response = client.post("/login", data=data)
    assert response.status_code == 400
    assert client.get("/loans").status_code == 302


@pytest.mark.parametrize("bad", BAD_TOKEN_FORMS)
def test_sr04_logout_with_bad_token_stays_signed_in(app, client, login, bad):
    login(client, "member_a")
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post("/logout", data=bad)
    assert response.status_code == 400
    assert client.get("/loans").status_code == 200


LOAN_FORMS = [
    ("member_a", "/loans/{id}/edit", {"note": "changed by attacker"}),
    ("member_a", "/loans/{id}/delete", {}),
    ("librarian_1", "/loans/{id}/decision", {"decision": "approved"}),
]


def count_loans(app):
    with app.app_context():
        return len(db.session.scalars(db.select(Loan)).all())


@pytest.mark.parametrize("bad", BAD_TOKEN_FORMS)
@pytest.mark.parametrize("user, path, body", LOAN_FORMS)
def test_sr04_loan_form_with_bad_token_changes_nothing(
    app, client, login, make_loan, user, path, body, bad
):
    loan_id = make_loan("member_a", note="original note")
    login(client, user)
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post(path.format(id=loan_id), data={**body, **bad})
    assert response.status_code == 400
    with app.app_context():
        loan = db.session.get(Loan, loan_id)
        assert loan is not None
        assert loan.note == "original note"
        assert loan.status == "pending"


@pytest.mark.parametrize("bad", BAD_TOKEN_FORMS)
def test_sr04_new_loan_with_bad_token_creates_nothing(app, client, login, bad):
    login(client, "member_a")
    before = count_loans(app)
    app.config["WTF_CSRF_ENABLED"] = True
    response = client.post("/loans/new", data={"note": "should not exist", **bad})
    assert response.status_code == 400
    assert count_loans(app) == before



@pytest.mark.parametrize("length, saved", [(500, True), (501, False)])
def test_sr05_edit_note_length_boundary(
    app, client, login, make_loan, csrf_token, length, saved
):
    loan_id = make_loan("member_a", note="original note")
    login(client, "member_a")
    token = csrf_token(client)
    new_note = "n" * length
    client.post(
        f"/loans/{loan_id}/edit",
        data={"note": new_note, "csrf_token": token},
    )
    with app.app_context():
        stored = db.session.get(Loan, loan_id).note
    expected = new_note if saved else "original note"
    assert stored == expected


def test_sr05_edit_too_long_note_shows_field_error(
    client, login, make_loan, csrf_token
):
    loan_id = make_loan("member_a")
    login(client, "member_a")
    token = csrf_token(client)
    response = client.post(
        f"/loans/{loan_id}/edit",
        data={"note": "n" * 501, "csrf_token": token},
    )
    assert response.status_code == 200
    assert "500 characters" in response.get_data(as_text=True)


def first_book_id(app):
    with app.app_context():
        return db.session.scalar(db.select(Book).order_by(Book.id)).id


@pytest.mark.parametrize("length, saved", [(500, True), (501, False)])
def test_sr05_new_note_length_boundary(
    app, client, login, csrf_token, length, saved
):
    login(client, "member_a")
    token = csrf_token(client)
    before = count_loans(app)
    client.post(
        "/loans/new",
        data={
            "book_id": first_book_id(app),
            "note": "n" * length,
            "csrf_token": token,
        },
    )
    expected = before + 1 if saved else before
    assert count_loans(app) == expected


def test_sr05_new_too_long_note_shows_field_error(
    app, client, login, csrf_token
):
    login(client, "member_a")
    token = csrf_token(client)
    response = client.post(
        "/loans/new",
        data={
            "book_id": first_book_id(app),
            "note": "n" * 501,
            "csrf_token": token,
        },
    )
    assert response.status_code == 200
    assert "500 characters" in response.get_data(as_text=True)


def test_sr06_same_password_gives_different_stored_hashes(app):
    with app.app_context():
        a = db.session.scalar(db.select(User).filter_by(username="member_a"))
        b = db.session.scalar(db.select(User).filter_by(username="member_b"))
        assert check_password_hash(a.password_hash, DEMO_PASSWORD)
        assert check_password_hash(b.password_hash, DEMO_PASSWORD)
        assert a.password_hash != b.password_hash
        assert DEMO_PASSWORD not in a.password_hash
        assert DEMO_PASSWORD not in b.password_hash


def test_sr07_pending_request_can_be_edited(
    app, client, login, make_loan, csrf_token
):
    loan_id = make_loan("member_a", note="original note")
    login(client, "member_a")
    token = csrf_token(client)
    client.post(
        f"/loans/{loan_id}/edit",
        data={"note": "updated note", "csrf_token": token},
    )
    with app.app_context():
        assert db.session.get(Loan, loan_id).note == "updated note"


def test_sr07_pending_request_can_be_deleted(
    app, client, login, make_loan, csrf_token
):
    loan_id = make_loan("member_a")
    login(client, "member_a")
    token = csrf_token(client)
    client.post(f"/loans/{loan_id}/delete", data={"csrf_token": token})
    with app.app_context():
        assert db.session.get(Loan, loan_id) is None


@pytest.mark.parametrize("status", ["approved", "rejected"])
@pytest.mark.parametrize(
    "action, body", [("edit", {"note": "changed"}), ("delete", {})]
)
def test_sr07_decided_request_is_locked(
    app, client, login, make_loan, csrf_token, status, action, body
):
    loan_id = make_loan("member_a", note="original note")
    with app.app_context():
        db.session.get(Loan, loan_id).status = status
        db.session.commit()
    login(client, "member_a")
    token = csrf_token(client)
    response = client.post(
        f"/loans/{loan_id}/{action}",
        data={**body, "csrf_token": token},
    )
    assert response.status_code == 409
    with app.app_context():
        loan = db.session.get(Loan, loan_id)
        assert loan is not None
        assert loan.note == "original note"
        assert loan.status == status

