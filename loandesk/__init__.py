import os

from flask import Flask, render_template

from .extensions import csrf, db


def create_app():
    app = Flask(__name__)

    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and set it.")

    app.config["SECRET_KEY"] = secret_key
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///loandesk.db"

    db.init_app(app)
    csrf.init_app(app)

    from .models import Loan

    with app.app_context():
        db.create_all()

    @app.route("/")
    def home():
        loan = db.session.get(Loan, 1)
        return render_template("loan.html", loan=loan)

    @app.route("/about")
    def about():
        return "LoanDesk helps members request books."

    return app
