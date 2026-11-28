from flask import Flask, render_template


def create_app():
    app = Flask(__name__)

    @app.route("/")
    def home():
        loan = {
            "book": "Demo Book One",
            "member": "member_a",
            "note": "Needed for the study group",
            "status": "pending",
        }
        return render_template("loan.html", loan=loan)
    
    @app.route("/about")
    def about():
        return "LoanDesk helps members request books."

    return app
