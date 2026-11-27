""" An abstraction layer for the database

The statistics module delivers functions to evaluate data stored in the database.
"""

import logging
from typing import Callable, List, Union

from Dashorder.config.config import div_tree
from Dashorder.db.dbhandler import DBHandler


class Statistics(object):
    """ Statistics

    This class uses one main function to evaluate statements. It traverses a decision tree,
    caluclates the desired information and generates appropriate output data, for
    example a graph.
    """
    slots = ['__weakref__', 'dbhandler', '_zin', '_pro', '_sho', '__shoKan', 'evaluate']

    def __init__(self, db_username: str = None, db_password: str = None,
                 db_ip: str = None, db_port: int = None, db_name: str = 'maldaner') -> None:
        """ Initialize Statistics object.

        Define the parameters required to establish a connection to the database.

        Args:
            db_username:    The mongodb user used during authentication. This parameter is ignored
                            if the database disabled authentication.
            db_password:    The mongodb for the user specified in ``db_username``. This parameter is ignored
                            if the database disabled authentication.
            db_ip:          The ip address used to establish a connection to mongodb defaults to "localhost"
            db_port:        The port address used to establish a connection to mongodb. defaults to "27017"
            db_name:        The name of the database to connect to.
        """

        # Connect to mongodb
        self.dbhandler = DBHandler(username=db_username, password=db_password,
                                   ip=db_ip, port=db_port, dbname=db_name)

    def __shoKan(self, xvalues: List[Union[int, str]], ychoice: str,
                 gchoice: str, gvalues: List[Union[int, str]]) -> List[dict]:
        """ Generate graphs for shops, regarding the customer count.

        This is a helper function called by the ``_sho`` function to evaluate data
        regarding shops, where the y-axis contains the number of customers.

        Args:
            xvalues: Relevant shops on x-axis.
            ychoice: Data type on y-axis (must be "KAN", will be removed in the future)
            gchoice: Data type as graph (for example products as "PRO")
            gvalues: Limitation of graphs (for example which products shall be considered)

        Returns:
            An appropriate list containing information to depict a plotly graph (see below at function ``evaluate``)
        """

        if gchoice == 'PRO':
            orders = self.dbhandler.getOrdersMultiFilter(articles=gvalues, shops=xvalues, sort=['a', 's', 'c'])
            items = self.dbhandler.getArticlesByIds(gvalues)
            item_to_name = {product['Id']: product['Title'][0]['Text'] for product in items}
            itemkey = 'ArticleId'
        elif gchoice == 'KAT':
            orders = self.dbhandler.getOrdersContainingCategories(gvalues, shops=xvalues, sort=['cat', 's', 'c'])
            items = self.dbhandler.getCategoriesByIds(gvalues)
            item_to_name = {category['Id']: category['Name'] for category in items}
            itemkey = 'CategoryId'
        elif gchoice == 'TAG':
            orders = self.dbhandler.getOrdersContainingTags(gvalues, shops=xvalues, sort=['t', 's', 'c'])
            items = self.dbhandler.getTagsByIds(gvalues)
            item_to_name = {tag['_id']: tag['Name'] for tag in items}
            itemkey = 'TagId'
        elif gchoice == 'ALL':
            orders = self.dbhandler.getOrdersMultiFilter(shops=xvalues, sort=['s', 'c'])

        shops = self.dbhandler.getShopsByIds(xvalues)
        shop_to_name = {shop['BillbeeShopId']: shop['BillbeeShopName'] for shop in shops}
        type = div_tree['SHO'][ychoice][gchoice]['type']
        xvals = []
        yvals = []
        result = []
        lastitem = ''
        lastshop = ''
        lastcustomer = ''

        for order in orders:
            if gchoice != 'ALL' and lastitem != order[itemkey]:
                if xvals and yvals:
                    result.append({
                        'labels' if type == 'pie' else 'x': xvals,
                        'values' if type == 'pie' else 'y': yvals,
                        'type': type,
                        'name': item_to_name[lastitem]
                    })
                    xvals = []
                    yvals = []

                lastitem = order[itemkey]
                lastshop = ''

            if lastshop != order['ShopId']:
                lastshop = order['ShopId']
                lastcustomer = ''
                xvals.append(shop_to_name[lastshop])
                yvals.append(0)

            if lastcustomer != order['CustomerId']:
                lastcustomer = order['CustomerId']
                yvals[-1] += 1

        result.append({
            'labels' if type == 'pie' else 'x': xvals,
            'values' if type == 'pie' else 'y': yvals,
            'type': type,
            'name': 'ALL' if gchoice == 'ALL' else item_to_name[lastitem]
        })

        if len(result) == 1 and len(xvalues) != 1 and type != 'pie':
            result[0]['labels'] = result[0]['x']
            result[0]['values'] = result[0]['y']
            result[0]['type'] = 'pie'
            del result[0]['x']
            del result[0]['y']

        return result

    def _sho(self, xvalues: List[Union[int, str]], ychoice: str, gchoice: str,
             gvalues: List[Union[int, str]]) -> List[dict]:
        """ Generate graphs for shops.

        This is a helper function called by the ``evaluate`` function to evaluate data
        regarding shops. It creates valid and apropriate graphs containing shops at the x-axis.

        Args:
            xvalues: Relevant shops on x-axis.
            ychoice: Data type on y-axis (for example revenue as "UMS")
            gchoice: Data type as graph (for example products as "PRO")
            gvalues: Limitation of graphs (for example which products shall be considered)

        Returns:
            An appropriate list containing information to depict a plotly graph (see below at function ``evaluate``)
        """

        if ychoice == 'KAN':
            return self.__shoKan(xvalues, ychoice, gchoice, gvalues)

        if gchoice == 'PRO':
            data = self.dbhandler.getOrdersMultiFilter(shops=xvalues, articles=gvalues, sort=['a', 's'])
            items = self.dbhandler.getArticlesByIds(gvalues)
            item_to_name = {product['Id']: product['Title'][0]['Text'] for product in items}
            itemkey = 'ArticleId'
        elif gchoice == 'KUN':
            if ychoice == 'BAN':
                data = self.dbhandler.getOrdersMultiFilter(shops=xvalues, customers=gvalues,
                                                           sort=['c', 's'], unwind=False)
            else:
                data = self.dbhandler.getOrdersMultiFilter(shops=xvalues, customers=gvalues, sort=['c', 's'])

            items = self.dbhandler.getCustomersByIds(gvalues)
            item_to_name = {customer['Id']: customer['Id'] for customer in items}
            itemkey = 'CustomerId'
        elif gchoice == 'TAG':
            data = self.dbhandler.getOrdersContainingTags(gvalues, shops=xvalues, sort=['t', 's'])
            items = self.dbhandler.getTagsByIds(gvalues)
            item_to_name = {tag['_id']: tag['Name'] for tag in items}
            itemkey = 'TagId'
        elif gchoice == 'KAT':
            data = self.dbhandler.getOrdersContainingCategories(gvalues, shops=xvalues, sort=['cat', 's'])
            items = self.dbhandler.getCategoriesByIds(gvalues)
            item_to_name = {category['Id']: category['Name'] for category in items}
            itemkey = 'CategoryId'
        elif gchoice == 'ALL':
            if ychoice == 'BAN':
                data = self.dbhandler.getOrdersMultiFilter(shops=xvalues, customers=gvalues, sort=['s'], unwind=False)
            else:
                data = self.dbhandler.getOrdersMultiFilter(shops=xvalues, customers=gvalues, sort=['s'])

            itemkey = 'ShopId'

        shops = self.dbhandler.getShopsByIds(xvalues)
        shop_to_name = {shop['BillbeeShopId']: shop['BillbeeShopName'] for shop in shops}
        xvals = []
        yvals = []
        result = []
        type = div_tree['SHO'][ychoice][gchoice]['type']
        lastitem = ''

        for dataset in data:
            if dataset[itemkey] != lastitem and gchoice != 'ALL':
                if xvals and yvals:
                    result.append({
                        'labels' if type == 'pie' else 'x': xvals,
                        'values' if type == 'pie' else 'y': yvals,
                        'type': type,
                        'name': item_to_name[lastitem]
                    })
                    xvals = []
                    yvals = []

                lastitem = dataset[itemkey]

            if not len(xvals) or xvals[-1] != shop_to_name[dataset['ShopId']]:
                xvals.append(shop_to_name[dataset['ShopId']])

                if ychoice == 'UMS':
                    yvals.append(dataset['Price'])
                elif ychoice == 'BAN':
                    yvals.append(1)

            elif xvals[-1] == shop_to_name[dataset['ShopId']]:
                if ychoice == 'UMS':
                    yvals[-1] += dataset['Price']
                elif ychoice == 'BAN':
                    yvals[-1] += 1

        result.append({
            'labels' if type == 'pie' else 'x': xvals,
            'values' if type == 'pie' else 'y': yvals,
            'type': type,
            'name': 'ALL' if gchoice == 'ALL' else item_to_name[lastitem]
        })

        if len(result) == 1 and len(xvalues) != 1 and type != 'pie':
            result[0]['labels'] = result[0]['x']
            result[0]['values'] = result[0]['y']
            result[0]['type'] = 'pie'
            del result[0]['x']
            del result[0]['y']

        return result

    def _pro(self, xvalues: List[Union[int, str]], ychoice: str, gchoice: str,
             gvalues: List[Union[int, str]]) -> List[dict]:
        """ Generate graphs for products.

        This is a helper function called by the ``evaluate`` function to evaluate data
        regarding products. It creates valid and apropriate graphs containing products at the x-axis.

        Args:
            xvalues: Relevant products on x-axis.
            ychoice: Data type on y-axis (for example revenue as "UMS")
            gchoice: Data type as graph (for example categories as "KAT")
            gvalues: Limitation of graphs (for example which categories shall be considered)

        Returns:
            An appropriate list containing information to depict a plotly graph (see below at function ``evaluate``).
        """

        if gchoice == 'SHO':
            data = self.dbhandler.getOrdersMultiFilter(articles=xvalues, shops=gvalues, sort=['s', 'a'])
            items = self.dbhandler.getShopsByIds(gvalues)
            item_to_name = {shop['BillbeeShopId']: shop['BillbeeShopName'] for shop in items}
            itemkey = 'ShopId'
        elif gchoice == 'KUN':
            data = self.dbhandler.getOrdersMultiFilter(articles=xvalues, customers=gvalues, sort=['c', 'a'])
            items = self.dbhandler.getCustomersByIds(gvalues)
            item_to_name = {customer['Id']: customer['Id'] for customer in items}
            itemkey = 'CustomerId'
        elif gchoice == 'ALL':
            data = self.dbhandler.getOrdersMultiFilter(articles=xvalues, sort=['a'])
            itemkey = 'ArticleId'

        products = self.dbhandler.getArticlesByIds(xvalues)
        product_to_name = {product['Id']: product['Title'][0]['Text'] for product in products}
        xvals = []
        yvals = []
        result = []
        type = div_tree['PRO'][ychoice][gchoice]['type']
        lastitem = ''

        for dataset in data:
            if dataset[itemkey] != lastitem and gchoice != 'ALL':
                if xvals and yvals:
                    result.append({
                        'labels' if type == 'pie' else 'x': xvals,
                        'values' if type == 'pie' else 'y': yvals,
                        'type': type,
                        'name': item_to_name[lastitem]
                    })
                    xvals = []
                    yvals = []

                lastitem = dataset[itemkey]

            if not len(xvals) or xvals[-1] != product_to_name[dataset['ArticleId']]:
                xvals.append(product_to_name[dataset['ArticleId']])

                if ychoice == 'UMS':
                    yvals.append(dataset['Price'])
                elif ychoice == 'BAN':
                    yvals.append(1)

            elif xvals[-1] == product_to_name[dataset['ArticleId']]:
                if ychoice == 'UMS':
                    yvals[-1] += dataset['Price']
                elif ychoice == 'BAN':
                    yvals[-1] += 1

        result.append({
            'labels' if type == 'pie' else 'x': xvals,
            'values' if type == 'pie' else 'y': yvals,
            'type': type,
            'name': 'ALL' if gchoice == 'ALL' else item_to_name[lastitem]
        })

        if len(result) == 1 and len(xvalues) != 1 and type != 'pie':
            result[0]['labels'] = result[0]['x']
            result[0]['values'] = result[0]['y']
            result[0]['type'] = 'pie'
            del result[0]['x']
            del result[0]['y']

        return result

    def _zin(self, ychoice: str, gchoice: str, gvalues: List[Union[int, str]], orderfunc: Callable,
             itemfunc: Union[Callable, None], order_itemkey: str, item_key: str, item_evalname: str) -> List[dict]:
        """ Generate graphs for a time interval.

        This is a helper function called by the ``evaluate`` function to evaluate data
        for a time interval. It creates valid and apropriate graphs containing dates at the x-axis.

        Args:
            ychoice:        Data type on y-axis (for example revenue as "UMS")
            gchoice:        Data type as graph (for example categories as "KAT")
            gvalues:        Limitation of graphs (for example which categories shall be considered)
            orderfunc:      Function used to retrieve (filtered and sorted) orders
            itemfunc:       Function used to retrieve information for the graph type defined in ``gchoice``
            order_itemkey:  Key used to retrieve the ID (regarding the item defined in ``gchoice``) from the orders
            item_key:       Key used to retrieve the ID from the items fetched by ``itemfunc``
            item_evalname:  Used to retrieve a representative name of the item in question from the orders.
                            Must be specified in dict-like value access notation (for example "['Name']")

        Returns:
            An appropriate list containing information to depict a plotly graph (see below at function ``evaluate``).
        """

        # Get orders and relevant items from database
        orders = orderfunc(gvalues)
        item = itemfunc(gvalues) if itemfunc is not None else None
        result = []
        # TODO: next() without ExceptionHandling (empty list, end of list) is dangerous!
        lastitem = next(item) if item is not None else None
        dates = []
        sales = []

        # For each item, accumulate the revenue in total or per day
        for order in orders:
            if gchoice != 'ALL' and lastitem[item_key] != order[order_itemkey]:
                result.append({
                    'x': dates,
                    'y': sales,
                    'type': div_tree['ZIN'][ychoice][gchoice]['type'],
                    'name': 'ALL' if gchoice == 'ALL' else eval('lastitem' + item_evalname)
                })
                dates = []
                sales = []
                lastitem = next(item)

            if not len(dates):
                dates.append(order['CreatedAt'])

                if ychoice in ['BAN', 'BAT']:
                    sales.append(1)
                else:
                    if gchoice == 'ALL':
                        sales.append(order['TotalCost'] - order['ShippingCost'])
                    else:
                        sales.append(order['Price'])
            elif dates[-1] != order['CreatedAt']:
                dates.append(order['CreatedAt'])

                # Accumulate in total
                if ychoice == 'UMS':
                    if gchoice == 'ALL':
                        price = order['TotalCost'] - order['ShippingCost']
                    else:
                        price = order['Price']
                    sales.append(sales[-1] + price)
                # Accumulate per day
                elif ychoice == 'UMT':
                    if gchoice == 'ALL':
                        price = order['TotalCost'] - order['ShippingCost']
                    else:
                        price = order['Price']
                    sales.append(price)
                elif ychoice == 'BAN':
                    sales.append(sales[-1] + 1)
                elif ychoice == 'BAT':
                    sales.append(1)
            else:
                if ychoice in ['BAN', 'BAT']:
                    sales[-1] += 1
                else:
                    if gchoice == 'ALL':
                        price = order['TotalCost'] - order['ShippingCost']
                    else:
                        price = order['Price']

                    sales[-1] += price

        result.append({
            'x': dates,
            'y': sales,
            'type': div_tree['ZIN'][ychoice][gchoice]['type'],
            'name': 'ALL' if gchoice == 'ALL' else eval('lastitem' + item_evalname)
        })

        return result

    def evaluate(self, xchoice: str, xvalues: List, ychoice: str, yvalues: List,
                 gchoice: str, gvalues: List) -> List[dict]:
        """ Generate graphs.

        This function receives a code and constraints, from which it creates valid and apropriate graphs.
        The codes are stored in the paramters ``xchoice``, ``ychoice`` and ``gchoice``.
        Available codes can be inspected in the project under ``config/config.py``.

        Args:
            xchoice: Data type on x-axis (for example time "ZIN", products "PRO", shops "SHO", etc.)
            xvalues: Constraint the data to be regarded for the x-axis (empty list for no constraints)
            ychoice: Data type on y-axis (for example revenues "UMS", unique customers daily "NKT", etc.)
            ychoice: Constraint the data to be regarded for the y-axis (empty list for no constraints)
            gchoice: Data type as graph (for example products as "PRO", shops as "SHO", categories as "KAT", etc.)
            gvalues: Limitation of graphs (for example which products shall be considered)

        Returns:
            An appropriate list containing information to depict a plotly graph. The keys within the
            dictionaries inside the list can differ in their names. To know which keys can be output
            by this function, check the file ``config/config.py`` in this project to see the graph
            types and then lookup the format on the official plotly documentation at
            `<https://plot.ly/python/reference/>`_.
        """
        # TODO: Many parts repeat (especially for PLZ), source them out

        result = [{'x': [1, 2, 3, 4], 'y': [1, 2, 3, 4], 'type': 'line', 'name': 'dummy'}]

        if xchoice == 'ZIN':
            if ychoice in ['BAN', 'BAT', 'UMS', 'UMT']:
                if gchoice == 'ALL':
                    result = self._zin(
                        ychoice, gchoice, gvalues,
                        self.dbhandler.getOrdersByIds,
                        None, '', '', ''
                    )
                if gchoice == 'PRO':
                    result = self._zin(
                        ychoice, gchoice, gvalues,
                        self.dbhandler.getOrdersContainingArticles,
                        self.dbhandler.getArticlesByIds,
                        'ArticleId', 'Id', '["Title"][0]["Text"]'
                    )
                elif gchoice == 'SHO':
                    result = self._zin(
                        ychoice, gchoice, gvalues,
                        self.dbhandler.getOrdersContainingShops,
                        self.dbhandler.getShopsByIds,
                        'ShopId', 'BillbeeShopId', '["BillbeeShopName"]'
                    )
                elif gchoice == 'TAG':
                    result = self._zin(
                        ychoice, gchoice, gvalues,
                        self.dbhandler.getOrdersContainingTags,
                        self.dbhandler.getTagsByIds,
                        'TagId', '_id', '["Name"]'
                    )
                elif gchoice == 'KAT':
                    result = self._zin(
                        ychoice, gchoice, gvalues,
                        self.dbhandler.getOrdersContainingCategories,
                        self.dbhandler.getCategoriesByIds,
                        'CategoryId', 'Id', '["Name"]'
                    )
                elif gchoice == 'KUN':
                    result = self._zin(
                        ychoice, gchoice, gvalues,
                        self.dbhandler.getOrdersContainingCustomers,
                        self.dbhandler.getCustomersByIds,
                        'CustomerId', 'Id', '["Id"]'
                    )
                elif gchoice == 'PLZ':
                    # Get orders and categories from database
                    if ychoice in ['BAN', 'BAT']:
                        orders = self.dbhandler.getOrdersContainingZips(gvalues, unwind=False)
                    else:
                        orders = self.dbhandler.getOrdersContainingZips(gvalues)

                    if not gvalues:
                        gvalues = [str(i) for i in range(10)]

                    zipdict = {}
                    for value in gvalues:
                        zipdict[value] = {
                            'x': [],
                            'y': [],
                            'type': div_tree[xchoice][ychoice][gchoice]['type'],
                            'name': value
                        }

                    # TODO: swap out into function
                    # For each zip, accumulate the revenue in total or per day
                    for order in orders:
                        for value in zipdict:
                            if order['Zip'].startswith(value):
                                if not len(zipdict[value]['x']):
                                    zipdict[value]['x'].append(order['CreatedAt'])

                                    if ychoice in ['BAN', 'BAT']:
                                        zipdict[value]['y'].append(1)
                                    else:
                                        zipdict[value]['y'].append(order['Price'])
                                elif zipdict[value]['x'][-1] != order['CreatedAt']:
                                    zipdict[value]['x'].append(order['CreatedAt'])

                                    # Accumulate in total
                                    if ychoice == 'UMS':
                                        zipdict[value]['y'].append(
                                            zipdict[value]['y'][-1] + order['Price']
                                        )
                                    # Accumulate per day
                                    elif ychoice == 'UMT':
                                        zipdict[value]['y'].append(order['Price'])
                                    elif ychoice == 'BAN':
                                        zipdict[value]['y'].append(
                                            zipdict[value]['y'][-1] + 1
                                        )
                                    elif ychoice == 'BAT':
                                        zipdict[value]['y'].append(1)
                                else:
                                    if ychoice in ['BAN', 'BAT']:
                                        zipdict[value]['y'][-1] += 1
                                    else:
                                        zipdict[value]['y'][-1] += order['Price']

                    result = [zipdict[val] for val in zipdict]

            elif ychoice in ['NKA', 'NKT']:
                if gchoice == 'SHO':
                    orders = self.dbhandler.getOrdersMultiFilter(shops=gvalues, sort=['s', 'd', 'c'])
                    items = self.dbhandler.getShopsByIds(gvalues)
                    item_to_name = {shop['BillbeeShopId']: shop['BillbeeShopName'] for shop in items}
                    itemkey = 'ShopId'
                elif gchoice == 'ALL':
                    orders = self.dbhandler.getOrdersMultiFilter(sort=['d', 'c'])
                elif gchoice == 'PLZ':
                    orders = self.dbhandler.getOrdersContainingZips(gvalues)
                    zipdict = {}

                    for value in gvalues if gvalues else [str(i) for i in range(10)]:
                        zipdict[value] = {
                            'x': [],
                            'y': [],
                            'type': div_tree[xchoice][ychoice][gchoice]['type'],
                            'name': value,
                            'customerindex': {}
                        }
                else:
                    return result

                result = []

                if gchoice != 'PLZ':
                    type = div_tree[xchoice][ychoice][gchoice]['type']
                    xvals = []
                    yvals = []
                    lastitem = ''
                    lastdate = ''
                    customerindex = {}  # faster to check if item is in dict than in list

                    for order in orders:
                        if gchoice != 'ALL' and lastitem != order[itemkey]:
                            if xvals and yvals:
                                result.append({
                                    'x': xvals,
                                    'y': yvals,
                                    'type': type,
                                    'name': item_to_name[lastitem]
                                })
                                xvals = []
                                yvals = []

                            lastitem = order[itemkey]
                            customerindex = {}

                        if lastdate != order['CreatedAt']:
                            lastdate = order['CreatedAt']
                            xvals.append(lastdate)

                            if not len(yvals):
                                yvals.append(0)
                            else:
                                if ychoice == 'NKA':
                                    yvals.append(yvals[-1])
                                else:
                                    yvals.append(0)

                        if order['CustomerId'] not in customerindex:
                            customerindex[order['CustomerId']] = True
                            yvals[-1] += 1

                    result.append({
                        'x': xvals,
                        'y': yvals,
                        'type': type,
                        'name': 'ALL' if gchoice == 'ALL' else item_to_name[lastitem]
                    })

                else:
                    # TODO: Swap out into function
                    for order in orders:
                        for value in zipdict:
                            customerindex = zipdict[value]['customerindex']
                            if order['CustomerId'] in customerindex or not order['Zip'].startswith(value):
                                continue

                            if not len(zipdict[value]['x']):
                                zipdict[value]['x'].append(order['CreatedAt'])
                                zipdict[value]['y'].append(1)
                            elif zipdict[value]['x'][-1] != order['CreatedAt']:
                                zipdict[value]['x'].append(order['CreatedAt'])

                                # Accumulate in total
                                if ychoice == 'NKA':
                                    zipdict[value]['y'].append(zipdict[value]['y'][-1] + 1)
                                # Accumulate per day
                                else:
                                    zipdict[value]['y'].append(1)
                            else:
                                zipdict[value]['y'][-1] += 1

                            customerindex[order['CustomerId']] = True

                    for val in zipdict:
                        del zipdict[val]['customerindex']
                        result.append(zipdict[val])

        elif xchoice == 'PRO':
            if ychoice in ['UMS', 'BAN']:
                if gchoice in ['SHO', 'KUN', 'ALL']:
                    result = self._pro(xvalues, ychoice, gchoice, gvalues)
                elif gchoice == 'PLZ':
                    # Get orders and categories from database
                    orders = self.dbhandler.getOrdersContainingZips(gvalues, sort=['a'])
                    products = self.dbhandler.getArticlesByIds(xvalues)
                    product_to_name = {product['Id']: product['Title'][0]['Text'] for product in products}

                    if not gvalues:
                        gvalues = [str(i) for i in range(10)]

                    type = div_tree[xchoice][ychoice][gchoice]['type']
                    zipdict = {}

                    for value in gvalues:
                        zipdict[value] = {
                            'x': [],
                            'y': [],
                            'type': type,
                            'name': value
                        }

                    # TODO: swap out into function
                    # For each zip, accumulate the revenue in total or per day
                    for order in orders:
                        # TODO: replace try/except by appropriate article id filter in getOrdersContainingZips(...)
                        try:
                            for value in zipdict:
                                if order['Zip'].startswith(value):
                                    if not len(zipdict[value]['x']):
                                        zipdict[value]['x'].append(product_to_name[order['ArticleId']])

                                        if ychoice == 'BAN':
                                            zipdict[value]['y'].append(1)
                                        elif ychoice == 'UMS':
                                            zipdict[value]['y'].append(order['Price'])
                                    elif zipdict[value]['x'][-1] != product_to_name[order['ArticleId']]:
                                        zipdict[value]['x'].append(product_to_name[order['ArticleId']])

                                        # Accumulate in total
                                        if ychoice == 'UMS':
                                            zipdict[value]['y'].append(order['Price'])
                                        elif ychoice == 'BAN':
                                            zipdict[value]['y'].append(1)
                                    else:
                                        if ychoice == 'BAN':
                                            zipdict[value]['y'][-1] += 1
                                        elif ychoice == 'UMS':
                                            zipdict[value]['y'][-1] += order['Price']
                        except KeyError:
                            continue

                    # Convert to pie chart
                    if len(zipdict) == 1 and len(xvalues) != 1 and type != 'pie':
                        zipdict[value]['labels'] = zipdict[value]['x']
                        zipdict[value]['values'] = zipdict[value]['y']
                        zipdict[value]['type'] = 'pie'
                        del zipdict[value]['x']
                        del zipdict[value]['y']

                    result = [zipdict[val] for val in zipdict]

            elif ychoice == 'KAN':
                if gchoice == 'SHO':
                    orders = self.dbhandler.getOrdersMultiFilter(articles=xvalues, shops=gvalues, sort=['s', 'a', 'c'])
                    items = self.dbhandler.getShopsByIds(gvalues)
                    item_to_name = {shop['BillbeeShopId']: shop['BillbeeShopName'] for shop in items}
                elif gchoice == 'ALL':
                    orders = self.dbhandler.getOrdersMultiFilter(articles=xvalues, sort=['a', 'c'])
                elif gchoice == 'PLZ':
                    orders = self.dbhandler.getOrdersContainingZips(gvalues, sort=['a'])
                    zipdict = {}

                    for value in gvalues if gvalues else [str(i) for i in range(10)]:
                        zipdict[value] = {
                            'x': [],
                            'y': [],
                            'type': div_tree[xchoice][ychoice][gchoice]['type'],
                            'name': value,
                            'customerindex': {}
                        }
                else:
                    return result

                result = []
                type = div_tree[xchoice][ychoice][gchoice]['type']
                products = self.dbhandler.getArticlesByIds(xvalues)
                product_to_name = {product['Id']: product['Title'][0]['Text'] for product in products}

                if gchoice != 'PLZ':
                    xvals = []
                    yvals = []
                    result = []
                    lastshop = ''
                    lastarticle = ''
                    lastcustomer = ''

                    for order in orders:
                        if gchoice != 'ALL' and lastshop != order['ShopId']:
                            if xvals and yvals:
                                result.append({
                                    'labels' if type == 'pie' else 'x': xvals,
                                    'values' if type == 'pie' else 'y': yvals,
                                    'type': type,
                                    'name': item_to_name[lastshop]
                                })
                                xvals = []
                                yvals = []

                            lastshop = order['ShopId']
                            lastarticle = ''

                        if lastarticle != order['ArticleId']:
                            lastarticle = order['ArticleId']
                            lastcustomer = ''
                            xvals.append(product_to_name[lastarticle])
                            yvals.append(0)

                        if lastcustomer != order['CustomerId']:
                            lastcustomer = order['CustomerId']
                            yvals[-1] += 1

                    result.append({
                        'labels' if type == 'pie' else 'x': xvals,
                        'values' if type == 'pie' else 'y': yvals,
                        'type': type,
                        'name': 'ALL' if gchoice == 'ALL' else item_to_name[lastshop]
                    })
                else:
                    # TODO: swap out into function
                    # For each zip, accumulate the total customer count per article
                    for order in orders:
                        # TODO: replace try/except by appropriate article id filter in getOrdersContainingZips(...)
                        try:
                            for value in zipdict:
                                customerindex = zipdict[value]['customerindex']

                                if order['Zip'].startswith(value):
                                    if not len(zipdict[value]['x']):
                                        zipdict[value]['x'].append(product_to_name[order['ArticleId']])
                                        zipdict[value]['y'].append(1)
                                        customerindex[order['CustomerId']] = True
                                    else:
                                        if zipdict[value]['x'][-1] != product_to_name[order['ArticleId']]:
                                            zipdict[value]['x'].append(product_to_name[order['ArticleId']])
                                            zipdict[value]['y'].append(0)
                                            customerindex.clear()

                                        if order['CustomerId'] not in customerindex:
                                            zipdict[value]['y'][-1] += 1
                                            customerindex[order['CustomerId']] = True

                        except KeyError:
                            continue

                    for val in zipdict:
                        del zipdict[val]['customerindex']
                        result.append(zipdict[val])

                if len(result) == 1 and len(xvalues) != 1 and type != 'pie':
                    result[0]['labels'] = result[0]['x']
                    result[0]['values'] = result[0]['y']
                    result[0]['type'] = 'pie'
                    del result[0]['x']
                    del result[0]['y']

        elif xchoice == 'SHO':
            if ychoice in ['UMS', 'BAN']:
                if gchoice in ['PRO', 'KUN', 'ALL', 'TAG', 'KAT']:
                    result = self._sho(xvalues, ychoice, gchoice, gvalues)
                elif gchoice == 'PLZ':
                    # Get orders, zips and shops
                    if ychoice == 'BAN':
                        orders = self.dbhandler.getOrdersContainingZips(gvalues, sort=['s'], unwind=False)
                    else:
                        orders = self.dbhandler.getOrdersContainingZips(gvalues, sort=['s'])

                    shops = self.dbhandler.getShopsByIds(xvalues)
                    shop_to_name = {shop['BillbeeShopId']: shop['BillbeeShopName'] for shop in shops}

                    if not gvalues:
                        gvalues = [str(i) for i in range(10)]

                    type = div_tree[xchoice][ychoice][gchoice]['type']
                    zipdict = {}

                    for value in gvalues:
                        zipdict[value] = {
                            'x': [],
                            'y': [],
                            'type': type,
                            'name': value
                        }

                    # TODO: swap out into function
                    # For each zip, accumulate the revenue in total or per day
                    for order in orders:
                        # TODO: replace try/except by appropriate article id filter in getOrdersContainingZips(...)
                        try:
                            for value in zipdict:
                                if order['Zip'].startswith(value):
                                    if not len(zipdict[value]['x']):
                                        zipdict[value]['x'].append(shop_to_name[order['ShopId']])

                                        if ychoice == 'BAN':
                                            zipdict[value]['y'].append(1)
                                        elif ychoice == 'UMS':
                                            zipdict[value]['y'].append(order['Price'])
                                    elif zipdict[value]['x'][-1] != shop_to_name[order['ShopId']]:
                                        zipdict[value]['x'].append(shop_to_name[order['ShopId']])

                                        # Accumulate in total
                                        if ychoice == 'UMS':
                                            zipdict[value]['y'].append(order['Price'])
                                        elif ychoice == 'BAN':
                                            zipdict[value]['y'].append(1)
                                    else:
                                        if ychoice == 'BAN':
                                            zipdict[value]['y'][-1] += 1
                                        elif ychoice == 'UMS':
                                            zipdict[value]['y'][-1] += order['Price']
                        except KeyError:
                            continue

                    # Convert to pie chart
                    if len(zipdict) == 1 and len(xvalues) != 1 and type != 'pie':
                        zipdict[value]['labels'] = zipdict[value]['x']
                        zipdict[value]['values'] = zipdict[value]['y']
                        zipdict[value]['type'] = 'pie'
                        del zipdict[value]['x']
                        del zipdict[value]['y']

                    result = [zipdict[val] for val in zipdict]

            elif ychoice == 'KAN':
                if gchoice in ['PRO', 'ALL', 'TAG', 'KAT']:
                    result = self._sho(xvalues, ychoice, gchoice, gvalues)
                elif gchoice == 'PLZ':
                    orders = self.dbhandler.getOrdersContainingZips(gvalues, sort=['s'], unwind=False)
                    zipdict = {}

                    for value in gvalues if gvalues else [str(i) for i in range(10)]:
                        zipdict[value] = {
                            'x': [],
                            'y': [],
                            'type': div_tree[xchoice][ychoice][gchoice]['type'],
                            'name': value,
                            'customerindex': {}
                        }

                    result = []
                    type = div_tree[xchoice][ychoice][gchoice]['type']
                    shops = self.dbhandler.getShopsByIds(xvalues)
                    shop_to_name = {shop['BillbeeShopId']: shop['BillbeeShopName'] for shop in shops}

                    # TODO: swap out into function
                    # For each zip, accumulate the total customer count per shop
                    for order in orders:
                        # TODO: replace try/except by appropriate shop id filter in getOrdersContainingZips(...)
                        try:
                            for value in zipdict:
                                customerindex = zipdict[value]['customerindex']

                                if order['Zip'].startswith(value):
                                    if not len(zipdict[value]['x']):
                                        zipdict[value]['x'].append(shop_to_name[order['ShopId']])
                                        zipdict[value]['y'].append(1)
                                        customerindex[order['CustomerId']] = True
                                    else:
                                        if zipdict[value]['x'][-1] != shop_to_name[order['ShopId']]:
                                            zipdict[value]['x'].append(shop_to_name[order['ShopId']])
                                            zipdict[value]['y'].append(0)
                                            customerindex.clear()

                                        if order['CustomerId'] not in customerindex:
                                            zipdict[value]['y'][-1] += 1
                                            customerindex[order['CustomerId']] = True

                        except KeyError:
                            continue

                    for val in zipdict:
                        del zipdict[val]['customerindex']
                        result.append(zipdict[val])

                    if len(result) == 1 and len(xvalues) != 1 and type != 'pie':
                        result[0]['labels'] = result[0]['x']
                        result[0]['values'] = result[0]['y']
                        result[0]['type'] = 'pie'
                        del result[0]['x']
                        del result[0]['y']

        return result


if __name__ == '__main__':
    logging.basicConfig(filename='Statistics.log', level=logging.DEBUG,
                        format='[%(name)s] %(asctime)s - %(levelname)s - %(message)s')
    stat = Statistics()
    # print(stat.evaluate('ZIN', [], 'UMS', [], ''))
