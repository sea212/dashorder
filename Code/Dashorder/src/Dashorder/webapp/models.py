"""Defines a Datamodel for DashOrder users.

For easy usage in the flask application as well as in the SQL databases,
the datamodel of a user gets defined at this class. This class integrates
the datamodel into various other flask extensions and python packages:

* Flask-Login
* (Flask-)SQLAlchemy
* Flask-migrate
* Flask-WTF

The types of the attributes are instances from the SQLAlcheny package (db.Column() i.e.).
Look for their instantiation in the sourcecode to get their length, primary_key and other parameters.

"""
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from Dashorder.webapp import db, login


class User(UserMixin, db.Model):
    """Database model for a single user of DashOrder.

    Defines the following fields for a user. Look into the
    sourcecode to get the parameters of each field.
    """

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True)
    email = db.Column(db.String(120), index=True, unique=True)
    password_hash = db.Column(db.String(128))
    billbee_username = db.Column(db.String(128))
    billbee_password = db.Column(db.String(128))
    billbee_apikey = db.Column(db.String(128))

    def __repr__(self) -> str:
        """Representation of a user as a string.

        Returns:
            'str':
                <User: username>

        """
        return '<User {}>'.format(self.username)

    def set_password(self, password: str) -> None:
        """Set the password of a user.

        The given password gets hashed and set. There won't
        be any cleartext passwords in the database.

        Args:
            password (str):
                An arbitrary password for the user.

        """
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> None:
        """Check the password of a user.

        The given password gets hashed and checked against the
        stored password hash. There won't be any cleartext passwords
        in the database.

        Args:
            password (str):
                An arbitrary password for the user.

        """
        return check_password_hash(self.password_hash, password)


@login.user_loader
def load_user(id: str) -> None:
    """Load a user.

    Args:
        id (str):
            Id of an existing user (in the database)

    Returns:
        user:
            The user object from the database.

    """
    return User.query.get(int(id))
