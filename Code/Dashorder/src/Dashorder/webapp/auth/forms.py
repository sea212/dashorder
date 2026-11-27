"""Form for the user login.

User inputs in a flask project are defined through forms.
This class represents the form fields for the User login.
"""
from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired


class LoginForm(FlaskForm):
    """Representation of the Login Form via WTForms as a Class.

    This Form is needed for user login to the Webpage.
    'username' and 'password' are the minimum necessary user inputs
    for handling the user login. They are validated for not beeing empty.
    For convinience the webapp can remember a user (cookie).
    """

    username = StringField('Benutzername', validators=[DataRequired()])
    password = PasswordField('Passwort', validators=[DataRequired()])
    remember_me = BooleanField('Eingeloggt bleiben')
    submit = SubmitField('Login')
