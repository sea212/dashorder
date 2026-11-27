"""Contains configuration data for the flask application.

This module contains three classes for storing configuration data.
The classes are instanciated in various subpackages in the
flask application.
"""
import os

basedir = os.path.abspath(os.path.dirname(__file__))


class Config(object):
    """Contains the credentials for the MySQL database.

    This class is for usage in production environment as it holds
    the credentials for the local MySQL database. In future releases
    of DashOrder this should be moved inside the users MongoDB.
    """

    SECRET_KEY = '40507322E855CD13805AE1D8023C7A42'

    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://' + \
        'dashorderuser:odw?x6A9hmPxsF7s3@localhost:3306/DashUsers'
    SQLALCHEMY_ECHO = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class Config_Dev(object):
    """Contains the credentials for the SQLite database.

    This class is for usage in development environment as it holds
    the credentials for the local SQLite database. This class can be
    removed in production environment.
    """

    SECRET_KEY = 'yOu_will#nEveR@gUEss:tHiS-Long-kEy-4#1!'

    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'app.db')
    SQLALCHEMY_ECHO = False
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class Config_Graph():
    """Contains the configuration options for the Dash graphs.

    This class stores the configurable variables for the dash graphs.
    They can be modified inside the settings webpage of the DashOrder project
    and work directly on the graphs.
    """

    graph_data = []
    toggle = False
    font_size_axis = 14
    font_size_legend = 14
    margin_left = 50
    margin_right = 20
    margin_top = 20
    margin_bottom = 50
    x_title = ""
    y_title = ""
