"""Billbee Handler.

This handler consists of only one class. All the requests to the Billbee API should be
done with an instance of this class.
"""
import logging
import time

import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from Dashorder.webapp.config import Config_Dev as cfg
from Dashorder.webapp.models import User


class BbHandler(object):
    """Billbee Handler Class.

    Handles the connection, authentication and the requests to the Billbee API.
    If the arguments are left out, the BbHander tries to get them from a local
    database (production: MySQL, development: SQLite).

    Args:
        username (str): Username from the Billbee API. Defaults to None.
        password (str): Password from the Billbee API. Defaults to None.
        apikey (str): API-key from the Billbee API. Defaults to None.

    Attributes:
        basic_auth (tuple): Holds the tuple (username, password).
        headers (dict): Dict with the Billbee API-key. Serves as http-header.
        get_billbee_data ((str, str, str)): Function for getting the Billbee credentials
            from a local Database.
        page_size (int): Holds the default pagesize of a Billbee request.
            Requests to the Billbee API are page based. The default is 50
            entries per page.

    """

    def __init__(self,
                 username: str = None,
                 password: str = None,
                 apikey: str = None) -> None:
        """Constructor.

        Sets the authentication parameters to connect to the Billbee API.
        """
        if username is not None and password is not None:
            self.basic_auth = (username, password)

        if apikey is not None:
            self.headers = {'X-Billbee-Api-Key': apikey}

        if username is None and password is None and apikey is None:
            username, password, apikey = self.get_billbee_data()
            self.basic_auth = (username, password)
            self.headers = {'X-Billbee-Api-Key': apikey}

        self.page_size = 50

    def get_customers(self) -> 'list':
        """Get customers and their ZIP-codes from Billbee.

        Requests the Billbee API for a list of all customer JSONs. Then an additional
        request for each customer is done to get her ZIP-code. The ZIP-code becomes
        an additional key-value pair in the customer JSON.

        For the JSON-structure of the customers, look into the documentation of
        the Billbee REST-API.

        Returns:
            'list':
                A list of dictionaries of the form

                [{<customer_json, 'Zip': '<ZIP-code>'}, {<customer_json, 'Zip': '<ZIP-code>'}, ...]

        Raises:
            HTTPError: When HTTP connection had an error.
            ConnectionError: Network problems.
            Timeout: Request had a timeout.
            RequestException: All other request errors.

        """
        page = 1
        result = []
        while True:
            payload = {'page': page, 'pageSize': self.page_size}
            try:
                customers = requests.get('https://app.billbee.io/api/v1/customers',
                                         auth=self.basic_auth,
                                         headers=self.headers,
                                         params=payload)
                customers.raise_for_status()
            except requests.exceptions.HTTPError as errh:
                logging.error("Http Error: {}".format(errh))
                return []
            except requests.exceptions.ConnectionError as errc:
                logging.error("Connection Error: {}".format(errc))
                return []
            except requests.exceptions.Timeout as errt:
                logging.error("Timeout Error: {}".format(errt))
                return []
            except requests.exceptions.RequestException as err:
                logging.error("Unknown Request Error: {}".format(err))
                return []

            customers_json = customers.json()['Data']
            for customer in customers_json:
                customer_id = customer['Id']
                payload = {'page': '0', 'pageSize': self.page_size}
                try:
                    customer_address = requests.get('https://app.billbee.io/api/v1/customers/'
                                                    + str(customer_id) + '/addresses/',
                                                    auth=self.basic_auth,
                                                    headers=self.headers,
                                                    params=payload)
                    customer_address.raise_for_status()
                except requests.exceptions.HTTPError as errh:
                    logging.error("Http Error: {}".format(errh))
                    return []
                except requests.exceptions.ConnectionError as errc:
                    logging.error("Connection Error: {}".format(errc))
                    return []
                except requests.exceptions.Timeout as errt:
                    logging.error("Timeout Error: {}".format(errt))
                    return []
                except requests.exceptions.RequestException as err:
                    logging.error("Unknown Request Error: {}".format(err))
                    return []
                customer_address_json = customer_address.json()['Data']
                customer_zip = customer_address_json[0]['Zip']
                customer.update({'Zip': customer_zip})
            result = result + customers_json
            if page == customers.json()['Paging']['TotalPages']:
                break
            page += 1
            time.sleep(1)

        logging.debug('Got {} customers from Billbee'.format(len(result)))
        return result

    def get_articles(self) -> 'list':
        """Get articles from Billbee.

        Requests the Billbee API for a list of all article JSONs and returns it.
        For the JSON-structure of the articles, look into the documentation of
        the Billbee API.

        Returns:
            'list':
                A list of dictionaries of the form

                [{<article_json}, {article_json}, ...]

        Raises:
            HTTPError: When HTTP connection had an error.
            ConnectionError: Network problems.
            Timeout: Request had a timeout.
            RequestException: All other request errors.

        """
        page = 1
        result = []
        # Loop over all pages
        while True:
            payload = {'page': page, 'pageSize': self.page_size}
            try:
                articles = requests.get('https://app.billbee.io/api/v1/products',
                                        auth=self.basic_auth,
                                        headers=self.headers,
                                        params=payload)
                articles.raise_for_status()
            except requests.exceptions.HTTPError as errh:
                logging.error("Http Error: {}".format(errh))
                return []
            except requests.exceptions.ConnectionError as errc:
                logging.error("Connection Error: {}".format(errc))
                return []
            except requests.exceptions.Timeout as errt:
                logging.error("Timeout Error: {}".format(errt))
                return []
            except requests.exceptions.RequestException as err:
                logging.error("Unknown Request Error: {}".format(err))
                return []

            result = result + articles.json()['Data']
            # Exit loop if total number of pages is reached
            if page == articles.json()['Paging']['TotalPages']:
                break
            page += 1
            time.sleep(1)

        logging.debug('Got {} articles from Billbee'.format(len(result)))
        return result

    def get_orders(self) -> 'list':
        """Get orders from Billbee.

        Requests the Billbee API for a list of all order JSONs and returns it.
        For the JSON-structure of the orders, look into the documentation of
        the Billbee API.

        Returns:
            'list':
                A list of dictionaries of the form

                [{<order_json}, {order_json}, ...]

        Raises:
            HTTPError: When HTTP connection had an error.
            ConnectionError: Network problems.
            Timeout: Request had a timeout.
            RequestException: All other request errors.

        """
        page = 1
        result = []
        # Loop over all pages
        while True:
            payload = {'page': page, 'pageSize': self.page_size}
            try:
                orders = requests.get('https://app.billbee.io/api/v1/orders',
                                      auth=self.basic_auth,
                                      headers=self.headers,
                                      params=payload)
                orders.raise_for_status()
            except requests.exceptions.HTTPError as errh:
                logging.error("Http Error: {}".format(errh))
                return []
            except requests.exceptions.ConnectionError as errc:
                logging.error("Connection Error: {}".format(errc))
                return []
            except requests.exceptions.Timeout as errt:
                logging.error("Timeout Error: {}".format(errt))
                return []
            except requests.exceptions.RequestException as err:
                logging.error("Unknown Request Error: {}".format(err))
                return []
            result = result + orders.json()['Data']
            # Exit loop if total number of pages is reached
            if page == orders.json()['Paging']['TotalPages']:
                break
            page += 1
            time.sleep(1)

        logging.debug('Got {} orders from Billbee'.format(len(result)))
        return result

    def test_connection(self) -> 'bool':
        """Testing the Billbee API.

        A single request to the customers API endpoint of Billbee gets executed.
        This tests the connection and authentification against the Billbee API.

        Returns:
            'bool':
                True if connection and authentification works.
                False if any of it fails.

        Raises:
            HTTPError: When HTTP connection had an error.
            ConnectionError: Network problems.
            Timeout: Request had a timeout.
            RequestException: All other request errors.

        """
        try:
            test_conn = requests.get('https://app.billbee.io/api/v1/customers',
                                     auth=self.basic_auth,
                                     headers=self.headers)
            test_conn.raise_for_status()
        except requests.exceptions.HTTPError as errh:
            logging.error("Http Error: {}".format(errh))
            return False
        except requests.exceptions.ConnectionError as errc:
            logging.error("Connection Error: {}".format(errc))
            return False
        except requests.exceptions.Timeout as errt:
            logging.error("Timeout Error: {}".format(errt))
            return False
        except requests.exceptions.RequestException as err:
            logging.error("Unknown Request Error: {}".format(err))
            return False
        return True

    def get_billbee_data(self) -> 'tuple':
        """Get the Billbee API credentials.

        This function does not request the Billbee API. Instead the
        local database (production: MySQL, development: SQLite) is queried
        for the users own Billbee API username, password and API-key.

        Right now, only the credentials of user [0] in the database are queried.
        To make this multiuser compatible, a rework is needed.

        Returns:
            ('str', 'str', 'str'):
                Returns a tuple with username, password, apikey.

        """
        engine = create_engine(cfg.SQLALCHEMY_DATABASE_URI)
        session = Session(engine)

        result = session.query(User).filter(User.username == 'thorsten').all()
        bb_apikey = result[0].billbee_apikey
        bb_username = result[0].billbee_username
        bb_password = result[0].billbee_password
        session.close()

        return bb_username, bb_password, bb_apikey

    def get_customer_names(self) -> 'dict':
        """Get ids and names of customers from Billbee.

        Requests the Billbee API for a list of customer JSONs. Then extracts the
        ids and names to return them as a dictionary.

        Returns:
            'dict':
                A dictionary of the form: {'<customer_id>', '<customer_name>'}.

        Raises:
            HTTPError: When HTTP connection had an error.
            ConnectionError: Network problems.
            Timeout: Request had a timeout.
            RequestException: All other request errors.

        """
        page = 1
        result = {}
        while True:
            payload = {'page': page, 'pageSize': self.page_size}
            try:
                customers = requests.get('https://app.billbee.io/api/v1/customers',
                                         auth=self.basic_auth,
                                         headers=self.headers,
                                         params=payload)
                customers.raise_for_status()
            except requests.exceptions.HTTPError as errh:
                logging.error("Http Error: {}".format(errh))
                return {}
            except requests.exceptions.ConnectionError as errc:
                logging.error("Connection Error: {}".format(errc))
                return {}
            except requests.exceptions.Timeout as errt:
                logging.error("Timeout Error: {}".format(errt))
                return {}
            except requests.exceptions.RequestException as err:
                logging.error("Unknown Request Error: {}".format(err))
                return {}

            customers_json = customers.json()['Data']
            for customer in customers_json:
                customer_id = customer['Id']
                customer_name = customer['Name']
                result[customer_id] = customer_name
            if page == customers.json()['Paging']['TotalPages']:
                break
            page += 1
            time.sleep(1)

        logging.debug('Got {} customers from Billbee'.format(len(result)))
        return result


def main():
    """Entry point: Main function.

    Calls all functions to simple test them.
    Prints out the data to the console.
    In production this main shall never be called.
    """
    logging.basicConfig(filename='BBHandler.log', level=logging.DEBUG,
                        format='[%(name)s] %(asctime)s - %(levelname)s - %(message)s')
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    bb_handler = BbHandler()
    print("----------")
    print("CUSTOMERS:")
    print("----------")
    customers = bb_handler.get_customers()
    # print(json.dumps(customers, indent=4))
    print(len(customers))

    print("----------")
    print("ARTICLES:")
    print("----------")
    articles = bb_handler.get_articles()
    # print(json.dumps(articles, indent=4))
    print(len(articles))

    print("----------")
    print("ORDERS:")
    print("----------")
    orders = bb_handler.get_orders()
    # print(json.dumps(orders, indent=4))
    print(len(orders))


if __name__ == "__main__":

    main()
