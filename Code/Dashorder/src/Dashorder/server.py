"""This module is a standalone server for regular, automatic updates from
Billbee to DashOrder.

The server must be started in a project's python environment and should run continuos.
The function 'update_all' is called every 15 minutes by
a scheduler. New instances of BbHandler and DBHandler are created with
every call of the function. Therefore if the Billbee credentials
have changed inbetween the 15 minutes, the new credentials
will be used. The MongoDB credentials for creating the DBHandler are taken from a config
file in the config-package.

The server logs are stored in 'server.log'. The file resides in the path of the
caller.
"""
import logging
import sched
import time

from Dashorder.config.config import (  # isort:skip
    MONGO_DBNAME,
    MONGO_PW,
    MONGO_USER
)

logging.basicConfig(filename='server.log', level=logging.DEBUG,
                    format='[%(name)s] %(asctime)s - %(levelname)s - %(message)s')
logging.getLogger("urllib3").setLevel(logging.WARNING)

from Dashorder.billbee.bbhandler import BbHandler  # noqa: E402, F401 isort:skip
from Dashorder.db.dbhandler import DBHandler  # noqa: E402, F401 isort:skip

s = sched.scheduler(time.time, time.sleep)

logging.info('Server started')


def update_all():
    """Updates the data from Billbee to DashOrder.

    The function gets called by a scheduler every 15 minutes.

    """
    # Init the handlers every time the function is called
    bbhandler = BbHandler()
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

    logging.info('Billbee to mongo update done.')

    # Set timer again
    s.enter(50, 0, update_all)


s.enter(50, 0, update_all)
# s.run()
