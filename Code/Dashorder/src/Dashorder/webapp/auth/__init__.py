"""Handles user logins and authentification.

This subpackage handles the login and authentification for users of the
Dashorder website. The users credentials are stored in a SQL database
(production: MySQL, development: SQLite) and must be checked against the
users input on the login webpage.

The flask_login extension provides usefull features for handling the
authentificated and logged in user. These features ('current_user' i.e.)
can be used anywhere in the flask application.

The package init file creates the flask blueprint for this subpackage and imports the
flask routes (URL handles).
"""
from flask import Blueprint

bp = Blueprint('auth', __name__)

from Dashorder.webapp.auth import routes  # noqa: E402, F401 isort:skip
