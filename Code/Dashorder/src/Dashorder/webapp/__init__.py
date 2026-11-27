"""The Dashorder webapp package contains the deployable website of DashOrder.

**In Production Environment:**

Entrypoint for the Website is the file 'application.wsgi', which is a python script
that activates a virtual python environment and creates a flask-application.
The wsgi-script must be called from the HTTP webserver (apache, nginx, etc.).
The production server must have MySQL and MongoDB installed and must offer databases
to the flask application.

**In Development Environment:**

The flask application can be instanciated localy be running 'flask run' from a console
inside a fitting virtual python environment.

**The Website:**

Various flask extensions work together for this website (see setup.py). Mainly the structure is based on
the concept of flask-blueprints. The blueprints are:

* main (settings, impressum, indexpage, docs: Sphinx)
* auth (user authentification)
* dash (for the graphs)

Each blueprint appears as a subpackage in the webapp package. Inside the blueprint 'dash'
resides a second framework, the 'Dash / Plotly' visualisation tools.

**Dash / Plotly graphs:**

Dash is a framework to use Plotly graphs inside a website. This is the main feature of
the DashOrder website so far.
The Billbee data gets handled by the packages BbHandler und DbHandler. The Dash graph allows to
analyse and visualise this data via user settings in menues. The result is a individual graph based
on the data and the menu-settings. The graph can be modified interactive and downloaded as an svg-file.

"""
from flask import Flask
from flask_bootstrap import Bootstrap
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from Dashorder.config.config import MONGO_DBNAME, MONGO_PW, MONGO_USER
from Dashorder.statistics.statistics import Statistics
from Dashorder.webapp.config import Config_Dev as cfg
from Dashorder.webapp.config import Config_Graph

db = SQLAlchemy()
migrate = Migrate()
login = LoginManager()
login.login_view = 'auth.login'
bootstrap = Bootstrap()
stats = Statistics(db_username=MONGO_USER, db_password=MONGO_PW, db_name=MONGO_DBNAME)
cfg_graph = Config_Graph()


def create_app():
    """Create the flask website application.

    A flask application gets instanciated and registered with all necessary services,
    databases and configurations.
    These are:

    * Config from the config package
    * Config_Graph from the config package
    * SQLAlchemy
    * SQL Migration
    * Flask LoginManager
    * Bootstrap framework
    * Statistics pakcage
    * All flask blueprints

    Additional a shell context processor is generated to work with the instanciated
    SQL database (production and development). The shell can be activated
    with 'flask shell' inside a console.

    Returns:
        'flask application':
            A full registered flask application

    """
    app = Flask(__name__)
    config_class = cfg
    app.config.from_object(config_class)

    db.init_app(app)
    login.init_app(app)
    bootstrap.init_app(app)
    migrate.init_app(app, db)

    # Import Dash application
    from Dashorder.webapp.dash import dashexample  # isort:skip
    app = dashexample.Add_Dash(app)

    # Import Flask blueprints
    from Dashorder.webapp.main import bp as main_bp  # isort:skip
    app.register_blueprint(main_bp)

    from Dashorder.webapp.auth import bp as auth_bp  # isort:skip
    app.register_blueprint(auth_bp)

    from Dashorder.webapp.dash import bp as dash_bp  # isort:skip
    app.register_blueprint(dash_bp)

    from Dashorder.webapp.models import User

    @app.shell_context_processor
    def make_shell_context():
        return {'db': db, 'User': User}

    return app
