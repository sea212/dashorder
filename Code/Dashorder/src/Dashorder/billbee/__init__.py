"""The Dashorder.billbee package contains the complete handling
of all requests to the Billbee service.

Billbee offers an REST-API for this purpose. All functions in this
package do basically ask the REST-API for new data. That data can be customers,
products and orders. The functions mostly return the JSONs as they come from
Billbee. If otherwise (JSON gets modified) it is mentioned in the description
of the function.

The Billbee package can be instanciated with the BbHandler class. If no parameters
are given, the BbHandler gets them from the local MySQL database (in production) or
the local SQLite database (in development).
"""
