""" An abstraction layer for the database

The database module connects to the mongo database, configures it and offers
functions to retrieve specific pieces of information
"""

import logging
from json import load as jload
from pathlib import Path
from typing import Any, List, Optional, Union

from bson.objectid import ObjectId
from pymongo import ASCENDING, DESCENDING, MongoClient, UpdateOne
from pymongo.collation import Collation
from pymongo.collection import ReturnDocument
from pymongo.command_cursor import CommandCursor
from pymongo.cursor import Cursor
from pymongo.errors import OperationFailure
from pymongo.operations import IndexModel
from pymongo.results import BulkWriteResult

from .dbinterface import AbstractDBHandler

PYMONGO_AUTHENTICATION_ERROR = 18


class DBHandler(AbstractDBHandler):
    # TODO: Complete slots
    slots = ['__weakref__', '_db', '_keys', 'article_template', 'customer_template', 'order_template',
             '__initCollection', '__addKey', '_initCollections', '__filterData', '__bulkUpsert', 'updateCustomers',
             'updateArticles', 'updateOrders', 'getLatestArticleId', 'getLatestOrderId', 'getLatestCustomerId',
             'getArticles', 'getShops', 'getShops', 'getTags', 'getCategories', 'getCustomers', 'getArticlesByIds',
             'getShopsByIds', 'getTagsByIds', 'getCategoriesByIds', 'getCustomersByIds', 'getOrdersByIds',
             '__ordersFilterHelper', '__ordersSortHelper', 'getOrdersMultiFilter', 'getOrderContainingTags',
             'getOrdersContainingCategories', 'getOrdersContainingZips', 'getOrdersContainingArticles',
             'getOrdersContainingShops', 'getOrdersContainingCustomers']

    def __init__(self, username: str = None, password: str = None,
                 ip: str = None, port: int = None, dbname: str = 'maldaner',
                 article_template: str = None,
                 customer_template: str = None,
                 order_template: str = None) -> None:
        """ Initialize DBHandler object.

        Define the parameters required to establish a connection to the database.
        Further define templates which contain information about the data to store,
        including unique keys and collations.

        Args:
            db_username:        The mongodb user used during authentication. This parameter is ignored
                                if the database disabled authentication.
            db_password:        The mongodb for the user specified in ``db_username``. This parameter is ignored
                                if the database disabled authentication.
            db_ip:              The ip address used to establish a connection to mongodb defaults to "localhost"
            db_port:            The port address used to establish a connection to mongodb. defaults to "27017"
            db_name:            The name of the database to connect toself.
            article_template:   A path leading to a json file on the filesystem that defines how the
                                information from the billbee article API request should be processed.
            customer_template:  A path leading to a json file on the filesystem that defines how the
                                information from the billbee customer API request should be processed.
            order_template:     A path leading to a json file on the filesystem that defines how the
                                information from the billbee order API request should be processed.
        """

        # Construct connection uri

        connection_data = {}

        if ip is not None:
            connection_data['host'] = ip
            connection_data['port'] = 27017

        if port is not None:
            connection_data['port'] = port

        if username is not None:
            connection_data['username'] = username
            connection_data['password'] = ''
            connection_data['authSource'] = dbname

        if password is not None:
            connection_data['password'] = password

        # If connect uri is empty, use autodiscover
        if connection_data:
            ip = connection_data['host'] if 'host' in connection_data else 'localhost'
            port = connection_data['port'] if 'port' in connection_data else 27017

            if 'username' in connection_data:
                logging.debug('Using MongoDB user {} for database {}'
                              .format(connection_data['username'], connection_data['authSource']))

            mongo = MongoClient(**connection_data)
            logging.debug('MongoDB connected to {}:{}'.format(ip, port))
        else:
            mongo = MongoClient()

        self._db = mongo[dbname]
        logging.info('Connected to database "{}" @ "{}"'.format(dbname, str(mongo.address)))

        # Load JSON data templates (specifies relevant keys from BillBee requests)
        base_path = Path(__file__).parent

        if (customer_template is None):
            customer_template = (base_path / '../config/customer.json').resolve()

        with open(customer_template, 'r') as customer:
            self.customer_template = jload(customer)

        if (article_template is None):
            article_template = (base_path / '../config/article.json').resolve()

        with open(article_template, 'r') as article:
            self.article_template = jload(article)

        if (order_template is None):
            order_template = (base_path / '../config/order.json').resolve()

        with open(order_template, 'r') as order:
            self.order_template = jload(order)

        # Variables that will contain a unique key name for each collection
        self._keys = {}

        try:
            # Initialize Collections (if not done yet)
            self._initCollections()
        except OperationFailure as e:
            if e.code == PYMONGO_AUTHENTICATION_ERROR:
                # Authentication failed? Retry without authentication
                logging.info('Authentication for user "{}" failed, retrying without authentication'.format(username))
                mongo.close()
                del connection_data['username']
                del connection_data['password']
                del connection_data['authSource']
                mongo = MongoClient(**connection_data)
                self._db = mongo[dbname]
                self._initCollections()

        logging.info('Database successfully initialized')

    def __initCollection(self, name: str, config: dict) -> None:
        ''' Helper function to intialized collections.

        This function initializes a specific collections given a name and a configuration.

        Args:
            name:   Name of the collection to initialize
            config: Config containing unique keys for each collection and optionally collations
        '''

        # If a Collation is specified, use it
        if 'Collation' in config:
            collation = Collation(**config['Collation'])
            self._db.create_collection(name, collation=collation)
            logging.debug('Created Collation for "{}" collection: {}'.format(name, str(collation)))
        else:
            self._db.create_collection(name)

        # Create indices
        if 'Indices' in config:
            indices = []

            for index in config['Indices']:
                if 'Options' in index:
                    collation = None

                    if 'Collation' in index['Options']:
                        collation = Collation(**index['Options']['Collation'])
                        del index['Options']['Collation']
                        model = IndexModel(index['Name'], **index['Options'],
                                           collation=collation)
                    else:
                        model = IndexModel(index['Name'], **index['Options'])

                    # Store the name of one unique key
                    if 'unique' in index['Options'] and name not in self._keys:
                        self._keys[name] = index['Name']
                else:
                    model = IndexModel(index['Name'])

                indices.append(model)
                logging.debug('Created IndexModel for "{}" collection: {}'.format(
                              name, str(model.document)))

            self._db[name].create_indexes(indices)
            logging.debug('Indices for "{}" collection updated'.format(name))

        logging.info(name + ' collection created and configured')

    def __addKey(self, collection_name: str) -> None:
        ''' Helper function to store unique key names.

        For lookups in the future, a unique key is retrieved from the database and stored within a dictionary.

        Args:
            collection_name: Name of the collection to store the unique key name from
        '''

        indices = self._db[collection_name].index_information()

        if len(indices) == 1:
            self._keys[collection_name] = indices[indices.keys()[0]]['key'][0][0]
        else:
            for key in list(indices.keys())[1:]:
                if 'unique' in indices[key] and indices[key]['unique']:
                    self._keys[collection_name] = indices[key]['key'][0][0]
                    return

    def _initCollections(self) -> None:
        ''' Initialize collections.

        Initialize collections by setting unique keys and collations defined in templates
        during object instantiation (inside ``__init__``). Removes that information from the
        templates, so that the templates from then on only information about the data
        that will be stored in the future.
        '''

        collection_names = self._db.list_collection_names()

        if 'customers' not in collection_names:
            self.__initCollection('customers', self.customer_template['DashOrderConfiguration'])
        else:
            self.__addKey('customers')

        if 'orders' not in collection_names:
            self.__initCollection('orders', self.order_template['DashOrderConfiguration'])
        else:
            self.__addKey('orders')

        if 'articles' not in collection_names:
            self.__initCollection('articles', self.article_template['DashOrderConfiguration'])
        else:
            self.__addKey('articles')

        if 'Seller' in self.order_template:
            if 'sellers' not in collection_names:
                self._db.create_collection('sellers')
                self._db.sellers.create_index('BillbeeShopId', unique=True)

            self._keys['sellers'] = 'BillbeeShopId'

        if 'Category1' in self.article_template or 'Category2' in self.article_template\
           or 'Category3' in self.article_template:
            if 'categories' not in collection_names:
                self._db.create_collection('categories')
                self._db.categories.create_index('Id', unique=True)

            self._keys['categories'] = 'Id'

        if 'Tags' in self.article_template:
            if 'tags' not in collection_names:
                self._db.create_collection('tags')
                self._db.tags.create_index('Name', unique=True)

            self._keys['tags'] = '_id'

        # Remove DashOrder config from data models
        del self.customer_template['DashOrderConfiguration']
        del self.order_template['DashOrderConfiguration']
        del self.article_template['DashOrderConfiguration']

    def __filterData(self, data: dict, template: dict, result: dict = None) -> dict:
        ''' Filter relevant data using templates.

        Since the datasets delivered to the database module usually come from external sources
        and contain much more information than is desired to be stored, it is required
        to filter this data. This function executes the filter process.

        Args:
            data:     Data that shall be filtered
            template: Template that is used to retrieve the information which data should be kept
            result:   Contains the filtered data (it's an argument because this function is recursive)

        Returns:
            Filtered Data.
        '''

        if result is None:
            result = {}

        if isinstance(data, list):
            for idx, elem in enumerate(data):
                result.append({})
                self.__filterData(elem, template[0], result[idx])
        else:
            for entry_key in data:
                if entry_key in template:
                    if isinstance(data[entry_key], dict):
                        result[entry_key] = {}
                        self.__filterData(data[entry_key], template[entry_key], result[entry_key])
                    elif isinstance(data[entry_key], list):
                        result[entry_key] = []
                        self.__filterData(data[entry_key], template[entry_key], result[entry_key])
                    else:
                        result[entry_key] = data[entry_key]

        return result

    def __bulkUpsert(self, data: List[dict], collection_name: str, unique_index: Any) -> BulkWriteResult:
        ''' Helper function to update or insert data.

        Using bulk upsert, all the data that should be updated or inserted, in case it does not exist,
        is transfered in one bulk to the database. This reduces transfer time.

        Args:
            data:            Data to update or insert
            collection_name: Collection to update or insert the data into
            unique_index:    Name of a key that holds unique values within the data dictionaries

        Returns:
            MongoDBs BulkWriteResult instance
        '''

        bulk_data = [
            UpdateOne(
                {unique_index: entry[unique_index]},
                {'$setOnInsert': entry},
                upsert=True
            ) for entry in data
        ]
        # bulk_write the upsert data and log the result
        result = self._db[collection_name].bulk_write(bulk_data)
        logging.info('Did{}update collection "{}"'.format(' ' if result else ' NOT ',
                                                          collection_name))
        return result

    def updateCustomers(self, customers: List[dict], template: Optional[dict] = None) -> None:
        ''' Update "customers" collection.

        Possibly multiple customers are inserted into or updated within the customer collection.

        Args:
            customers: Customer data
            template:  Dictionary that specifies which data should be kept. Leave this as "None" if
                       the templates defined during object instantiation should be used.
        '''

        template = self.customer_template if template is None else template
        filtered_customers = [self.__filterData(dataset, template) for dataset in customers]
        self.__bulkUpsert(filtered_customers, 'customers', self._keys['customers'])

    def updateArticles(self, articles: List[dict], template: Optional[dict] = None) -> None:
        ''' Update "articles" collection.

        Possibly multiple articles are inserted into or updated within the article collection.
        The database normalizes common data fields like "categories" or "tags"

        Args:
            articles: Article data
            template: Dictionary that specifies which data should be kept. Leave this as "None" if
                      the templates defined during object instantiation should be used.
        '''

        # TODO: Improve code
        template = self.article_template if template is None else template
        filtered_articles = [self.__filterData(dataset, template) for dataset in articles]

        if 'Category1' in template or 'Category2' in template or 'Category3' in template\
           or 'Tags' in template:
            categories = []

            for dataset in filtered_articles:
                category_ids = []
                tags = []

                if 'Category1' in dataset:
                    if isinstance(dataset['Category1'], dict):
                        category_ids.append(dataset['Category1']['Id'])
                        categories.append(dataset['Category1'].copy())

                    del dataset['Category1']
                if 'Category2' in dataset:
                    if isinstance(dataset['Category2'], dict):
                        category_ids.append(dataset['Category2']['Id'])
                        categories.append(dataset['Category2'].copy())

                    del dataset['Category2']
                if 'Category3' in dataset:
                    if isinstance(dataset['Category3'], dict):
                        category_ids.append(dataset['Category3']['Id'])
                        categories.append(dataset['Category3'].copy())

                    del dataset['Category3']
                if 'Tags' in dataset:
                    if isinstance(dataset['Tags'], list):
                        for tag in dataset['Tags']:
                            if isinstance(tag['Text'], str):
                                for tagname in tag['Text'].split(', '):
                                    tags.append({'Name': tagname})

                    tag_ids = []
                    for tag in tags:
                        tagdoc = self._db.tags.find_one_and_update(tag, {
                            '$setOnInsert': tag
                        }, upsert=True, return_document=ReturnDocument.AFTER)
                        tag_ids.append(tagdoc['_id'])

                dataset['Tags'] = tag_ids
                dataset['Categories'] = category_ids

            if len(categories):
                self.__bulkUpsert(categories, 'categories', self._keys['categories'])

        self.__bulkUpsert(filtered_articles, 'articles', self._keys['articles'])

    def updateOrders(self, orders: List[dict], template: Optional[dict] = None) -> None:
        ''' Update "orders" collection.

        Possibly multiple orders are inserted into or updated within the order collection.
        The database normalizes common data fields like "shops"

        Args:
            orders:   Order data
            template: Dictionary that specifies which data should be kept. Leave this as "None" if
                      the templates defined during object instantiation should be used.
        '''

        template = self.order_template if template is None else template
        filtered_orders = [self.__filterData(dataset, template) for dataset in orders]

        if 'Seller' in template or 'Customer' in template:
            sellers = []

            for dataset in filtered_orders:
                if 'Seller' in template:
                    sellers.append(dataset['Seller'].copy())
                    shopid_key = self._keys['sellers']
                    dataset[shopid_key] = dataset['Seller'][shopid_key]
                    del dataset['Seller']
                if 'Customer' in template:
                    dataset['Customer'] = dataset['Customer']['Id']

            self.__bulkUpsert(sellers, 'sellers', self._keys['sellers'])

        self.__bulkUpsert(filtered_orders, 'orders', self._keys['orders'])

    def getLatestArticleId(self) -> int:
        ''' Get latest article id.

        Search the "articles" collection for the latest inserted article and return its id.

        Returns:
            Article id of most recently inserted article.
        '''

        key = self._keys['articles']
        return self._db.articles.find_one(sort=[(key, DESCENDING)])[key]

    def getLatestOrderId(self) -> int:
        ''' Get latest order id.

        Search the "orders" collection for the latest inserted order and return its id.

        Returns:
            Order id of most recently inserted order.
        '''

        key = self._keys['orders']
        return self._db.orders.find_one(sort=[(key, DESCENDING)])[key]

    def getLatestCustomerId(self) -> int:
        ''' Get latest customer id.

        Search the "customers" collection for the latest inserted customer and return its id.

        Returns:
            Customer id of most recently inserted customer.
        '''

        key = self._keys['customers']
        return self._db.customers.find_one(sort=[(key, DESCENDING)])[key]

    def getArticles(self, namekey: str = 'label', idkey: str = 'value') -> List[dict]:
        ''' Get article Ids and names.

        This functions offers to retrieve a dictionary for each article, which contains
        the id and a name. One can select the name of the keys for the id and the name within the dictionary.

        Args:
            namekey: Name of the key within the resulting dictionary that maps to the name of the article
            idkey:   Name of the key within the resulting dictionary that maps to the id of the article

        Returns:
            Dictionaries with article ids and corresponding names.
        '''

        result = self._db.articles.find({})
        return [{idkey: article[self._keys['articles']], namekey: article['Title'][0]['Text']}
                for article in result]

    def getShops(self, namekey: str = 'label', idkey: str = 'value') -> List[dict]:
        ''' Get shop Ids and names.

        This functions offers to retrieve a dictionary for each shop, which contains
        the id and a name. One can select the name of the keys for the id and the name within the dictionary.

        Args:
            namekey: Name of the key within the resulting dictionary that maps to the name of the shop
            idkey:   Name of the key within the resulting dictionary that maps to the id of the shop

        Returns:
            Dictionaries with shop ids and corresponding names.
        '''

        result = self._db.sellers.find({})
        return [{idkey: shop[self._keys['sellers']], namekey: shop['BillbeeShopName']}
                for shop in result]

    def getTags(self, namekey: str = 'label', idkey: str = 'value') -> List[dict]:
        ''' Get tag Ids and names.

        This functions offers to retrieve a dictionary for each tag, which contains
        the id and a name. One can select the name of the keys for the id and the name within the dictionary.

        Args:
            namekey: Name of the key within the resulting dictionary that maps to the name of the tag
            idkey:   Name of the key within the resulting dictionary that maps to the id of the tag

        Returns:
            Dictionaries with tag ids and corresponding names.
        '''

        result = self._db.tags.find({})
        return [{idkey: str(tag[self._keys['tags']]), namekey: tag['Name']}
                for tag in result]

    def getCategories(self, namekey: str = 'label', idkey: str = 'value') -> List[dict]:
        ''' Get category Ids and names.

        This functions offers to retrieve a dictionary for each category, which contains
        the id and a name. One can select the name of the keys for the id and the name within the dictionary.

        Args:
            namekey: Name of the key within the resulting dictionary that maps to the name of the category
            idkey:   Name of the key within the resulting dictionary that maps to the id of the category

        Returns:
            Dictionaries with category ids and corresponding names.
        '''

        result = self._db.categories.find({})
        return [{idkey: category[self._keys['categories']], namekey: category['Name']}
                for category in result]

    def getCustomers(self, namekey: str = 'label', idkey: str = 'value') -> List[dict]:
        ''' Get customer Ids and names.

        This functions offers to retrieve a dictionary for each customer, which contains
        the id and a name. One can select the name of the keys for the id and the name within the dictionary.

        Args:
            namekey: Name of the key within the resulting dictionary that maps to the name of the customer
            idkey:   Name of the key within the resulting dictionary that maps to the id of the customer

        Returns:
            Dictionaries with customer ids and corresponding names.
        '''

        # TODO: Fetch customer names from billbee
        result = self._db.customers.find({})
        return [{idkey: customer[self._keys['customers']], namekey: customer[self._keys['customers']]}
                for customer in result]

    def getArticlesByIds(self, articles: List[int]) -> Cursor:
        ''' Get article datasets from the database.

        Retrieve article datasets from the database with the option to limit the datasets
        by a list of ids.

        Args:
            articles: Ids of the articles to regard

        Returns:
            Pymongo Cursor which acts as generator for documents
        '''

        if articles:
            res = self._db.articles.find({self._keys['articles']: {'$in': articles}})
        else:
            res = self._db.articles.find()

        return res.sort(self._keys['articles'], ASCENDING)

    def getShopsByIds(self, shops: List[int]) -> Cursor:
        ''' Get shop datasets from the database.

        Retrieve shop datasets from the database with the option to limit the datasets
        by a list of ids.

        Args:
            shops: Ids of the shops to regard

        Returns:
            Pymongo Cursor which acts as generator for documents
        '''

        if shops:
            res = self._db.sellers.find({self._keys['sellers']: {'$in': shops}})
        else:
            res = self._db.sellers.find()

        return res.sort(self._keys['sellers'], ASCENDING)

    def getTagsByIds(self, tags: List[str]) -> Cursor:
        ''' Get tag datasets from the database.

        Retrieve tag datasets from the database with the option to limit the datasets
        by a list of ids.

        Args:
            tags: Ids of the tags to regard

        Returns:
            Pymongo Cursor which acts as generator for documents
        '''

        otags = [ObjectId(tag) for tag in tags]

        if otags:
            res = self._db.tags.find({self._keys['tags']: {'$in': otags}})
        else:
            res = self._db.tags.find()

        return res.sort(self._keys['tags'], ASCENDING)

    def getCategoriesByIds(self, categories: List[int]) -> Cursor:
        ''' Get category datasets from the database.

        Retrieve category datasets from the database with the option to limit the datasets
        by a list of ids.

        Args:
            categories: Ids of the categories to regard

        Returns:
            Pymongo Cursor which acts as generator for documents
        '''

        if categories:
            res = self._db.categories.find({self._keys['categories']: {'$in': categories}})
        else:
            res = self._db.categories.find()

        return res.sort(self._keys['categories'], ASCENDING)

    def getCustomersByIds(self, customers: List[int]) -> Cursor:
        ''' Get customer datasets from the database.

        Retrieve customer datasets from the database with the option to limit the datasets
        by a list of ids.

        Args:
            customers: Ids of the customers to regard

        Returns:
            Pymongo Cursor which acts as generator for documents
        '''

        # TODO: Add names (billbee api)

        if customers:
            res = self._db.customers.find({self._keys['customers']: {'$in': customers}})
        else:
            res = self._db.customers.find()

        return res.sort(self._keys['customers'], ASCENDING)

    def getOrdersByIds(self, orders: List[int], unwind=False) -> CommandCursor:
        ''' Get order datasets from the database.

        Retrieve order datasets from the database with the option to limit the datasets
        by a list of ids.

        Args:
            orders: Ids of the orders to regard
            unwind: Each order contains all distinct articles within in a list. If unwind is True,
                    each element of the list will be inserted into a new resulting document.

        Returns:
            Pymongo CommandCursor which acts as generator for documents
        '''

        pipeline = []
        if orders:
            pipeline += [
                {'$match': {  # Remove orders containing invalid order ids
                    '$expr': {
                        '$in': ['$' + str(self._keys['orders']), orders]
                     }
                   }
                 }
            ]

        if unwind:
            pipeline.append({'$unwind': '$OrderItems'})

        pipeline.append({'$sort': {'CreatedAt': ASCENDING}})

        return self._db.orders.aggregate(pipeline)

    def __ordersFilterHelper(self, articles: List[Union[int, str]] = [], shops: List[Union[int, str]] = None,
                             customers: List[Union[int, str]] = None) -> List[dict]:
        ''' Helper function to create filters.

        Using this function one can create a list containing multiple dictionaries which
        constraint aggregation results to match specific conditions. This list can be appended
        to (aggregation) operators like '$and' or '$or'.

        Args:
            articles:  List of article Ids that a query of orders must or can contain
            shops:     List of shop Ids that a query of orders must or can contain
            customers: List of customer Ids that a query of customers must or can contain

        Returns:
            List containing dictionaries that check whether a specific element of a document
            is contained within the filters.
        '''

        # apply filters
        conditions = []

        if articles:
            conditions.append({'$in': ['$OrderItems.Product.BillbeeId', articles]})
        if shops:
            conditions.append({'$in': ['$BillbeeShopId', shops]})
        if customers:
            conditions.append({'$in': ['$Customer', customers]})

        return conditions

    def __ordersSortHelper(self, sort: List[str]) -> List[dict]:
        ''' Helper function to create sort instructions.

        Using this function one can create a list containing multiple dictionaries which
        define sort instructions for an aggregation pipeline.

        Args:
            sort: Ordered list containing strings that define which columns in a document
                  will be sorted. Possible values are 'a' for article, 's' for shop, 'c' for customer,
                  'd' for date, 't' for tag and 'cat' for category.

        Returns:
            List containing dictionaries that contain sort instructions for an aggregation pipeline.
        '''

        sort_order = {}

        for code in sort:
            if code == 'a':
                sort_order['ArticleId'] = ASCENDING
            elif code == 's':
                sort_order['ShopId'] = ASCENDING
            elif code == 'c':
                sort_order['CustomerId'] = ASCENDING
            elif code == 'd':
                sort_order['CreatedAt'] = ASCENDING
            elif code == 't':
                sort_order['TagId'] = ASCENDING
            elif code == 'cat':
                sort_order['CategoryId'] = ASCENDING

        return sort_order

    # TODO: Replace other functions by this one (namely getOrdersContaining Shops/Articles/Customers)
    def getOrdersMultiFilter(self, articles: List[Union[int, str]] = [], shops: List[Union[int, str]] = None,
                             customers: List[Union[int, str]] = None, sort: List[str] = [],
                             unwind=True) -> CommandCursor:
        ''' Query orders and optionally apply filters and sort instructions

        Execute a query on the "orders" collections. Optionally apply filters, sort instructions
        and decide whether distinct purchased products should be unwinded into new documents.

        Args:
            articles:  List of article ids of which an order must contain at least one (leave empty for no filter)
            shops:     List of shop ids of which an order must contain at least one (leave empty for no filter)
            customers: List of customer ids of which an order must contain at least one (leave empty for no filter)
            sort:      Ordered list containing strings that define which columns in a document
                       will be sorted. Lookup ``__ordersSortHelper`` for more details (leave empty for no sort)
            unwind:    unwind each distinc article within an order into a new order document

        Returns:
            Pymongo CommandCursor which acts as generator for documents
        '''

        pipeline = []

        if unwind:
            pipeline.append({'$unwind': '$OrderItems'})

        # apply filters
        conditions = self.__ordersFilterHelper(articles=articles, shops=shops, customers=customers)

        if conditions:
            pipeline += [
                {'$match': {  # Remove orders containing invalid order ids
                    '$expr': {
                        '$and': conditions
                     }
                   }
                 }
            ]

        pipeline += [
            {'$addFields': {
                    'ArticleId': '$OrderItems.Product.BillbeeId',  # TODO: Remove if unwind is False
                    'CustomerId': '$Customer',
                    'ShopId': '$BillbeeShopId',
                    'Price': '$OrderItems.TotalPrice'
                }
             },
            {'$project': {
                    'ArticleId': 1,
                    'CustomerId': 1,
                    'ShopId': 1,
                    'Price': 1,
                    'CreatedAt': 1
                }
             }
        ]

        if sort:
            sort_order = self.__ordersSortHelper(sort)

            if sort_order:
                pipeline += [{'$sort': sort_order}]
            else:
                logging.warning('Received sort parameter {} but sort instruction is empty'.format(sort))

        return self._db.orders.aggregate(pipeline)

    def getOrdersContainingTags(self, tags, articles: List[Union[int, str]] = [],
                                shops: List[Union[int, str]] = None,
                                customers: List[Union[int, str]] = None,
                                sort: List[str] = ['t', 'd']) -> CommandCursor:
        ''' Query orders by tags and optionally apply filters and sort instructions

        Execute a query on the "orders" collections. Optionally apply filters, sort instructions
        and decide whether distinct purchased products should be unwinded into new documents.

        Args:
            tags:      List of tag ids of which an order must contain at least one (leave empty for no filter)
            articles:  List of article ids of which an order must contain at least one (leave empty for no filter)
            shops:     List of shop ids of which an order must contain at least one (leave empty for no filter)
            customers: List of customer ids of which an order must contain at least one (leave empty for no filter)
            sort:      Ordered list containing strings that define which columns in a document
                       will be sorted. Lookup ``__ordersSortHelper`` for more details (leave empty for no sort)

        Returns:
            Pymongo CommandCursor which acts as generator for documents
        '''

        otags = [ObjectId(tag) for tag in tags]
        pipeline = [
            {'$unwind': '$OrderItems'},  # Create a new order document for each sold product within an order
            {'$lookup': {  # Join with articles
                'from': 'articles',
                'localField': 'OrderItems.Product.BillbeeId',
                'foreignField': 'Id',
                'as': 'articles'
                }
             }
        ]

        # apply filters
        conditions = []

        if otags:
            conditions.append({'$anyElementTrue': [{'$setIntersection': ['$$article.Tags', otags]}]})

        conditions.extend(self.__ordersFilterHelper(articles=articles, shops=shops, customers=customers))

        if conditions:
            pipeline += [{'$project': {  # Remove articles not containing the relevant tags
                 'articles': {
                    '$filter': {
                       'input': '$articles',
                       'as': 'article',
                       'cond': {'$and': conditions}
                    }
                 },
                 'CreatedAt': 1,
                 'OrderItems.TotalPrice': 1,
                 'OrderItems.Product.BillbeeId': 1,
                 'Customer': 1,
                 'BillbeeShopId': 1
              }
             }]

        pipeline += [
            {'$unwind': '$articles'},  # Create document for each article
            {'$addFields': {
                    'Price': '$OrderItems.TotalPrice',
                    'TagId': '$articles.Tags',
                    'ArticleId': '$OrderItems.Product.BillbeeId',
                    'CustomerId': '$Customer',
                    'ShopId': '$BillbeeShopId'
                }
             },
            {'$unwind': '$TagId'},  # Create document for each tag
        ]

        if otags:
            pipeline += [
                {'$match': {  # Remove orders containing invalid tags
                    '$expr': {
                        '$in': ['$TagId', otags]
                     }
                   }
                 }
            ]

        pipeline += [
            {'$project': {
                    'ArticleId': 1,
                    'CustomerId': 1,
                    'ShopId': 1,
                    'Price': 1,
                    'CreatedAt': 1,
                    'TagId': 1
                }
             }
        ]

        if sort:
            sort_order = self.__ordersSortHelper(sort)

            if sort_order:
                pipeline += [{'$sort': sort_order}]
            else:
                logging.warning('Received sort parameter {} but sort instruction is empty'.format(sort))

        return self._db.orders.aggregate(pipeline)

    def getOrdersContainingCategories(self, categories, articles: List[Union[int, str]] = [],
                                      shops: List[Union[int, str]] = None,
                                      customers: List[Union[int, str]] = None,
                                      sort: List[str] = ['cat', 'd']) -> CommandCursor:
        ''' Query orders by categories and optionally apply filters and sort instructions

        Execute a query on the "orders" collections. Optionally apply filters, sort instructions
        and decide whether distinct purchased products should be unwinded into new documents.

        Args:
            categories: List of tag ids of which an order must contain at least one (leave empty for no filter)
            articles:   List of article ids of which an order must contain at least one (leave empty for no filter)
            shops:      List of shop ids of which an order must contain at least one (leave empty for no filter)
            customers:  List of customer ids of which an order must contain at least one (leave empty for no filter)
            sort:       Ordered list containing strings that define which columns in a document
                        will be sorted. Lookup ``__ordersSortHelper`` for more details (leave empty for no sort)

        Returns:
            Pymongo CommandCursor which acts as generator for documents
        '''

        pipeline = [
            {'$unwind': '$OrderItems'},  # Create a new order document for each sold product within an order
            {'$lookup': {  # Join with articles
                'from': 'articles',
                'localField': 'OrderItems.Product.BillbeeId',
                'foreignField': 'Id',
                'as': 'articles'
                }
             }
        ]

        conditions = []

        if categories:
            conditions.append({'$anyElementTrue': [{'$setIntersection': ['$$article.Categories', categories]}]})

        conditions.extend(self.__ordersFilterHelper(articles=articles, shops=shops, customers=customers))

        if conditions:
            pipeline += [{'$project': {  # Remove articles not containing the relevant categories
                 'articles': {
                    '$filter': {
                       'input': '$articles',
                       'as': 'article',
                       'cond': {'$and': conditions}
                    }
                 },
                 'CreatedAt': 1,
                 'OrderItems.TotalPrice': 1,
                 'OrderItems.Product.BillbeeId': 1,
                 'Customer': 1,
                 'BillbeeShopId': 1
              }
             }]

        pipeline += [
            {'$unwind': '$articles'},  # Create document for each article
            {'$addFields': {
                    'Price': '$OrderItems.TotalPrice',
                    'CategoryId': '$articles.Categories',
                    'ArticleId': '$OrderItems.Product.BillbeeId',
                    'CustomerId': '$Customer',
                    'ShopId': '$BillbeeShopId'
                }
             },
            {'$unwind': '$CategoryId'},  # Create document for each category
        ]

        if categories:
            pipeline += [
                {'$match': {  # Remove orders containing invalid categories
                    '$expr': {
                        '$in': ['$CategoryId', categories]
                     }
                   }
                 }
            ]

        pipeline += [
            {'$project': {
                    'ArticleId': 1,
                    'CustomerId': 1,
                    'ShopId': 1,
                    'Price': 1,
                    'CreatedAt': 1,
                    'CategoryId': 1
                }
             }
        ]

        if sort:
            sort_order = self.__ordersSortHelper(sort)

            if sort_order:
                pipeline += [{'$sort': sort_order}]
            else:
                logging.warning('Received sort parameter {} but sort instruction is empty'.format(sort))

        return self._db.orders.aggregate(pipeline)

    def getOrdersContainingZips(self, zips: List[str], sort=['d', 'z'], unwind: bool = True) -> CommandCursor:
        ''' Query orders by zip codes and optionally apply filters and sort instructions

        Execute a query on the "orders" collections. Optionally apply sort instructions
        and decide whether distinct purchased products should be unwinded into new documents.

        Args:
            zips:   List of zip codes that a customers zip code must start with (leave empty for no filter)
            sort:   Ordered list containing strings that define which columns in a document
                    will be sorted. Lookup ``__ordersSortHelper`` for more details (leave empty for no sort)
            unwind: unwind each distinc article within an order into a new order document

        Returns:
            Pymongo CommandCursor which acts as generator for documents
        '''

        # Make valid regex expression
        zips = ['^' + str(zip) + '.*|' for zip in zips]
        zips = ''.join(zips)[:-1]
        pipeline = []

        if unwind:
            pipeline.append({'$unwind': '$OrderItems'})

        pipeline.append({'$lookup': {  # Join with customers
            'from': 'customers',
            'localField': 'Customer',
            'foreignField': 'Id',
            'as': 'customers'
            }
         })

        if zips:
            pipeline += [
                {'$match': {  # Remove orders containing invalid categories
                    'customers.Zip': {'$regex': zips}
                   }
                 }
            ]

        pipeline += [
            {'$unwind': '$customers'},  # Create document for each customer
            {'$addFields': {
                    'ArticleId': '$OrderItems.Product.BillbeeId',  # TODO should not be added if unwind is False
                    'CustomerId': '$Customer',
                    'Price': '$OrderItems.TotalPrice' if unwind else {'$subtract': ['$TotalCost', '$ShippingCost']},
                    'ShopId': '$BillbeeShopId',
                    'Zip': '$customers.Zip'
                }
             },
            {'$project': {
                    'ArticleId': 1,
                    'CustomerId': 1,
                    'CreatedAt': 1,
                    'Price': 1,
                    'ShopId': 1,
                    'Zip': 1
                }
             }
        ]

        if sort:
            sort_order = {}

            for code in sort:
                if code == 'a':
                    sort_order['ArticleId'] = ASCENDING
                elif code == 'c':
                    sort_order['CustomerId'] = ASCENDING
                elif code == 'd':
                    sort_order['CreatedAt'] = ASCENDING
                elif code == 's':
                    sort_order['ShopId'] = ASCENDING
                elif code == 'z':
                    sort_order['Zip'] = ASCENDING

            if sort_order:
                pipeline += [{'$sort': sort_order}]
            else:
                logging.warning('Received sort parameter {} but sort instruction is empty'.format(sort))

        return self._db.orders.aggregate(pipeline)

    # TODO: Replace all $redact stages with $match stage
    def getOrdersContainingArticles(self, articles: List[int]) -> CommandCursor:
        ''' Query orders by articles and optionally apply filters

        Execute a query on the "orders" collections and optionally filter by article ids.
        This function is deprecated.

        Args:
            articles: A list of articles of which an order must contain at least one (leave empty for no filter)

        Returns:
            Pymongo CommandCursor which acts as generator for documents
        '''

        pipeline = [
            {'$unwind': '$OrderItems'}
        ]

        if articles:
            pipeline += [
                {'$redact': {
                    '$cond': {
                            'if': {'$in': ['$OrderItems.Product.BillbeeId', articles]},
                            'then': '$$KEEP',
                            'else': '$$PRUNE'
                        }
                    }
                 }
            ]

        pipeline += [
            {'$addFields': {
                    'ArticleId': '$OrderItems.Product.BillbeeId',
                    'Price': '$OrderItems.TotalPrice'
                }
             },
            {'$project': {
                    'CreatedAt': 1,
                    'ArticleId': 1,
                    'Price': 1
                }
             },
            {'$sort': {'ArticleId': ASCENDING, 'CreatedAt': ASCENDING}}
        ]

        return self._db.orders.aggregate(pipeline)

    def getOrdersContainingShops(self, shops: List[int], unwind: bool = False) -> CommandCursor:
        ''' Query orders by shops and optionally apply filters

        Execute a query on the "orders" collections and optionally filter by shop ids.
        This function is deprecated.

        Args:
            shops:  A list of shops of which an order must contain at least one (leave empty for no filter)
            unwind: unwind each distinc article within an order into a new order document

        Returns:
            Pymongo CommandCursor which acts as generator for documents
        '''

        pipeline = [{'$unwind': '$OrderItems'}] if unwind else []

        if shops:
            pipeline += [
                {'$redact': {
                    '$cond': {
                            'if': {'$in': ['$BillbeeShopId', shops]},
                            'then': '$$KEEP',
                            'else': '$$PRUNE'
                        }
                    }
                 }
            ]

        pipeline += [
            {'$addFields': {
                    'ShopId': '$BillbeeShopId',
                    'Price': '$OrderItems.TotalPrice' if unwind else {'$subtract': ['$TotalCost', '$ShippingCost']}
             }},
            {'$project': {
                'CreatedAt': 1,
                'ShopId': 1,
                'Price': 1
            }}
        ]

        pipeline.append({'$sort': {'ShopId': ASCENDING, 'CreatedAt': ASCENDING}})

        return self._db.orders.aggregate(pipeline)

    def getOrdersContainingCustomers(self, customers: List[int], unwind: bool = False) -> CommandCursor:
        ''' Query orders by customers and optionally apply filters

        Execute a query on the "orders" collections and optionally filter by customer ids.
        This function is deprecated.

        Args:
            shops:  A list of shops of which an order must contain at least one (leave empty for no filter)
            unwind: unwind each distinc article within an order into a new order document

        Returns:
            Pymongo CommandCursor which acts as generator for documents
        '''

        pipeline = [{'$unwind': '$OrderItems'}] if unwind else []

        if customers:
            pipeline += [
                {'$redact': {
                    '$cond': {
                            'if': {'$in': ['$Customer', customers]},
                            'then': '$$KEEP',
                            'else': '$$PRUNE'
                        }
                    }
                 }
            ]

        pipeline += [
            {'$addFields': {
                    'CustomerId': '$Customer',
                    'Price': '$OrderItems.TotalPrice' if unwind else {'$subtract': ['$TotalCost', '$ShippingCost']}
             }},
            {'$project': {
                'CreatedAt': 1,
                'CustomerId': 1,
                'Price': 1
            }}
        ]

        pipeline.append({'$sort': {'CustomerId': ASCENDING, 'CreatedAt': ASCENDING}})

        return self._db.orders.aggregate(pipeline)


