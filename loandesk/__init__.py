from flask import Flask, render_template

from .extensions import db


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///loandesk.db"

    db.init_app(app)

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