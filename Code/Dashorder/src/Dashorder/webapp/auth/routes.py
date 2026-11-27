"""Defines the URL routing for the auth subpackage.

In flask all reachable URLs are defined through decorators.
This file defines the URL routes for 'login' and 'logout'
of a DashOrder user on the website.

The decorated routing functions contain the logic for what should
happen when the route gets called over HTTP (from a client browser).
In most cases this leads to a return a dynmic created html page via
the flask function 'render_template()'.
"""
from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from werkzeug.urls import url_parse

from Dashorder.webapp.auth import bp
from Dashorder.webapp.auth.forms import LoginForm
from Dashorder.webapp.models import User


@bp.route('/login', methods=['GET', 'POST'])
def login():
    """Route to the Login page.

    Catches the route '/login', displays the Login page and
    validates the users input when the submit buttons is clicked.
    The contained logic redirects the user to his page of choice
    after a succesfull login.

    Returns:
        'html':
            Login page or redirected page.

    """
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Ungültiger Benutzer oder Passwort')
            return redirect(url_for('auth.login'))
        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get('next')
        if not next_page or url_parse(next_page).netloc != '':
            next_page = url_for('main.index')
        return redirect(next_page)
    return render_template('auth/login.html', title='Sign In', form=form)


@bp.route('/logout')
def logout():
    """Route to the Logout page.

    Catches the route '/logout' and logs the user out of the website.
    After logout the user gets redirected to the main webpage.

    Returns:
        'html':
            Redirection to the main webpage.

    """
    logout_user()
    return redirect(url_for('main.index'))
