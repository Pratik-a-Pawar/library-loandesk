from .extensions import db


class Loan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    book = db.Column(db.String(120), nullable=False)
    member = db.Column(db.String(80), nullable=False)
    note = db.Column(db.String(500), nullable=False, default="")
    status = db.Column(db.String(120), nullable=False, default="pending")
