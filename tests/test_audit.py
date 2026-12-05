from loandesk.audit import record
from loandesk.extensions import db
from loandesk.models import AuditEvent, Book, Loan
from loandesk.seed import DEMO_PASSWORD


def test_record_writes_one_event(app):
    with app.app_context():
        record("test_action", "ok", target="loan:1", username="member_a")
        events = db.session.scalars(db.select(AuditEvent)).all()
        assert len(events) == 1
        assert events[0].username == "member_a"
        assert events[0].action == "test_action"
        assert events[0].at is not None

def test_login_success_and_failure_are_audited_without_the_password(app, client):
    client.post("/login", data={"username": "member_a", "password": DEMO_PASSWORD})
    client.post("/login", data={"username": "member_a", "password": "wrong-pass-999"})
    with app.app_context():
        events = db.session.scalars(db.select(AuditEvent).order_by(AuditEvent.id)).all()
        assert [(e.action, e.outcome) for e in events] == [
            ("login", "success"),
            ("login", "failure"),
        ]
        text = " ".join(f"{e.username} {e.action} {e.target} {e.outcome}" for e in events)
        assert "wrong-pass-999" not in text
        assert DEMO_PASSWORD not in text


def test_logout_is_audited_with_the_user(app, client, login):
    login(client, "member_a")
    client.post("/logout")
    with app.app_context():
        last = db.session.scalars(
            db.select(AuditEvent).order_by(AuditEvent.id.desc())
        ).first()
        assert (last.username, last.action, last.outcome) == ("member_a", "logout", "success")

def test_denied_role_and_librarian_decision_are_audited(app, client, login, make_loan):
    loan_id = make_loan("member_a")
    login(client, "member_a")
    client.get("/review")
    client.post("/logout")
    login(client, "librarian_1")
    client.post(f"/loans/{loan_id}/decision", data={"decision": "approved"})
    with app.app_context():
        events = db.session.scalars(db.select(AuditEvent).order_by(AuditEvent.id)).all()
        rows = [(e.username, e.action, e.outcome, e.target) for e in events]
    assert ("member_a", "access_denied", "403", "/review") in rows
    assert ("librarian_1", "loan_decision", "approved", f"loan:{loan_id}") in rows

def test_other_members_loan_is_audited_as_not_visible(app, client, login, make_loan):
    loan_id = make_loan("member_b")
    login(client, "member_a")
    assert client.get(f"/loans/{loan_id}").status_code == 404
    assert client.get(f"/loans/{loan_id}/edit").status_code == 404
    assert client.post(f"/loans/{loan_id}/delete").status_code == 404
    with app.app_context():
        events = db.session.scalars(db.select(AuditEvent).order_by(AuditEvent.id)).all()
        rows = [(e.username, e.action, e.outcome, e.target) for e in events]
    expected = ("member_a", "loan_not_visible", "404", f"loan:{loan_id}")
    assert rows.count(expected) == 3

def test_create_edit_and_delete_are_audited(app, client, login):
    login(client, "member_a")
    with app.app_context():
        book_id = db.session.scalar(db.select(Book.id).order_by(Book.id))
    client.post("/loans/new", data={"book_id": book_id, "note": "first"})
    with app.app_context():
        loan_id = db.session.scalar(db.select(Loan.id).order_by(Loan.id.desc()))
    client.post(f"/loans/{loan_id}/edit", data={"note": "changed"})
    client.post(f"/loans/{loan_id}/delete")
    with app.app_context():
        events = db.session.scalars(db.select(AuditEvent).order_by(AuditEvent.id)).all()
        rows = [(e.username, e.action, e.outcome, e.target) for e in events]
    target = f"loan:{loan_id}"
    changes = [row for row in rows if row[1] in ("loan_create", "loan_edit", "loan_delete")]
    assert changes == [
        ("member_a", "loan_create", "success", target),
        ("member_a", "loan_edit", "success", target),
        ("member_a", "loan_delete", "success", target),
    ]

    
    