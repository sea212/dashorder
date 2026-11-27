from abc import ABCMeta, abstractmethod
from typing import List, Optional

__author__ = "Harald Heckmann"
__copyright__ = "Harald Heckmann, Thorsten Knoll"
__license__ = "proprietary"


# Abstract definition of DBHandler class
class AbstractDBHandler(object, metaclass=ABCMeta):
    """ DBHandler base class

    Every class that acts as the database handler module must implement this
    interface
    """
    @abstractmethod
    def updateCustomers(customers: List[dict], template: Optional[dict]) -> None:
        """ Update customers collection

        This function takes a list of customer dictionaries and inserts or
        updates the relevant values into the database

        Args:
            customers: List containing customer dictionaries
            template: Dictionary containing relevant keys and indizes for the database
        """

        raise NotImplementedError("updateCustomers(...) not implemented")

    @abstractmethod
    def updateArticles(products: List[dict], template: Optional[dict]) -> None:
        """ Update articles collection

        This function takes a list of product dictionaries and inserts or
        updates the relevant values into the database

        Args:
            articles: List containing product dictionaries
            template: Dictionary containing relevant keys and indizes for the database
        """

        raise NotImplementedError("updateCustomers(...) not implemented")

    @abstractmethod
    def updateOrders(orders: List[dict], template: Optional[dict]) -> None:
        """ Update orders collection

        This function takes a list of order dictionaries and inserts or
        updates the relevant values into the database

        Args:
            orders: List containing order dictionaries
            template: Dictionary containing relevant keys and indizes for the database
        """

        raise NotImplementedError("updateCustomers(...) not implemented")
