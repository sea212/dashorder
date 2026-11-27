"""Defines the URL routing for the main subpackage.

In flask all reachable URLs are defined through decorators.
This file defines the URL routes for the following webpages:

* /index
* /docs
* /einstellungen
* /impressum

The decorated routing functions contain the logic for what should
happen when the route gets called over HTTP (from a client browser).
In most cases this leads to a return a dynmic created html page via
the flask function 'render_template()'.
"""
import time

from flask import flash, render_template
from flask_login import current_user, login_required

from Dashorder.billbee.bbhandler import BbHandler
from Dashorder.config.config import MONGO_DBNAME, MONGO_PW, MONGO_USER
from Dashorder.db.dbhandler import DBHandler
from Dashorder.webapp import cfg_graph, db
from Dashorder.webapp.main import bp
from Dashorder.webapp.main.forms_bb import BillbeeForm
from Dashorder.webapp.main.forms_da import DashForm
from Dashorder.webapp.main.forms_up import UpdateForm


@bp.route('/')
@bp.route('/index')
def index():
    """Route to the index page.

    Catches the route '/index' and displays a static
    template.

    Returns:
        'html':
            Index page.

    """
    return render_template('main/index.html', title='Home')


@bp.route('/docs')
@login_required
def docs():
    """Route to the index page.

    Catches the route '/docs' and displays the Sphinx generated
    documentation pages inside an iframe.

    The second decorator '@login_required' redirects the user to the
    login page if she is not authenticated (logged in).

    Returns:
        'html':
            Sphinx documentation pages.

    """
    return render_template('docs/docs.html')


@bp.route('/einstellungen', methods=['GET', 'POST'])
@login_required
def einstellungen():
    """Route to the settings page.

    Catches the route '/einstellungen' and displays the users
    settings for DashOrder. This includes:

    * Billbee API credentials
    * Billbee to DashOrder manual data update
    * Dash graph settings

    For each of the three settings sections a submit button enables the user
    to submit the taken data entries (into the forms). The pressed buttons
    trigger actions inside the three if-statements in the code.

    The second decorator '@login_required' redirects the user to the
    login page if she is not authenticated (logged in). in some of the actions
    a flash message is send to the webpage and displayed for the users information.

    Returns:
        'html':
            Settings page.

    """
    form_bb = BillbeeForm()
    form_up = UpdateForm()
    form_da = DashForm()
    if form_bb.validate_on_submit() and form_bb.bb_submit.data:
        bb_api_user = form_bb.bb_username.data
        bb_api_pw = form_bb.bb_password.data
        bb_api_key = form_bb.bb_apikey.data
        bbhandler = BbHandler(username=bb_api_user,
                              password=bb_api_pw,
                              apikey=bb_api_key)
        test_conn = bbhandler.test_connection()
        if not test_conn:
            flash('Verbindung zu Billbee ist fehlgeschlagen. Die Daten wurden nicht gespeichert')
        else:
            if current_user.is_authenticated:
                current_user.billbee_username = bb_api_user
                current_user.billbee_password = bb_api_pw
                current_user.billbee_apikey = bb_api_key
                db.session.commit()
                flash('Verbindung zu Billbee war erfolgreich und die Daten wurden gespeichert.')
    if form_up.validate_on_submit() and form_up.bb_update.data:
        print("up_save pressed and validated.")
        bbhandler = BbHandler()
        test_conn = bbhandler.test_connection()
        if not test_conn:
            flash('Verbindung zu Billbee ist fehlgeschlagen. Sind die richtigen Daten gespeichert?')
        else:

            dbhandler = DBHandler(username=MONGO_USER,
                                  password=MONGO_PW,
                                  dbname=MONGO_DBNAME)
            # Update MongoDB with the data gathered from Billbee
            customers = bbhandler.get_customers()
            if len(customers) > 0:
                dbhandler.updateCustomers(customers)
            time.sleep(2)
            articles = bbhandler.get_articles()
            if len(articles) > 0:
                dbhandler.updateArticles(articles)
            time.sleep(2)
            orders = bbhandler.get_orders()
            if len(orders) > 0:
                dbhandler.updateOrders(orders)
            flash('Update erfolgreich')
    if form_da.validate_on_submit() and form_da.da_submit.data:
        cfg_graph.font_size_axis = form_da.dash_fontsize_axis.data
        cfg_graph.font_size_legend = form_da.dash_fontsize_axis.data
        cfg_graph.margin_left = form_da.dash_margin_left.data
        cfg_graph.margin_right = form_da.dash_margin_right.data
        cfg_graph.margin_top = form_da.dash_margin_top.data
        cfg_graph.margin_bottom = form_da.dash_margin_bottom.data
        flash('Grapheinstellungen für diese Session gespeichert.')

    return render_template('main/einstellungen.html', title='Einstellungen', form=[form_bb, form_up, form_da])


@bp.route('/impressum')
def impressum():
    """Route to the impressum page.

    Catches the route '/impressum' and displays a static
    template.

    Returns:
        'html':
            Impressum page.

    """
    return render_template('main/impressum.html', title='Impressum')