if __name__ == '__main__':
    logging.basicConfig(filename='DBHandler.log', level=logging.DEBUG,
                        format='[%(name)s] %(asctime)s - %(levelname)s - %(message)s')
    dbhandler = DBHandler(username='Hello', password='World', dbname='maldaner')

    from ..billbee.bbhandler import BbHandler
    bbhandler = BbHandler()
    dbhandler.updateCustomers(bbhandler.get_customers())
    dbhandler.updateArticles(bbhandler.get_articles())
    dbhandler.updateOrders(bbhandler.get_orders())
    print('Latest article ID: ' + str(dbhandler.getLatestArticleId()))
    print('Latest customer ID: ' + str(dbhandler.getLatestCustomerId()))
    print('Latest order ID: ' + str(dbhandler.getLatestOrderId()))

    print(dbhandler.getArticles())
    print(dbhandler.getShops())
    print(dbhandler.getTags())
    print(dbhandler.getCategories())
    print(dbhandler.getCustomers())

    print(list(dbhandler.getOrdersContainingArticles([15658439])))
    print(list(dbhandler.getArticlesByIds([15658439, 15658452])))
    print(list(dbhandler.getShopsByIds([62300, 62301])))

    for item in list(dbhandler.getArticlesByIds([])):
        print('\n' + str(item) + '\n')

    print(list(dbhandler.getOrdersContainingTags([
                '5d7279ecadba0131dbca1384',
                '5d763cb90c8966ed81846113'
                ]
            )
        )
    )

    res = dbhandler.getTagsByIds(['5d7279ecadba0131dbca1384', '5d763cb90c8966ed81846113'])
    print(list(res))

    print(list(dbhandler.getOrdersContainingCategories([29048])))
    print(list(dbhandler.getCategoriesByIds([29048])))

    print(list(dbhandler.getOrdersContainingZips(['3', '58'])))

    print(list(dbhandler.getOrdersContainingShops([62168, 62300])))
    # print(list(dbhandler.getOrdersContainingShops([62168])))
    print(list(dbhandler.getShopsByIds([62168, 62300])))

    print(list(dbhandler.getOrdersByIds([72797095, 72797017])))
    print(list(dbhandler.getOrdersMultiFilter(articles=[15677213], customers=[60866626], sort=['d', 's'])))
