from flask_wtf import FlaskForm
from wtforms import PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length

class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    submit = SubmitField("Sign in")

class LoanForm(FlaskForm):
    book_id = SelectField("Book", coerce=int)
    note = TextAreaField("Note", validators=[Length(max=500)])
    submit = SubmitField("Request book")

class NoteForm(FlaskForm):
    note = TextAreaField("Note", validators=[Length(max=500)])
    submit = SubmitField("Save note")

    