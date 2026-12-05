import os

from flask import Flask, abort, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .audit import record
from .extensions import csrf, db, login_manager
from .forms import LoanForm, LoginForm, NoteForm
from .security import role_required
from .seed import seed_demo_command


def create_app(test_config=None):
    app = Flask(__name__)

    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and set it.")

    app.config["SECRET_KEY"] = secret_key
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///loandesk.db"
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    csrf.init_app(app)
    app.cli.add_command(seed_demo_command)
    login_manager.init_app(app)
    login_manager.login_view = "login"

    from .models import Book, Loan, User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    with app.app_context():
        db.create_all()

    @app.route("/")
    def home():
        books = db.session.scalars(db.select(Book).order_by(Book.title)).all()
        return render_template("catalogue.html", books=books)

    @app.route("/about")
    def about():
        return "LoanDesk helps members request books."

    @app.route("/login", methods=["GET", "POST"])
    def login():
        form = LoginForm()
        error = None

        if form.validate_on_submit():
            user = db.session.execute(
                db.select(User).filter_by(username=form.username.data)
            ).scalar_one_or_none()

            if user is not None and user.check_password(form.password.data):
                login_user(user)
                record("login", "success", username=user.username)
                return redirect(url_for("home"))
            record("login", "failure", username=form.username.data)
            error = "Invalid username or password."

        return render_template("login.html", form=form, error=error)

    @app.route("/loans")
    @login_required
    def loans():
        my_loans = db.session.scalars(
            db.select(Loan).filter_by(user_id=current_user.id).order_by(Loan.id.desc())
        ).all()
        return render_template("loans.html", loans=my_loans)

    @app.route("/loans/<int:loan_id>")
    @login_required
    def loan_detail(loan_id):
        loan = db.session.scalar(
            db.select(Loan).filter_by(id=loan_id, user_id=current_user.id)
        )
        if loan is None:
            record("loan_not_visible", "404", target=f"loan:{loan_id}")
            abort(404)
        return render_template("loan_detail.html", loan=loan)

    @app.route("/loans/<int:loan_id>/edit", methods=["GET", "POST"])
    @login_required
    @role_required("member")
    def edit_loan(loan_id):
        loan = db.session.scalar(
            db.select(Loan).filter_by(id=loan_id, user_id=current_user.id)
        )
        if loan is None:
            record("loan_not_visible", "404", target=f"loan:{loan_id}")
            abort(404)
        if loan.status != "pending":
            abort(409)
        form = NoteForm(obj=loan)
        if form.validate_on_submit():
            loan.note = form.note.data or ""
            db.session.commit()
            record("loan_edit", "success", target=f"loan:{loan.id}")
            return redirect(url_for("loan_detail", loan_id=loan.id))
        return render_template("loan_edit.html", loan=loan, form=form)

    @app.route("/loans/<int:loan_id>/delete", methods=["POST"])
    @login_required
    @role_required("member")
    def delete_loan(loan_id):
        loan = db.session.scalar(
            db.select(Loan).filter_by(id=loan_id, user_id=current_user.id)
        )
        if loan is None:
            record("loan_not_visible", "404", target=f"loan:{loan_id}")
            abort(404)
        if loan.status != "pending":
            abort(409)
        db.session.delete(loan)
        db.session.commit()
        record("loan_delete", "success", target=f"loan:{loan_id}")
        return redirect(url_for("loans"))

    @app.route("/review")
    @login_required
    @role_required("librarian")
    def review_queue():
        pending = db.session.scalars(
            db.select(Loan).filter_by(status="pending").order_by(Loan.id)
        ).all()
        return render_template("review.html", loans=pending)

    @app.route("/loans/<int:loan_id>/decision", methods=["POST"])
    @login_required
    @role_required("librarian")
    def decide_loan(loan_id):
        decision = request.form.get("decision")
        if decision not in ("approved", "rejected"):
            abort(400)
        loan = db.session.get(Loan, loan_id)
        if loan is None:
            abort(404)
        if loan.status != "pending":
            abort(409)
        loan.status = decision
        db.session.commit()
        record("loan_decision", decision, target=f"loan:{loan.id}")
        return redirect(url_for("review_queue"))

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        record("logout", "success")
        logout_user()
        return redirect(url_for("login"))

    @app.route("/loans/new", methods=["GET", "POST"])
    @login_required
    @role_required("member")
    def new_loan():
        form = LoanForm()
        form.book_id.choices = [
            (book.id, book.title)
            for book in db.session.scalars(db.select(Book).order_by(Book.title))
        ]
        if form.validate_on_submit():
            loan = Loan(
                user_id=current_user.id,
                book_id=form.book_id.data,
                note=form.note.data or "",
            )
            db.session.add(loan)
            db.session.commit()
            record("loan_create", "success", target=f"loan:{loan.id}")
            return redirect(url_for("loans"))
        return render_template("loan_new.html", form=form)

    return app
