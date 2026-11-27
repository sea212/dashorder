"""A complete and capsulated 'Dash / Plotly' Application.

This file contains a full application for the visualisation of the
users Billbee data. It is written in the 'Dash / Plotly' framework, which also
uses flask. This whole 'sub-page' is integrated into the DashOrder flask application
as a single route to '/dash' (internal it is '/dashapp1').

**A little about 'Dash / Plotly':**

All HTML elements have their own classes and constructors (html.H6() or html.Div() i.e.).
Interactive elements like buttons can be bound to callback functions. These callback functions
define their in- and outputs with decorators. Multiple in- and outputs in a single callback are
possible and used here.

The main part of the Dash / Plotly application is a configurable graph-window. This graph gets
its data from requests to the MongoDB (DbHandler), through an abstraction (the statistic package).
Everytime the user clicks the 'show graph' button, the data gets updated and the graph too.

For a better understanding of this part of the DashOrder project, one should play with the
graph and its menu for a while and then come back to the sourcecode here.
"""
import dash
import dash_core_components as dcc
import dash_html_components as html
import dateutil.parser
from dash.dependencies import Input, Output, State
from dash.exceptions import PreventUpdate
from flask_login import login_required

from Dashorder.billbee.bbhandler import BbHandler
from Dashorder.config.config import div_tree, header_dict
from Dashorder.webapp import cfg_graph, stats

dash_base_url = '/dashapp1/'


def _protect_dashviews(dash_app):
    """Check the user for her authentification.

    Searches for (all) view functions in the dash app and applies
    the 'login_required' function to them.
    """
    for view_func in dash_app.server.view_functions:
        if view_func.startswith(dash_app.config.url_base_pathname):
            dash_app.server.view_functions[view_func] = \
                login_required(dash_app.server.view_functions[view_func])


def Add_Dash(server) -> None:
    """Create a dash application server and register a flask app to it.

    Inside this function a full dash application is created. It contains the
    dynamic HTML output, serves its own CSS and JS and registers with the outer
    flask app. The content is mostly build by dash HTML classes. The callbacks
    provide the logic for user input.

    Args:
        server (flask application):
            Instance of a flask web application.

    Returns:
        dash application server:
            Instance of a dash application server with the registered flask application.

    """
    external_stylesheets = ['https://codepen.io/chriddyp/pen/bWLwgP.css']
    meta_viewport = {"name": "viewport",
                     "content": "width=device-width, initial-scale=1, shrink-to-fit=no"}

    dash_app = dash.Dash(__name__,
                         server=server,
                         url_base_pathname=dash_base_url,
                         external_stylesheets=external_stylesheets,
                         meta_tags=[meta_viewport])

    dash_app.config['suppress_callback_exceptions'] = True

    # Build initial cfg_graph
    cfg_graph.graph_data = stats.evaluate('ZIN', [], 'UMS', [], 'ALL', [])
    cfg_graph.graph_data = convert_zin(cfg_graph.graph_data)

    # -----------------------------------------
    # HTML Layout
    # -----------------------------------------
    with server.app_context():
        dash_app.layout = html.Div(
            [
                html.Div(id="output-clientside"),
                html.Div(
                    [
                        get_div(*div_tree['x_A']),
                        html.Div(
                            [
                                html.Div(
                                    [
                                        html.Div(
                                            [html.P("X-Achse:"), html.Div(html.H6(header_dict['ZIN']), id="mini_x")],
                                            id="wells",
                                            className="mini_container",
                                        ),
                                        html.Div(
                                            [html.P("Y-Achse:"), html.Div(html.H6(header_dict['UMS']), id="mini_y")],
                                            id="gas",
                                            className="mini_container",
                                        ),
                                        html.Div(
                                            [html.P("Graphen:"), html.Div(html.H6(header_dict['ALL']), id="mini_g")],
                                            id="oil",
                                            className="mini_container",
                                        ),
                                        html.Div(
                                            [html.P("Toggle X und Graph:"),
                                             html.Div(html.H6("Nicht möglich"), id="mini_t")],
                                            id="water",
                                            className="mini_container",
                                        ),
                                    ],
                                    id="info-container",
                                    className="row container-display",
                                ),
                                html.Div(style={'height': '590px'}, children=[
                                    dcc.Graph(
                                        id='graph_display',
                                        figure={
                                            'data': cfg_graph.graph_data,
                                            'layout': {
                                                'modebar': {'orientation': 'v'},
                                                'legend': {'orientation': 'h',
                                                           'font': {
                                                                'family': 'sans-serif',
                                                                'size': cfg_graph.font_size_legend,
                                                                'color': 'black'
                                                            }},
                                                'font': {'family': 'sans-serif',
                                                         'size': cfg_graph.font_size_axis,
                                                         'color': 'black'},
                                                'margin': {'l': cfg_graph.margin_left,
                                                           'r': cfg_graph.margin_right,
                                                           't': cfg_graph.margin_top,
                                                           'b': cfg_graph.margin_bottom}},
                                        },
                                        config={
                                            'edits': {
                                                'legendPosition': True,
                                                'legendText': True
                                            },
                                            'toImageButtonOptions': {
                                                'format': 'svg',
                                                'filename': 'custom_image',
                                                'height': 1080,
                                                'width': 1920,
                                                'scale': 1}},
                                        style={'height': 'inherit'})
                                    ],
                                    id="countGraphContainer",
                                    className="pretty_container",
                                ),
                            ],
                            id="right-column",
                            className="nine columns",
                        ),
                    ],
                    className="row flex-display",
                ),
            ],
            id="mainContainer",
            style={"display": "flex", "flex-direction": "column"},
        )

    # -----------------------------------------
    # X-Axis callback
    # -----------------------------------------
    @dash_app.callback(
        [Output('x_axis_B', 'children'),
         Output('y_axis_A', 'children')],
        [Input('x_axis_choice', 'value')])
    def render_content(x_choice):
        x_B = get_div(*div_tree[x_choice]['x_B'])
        y_A = get_div(*div_tree[x_choice]['y_A'])
        return x_B, y_A

    # ---------------------------------------
    # Y-Axis callback
    # ---------------------------------------
    @dash_app.callback(                     # noqa: F811
        [Output('y_axis_B', 'children'),
         Output('graphs_A', 'children')],
        [Input('x_axis_choice', 'value'),
         Input('y_axis_choice', 'value')])
    def render_content(x_choice, y_choice):
        # Save the query from wrong leftover values
        if x_choice in div_tree and y_choice in div_tree[x_choice]:
            y_B = get_div(*div_tree[x_choice][y_choice]['y_B'])
            g_A = get_div(*div_tree[x_choice][y_choice]['g_A'])
            return y_B, g_A
        else:
            return html.Div(), html.Div()

    # ------------------------------------------
    # Graphs callback (Z-Axis)
    # ------------------------------------------
    @dash_app.callback(                     # noqa: F811
        Output('graphs_B', 'children'),
        [Input('x_axis_choice', 'value'),
         Input('y_axis_choice', 'value'),
         Input('graphs_choice', 'value')])
    def render_content(x_choice, y_choice, g_choice):
        # Save the query from wrong leftover values
        if x_choice in div_tree and \
            y_choice in div_tree[x_choice] and \
                g_choice in div_tree[x_choice][y_choice]:
            g_B = get_div(*div_tree[x_choice][y_choice][g_choice]['g_B'])
            return g_B
        else:
            return html.Div()

    # ---------------------------------------
    # Choices callback for mini containers
    # ---------------------------------------
    @dash_app.callback(
        [Output('mini_x', 'children'),
         Output('mini_y', 'children'),
         Output('mini_g', 'children')],
        [Input('graph_button', 'n_clicks')],
        [State('x_axis_choice', 'value'),
         State('y_axis_choice', 'value'),
         State('graphs_choice', 'value')])
    def update_containers(n_clicks,  x_choice, y_choice, g_choice):
        if n_clicks is None:
            raise PreventUpdate
        else:
            m_x = html.H6(header_dict[x_choice])
            m_y = html.H6(header_dict[y_choice])
            m_g = html.H6(header_dict[g_choice])
            return m_x, m_y, m_g

    # ------------------------------------------
    # Button callback (Update Graph)
    # ------------------------------------------
    @dash_app.callback(
        [Output('temp_output', 'children'),
         Output('graph_display', 'figure'),
         Output('mini_t', 'children')],
        [Input('graph_button', 'n_clicks')],
        [State('x_axis_choice', 'value'),
         State('x_axis_items', 'value'),
         State('y_axis_choice', 'value'),
         State('graphs_choice', 'value'),
         State('graphs_items', 'value'),
         ])
    def call_evaluate(g_clicks, x_choice, x_items, y_choice, g_choice, g_items):
        if g_clicks is None:
            raise PreventUpdate
        else:
            # Handle the None values
            x_items, y_items, g_items = correct_items(x_items, None, g_items)

            # Build the answer data (temporarily for development)
            answer = html.Div([
                html.P('Es wurde ausgewählt:'),
                html.P('X-Choice: {}'.format(x_choice)),
                html.P('X-Items: {}'.format(x_items)),
                html.P('Y-Choice: {}'.format(y_choice)),
                html.P('Y-Items: {}'.format(y_items)),
                html.P('G-Choice: {}'.format(g_choice)),
                html.P('G-Items: {}'.format(g_items))
            ])

            # Get graph data from statistics module
            cfg_graph.graph_data = stats.evaluate(x_choice, x_items, y_choice, y_items, g_choice, g_items)

            # Update x- and y-title
            cfg_graph.x_title = header_dict[x_choice]
            cfg_graph.y_title = header_dict[y_choice]

            # Convert datetime if x_choice is 'ZIN'
            if x_choice == 'ZIN' and not (cfg_graph.graph_data[0]['name'] == 'dummy'):
                cfg_graph.graph_data = convert_zin(cfg_graph.graph_data)

            # Convert customer-ids to names if g_choice is 'KUN'
            if (g_choice == 'KUN'):
                cfg_graph.graph_data = convert_kun(cfg_graph.graph_data)

            # Build the graph HTML data
            figure = {'data': cfg_graph.graph_data,
                      'layout': {
                          'modebar': {'orientation': 'v'},
                          'legend': {'orientation': 'h',
                                     'font': {
                                          'family': 'sans-serif',
                                          'size': cfg_graph.font_size_legend,
                                          'color': 'black'}},
                          'font': {'family': 'sans-serif',
                                   'size': cfg_graph.font_size_axis,
                                   'color': 'black'},
                          'margin': {'l': cfg_graph.margin_left,
                                     'r': cfg_graph.margin_right,
                                     't': cfg_graph.margin_top,
                                     'b': cfg_graph.margin_bottom}}}

            # Check if Toggle X-G is possible
            toggle_poss = toggle_possible(x_choice, g_choice, g_items)
            if toggle_poss:
                mini_t_div = html.Button('Toggle', id='toggle_button')
            else:
                mini_t_div = "Nicht möglich"

            cfg_graph.toggle = False

            return answer, figure, mini_t_div

    # ------------------------------------------
    # Button callback (Toggle Mini Container)
    # ------------------------------------------
    @dash_app.callback(
        [Output('wells', 'children'),
         Output('gas', 'children'),
         Output('oil', 'children')],
        [Input('toggle_button', 'n_clicks')],
        [State('x_axis_choice', 'value'),
         State('y_axis_choice', 'value'),
         State('graphs_choice', 'value')])
    def toggle_mini_container(n_clicks, x_choice, y_choice, g_choice):
        if n_clicks is None:
            raise PreventUpdate
        else:
            if cfg_graph.toggle:
                m_x = html.Div([html.P("X-Achse:"), html.Div(html.H6(header_dict[x_choice]), id="mini_x")])
                m_y = html.Div([html.P("Y-Achse:"), html.Div(html.H6(header_dict[y_choice]), id="mini_y")])
                m_g = html.Div([html.P("Graphen:"), html.Div(html.H6(header_dict[g_choice]), id="mini_g")])
                cfg_graph.toggle = False
                return m_x, m_y, m_g
            else:
                m_x = html.Div([html.P("X-Achse:"), html.Div(html.H6(header_dict[g_choice]), id="mini_x")])
                m_y = html.Div([html.P("Y-Achse:"), html.Div(html.H6(header_dict[y_choice]), id="mini_y")])
                m_g = html.Div([html.P("Graphen:"), html.Div(html.H6(header_dict[x_choice]), id="mini_g")])
                cfg_graph.toggle = True
                return m_x, m_y, m_g

    # ------------------------------------------
    # Button callback (Toggle Graph)
    # ------------------------------------------
    @dash_app.callback(
        Output('countGraphContainer', 'children'),
        [Input('toggle_button', 'n_clicks')])
    def toggle_graph_data(n_clicks):
        if n_clicks is None:
            raise PreventUpdate
        else:
            cfg_graph.graph_data = toggle_data(cfg_graph.graph_data)
            graph = dcc.Graph(
                        id='graph_display',
                        figure={
                            'data': cfg_graph.graph_data,
                            'layout': {
                                'xaxis': {'type': 'category'},
                                'modebar': {'orientation': 'v'},
                                'legend': {'orientation': 'h',
                                           'font': {
                                                'family': 'sans-serif',
                                                'size': cfg_graph.font_size_legend,
                                                'color': 'black'
                                            }},
                                'font': {'family': 'sans-serif',
                                         'size': cfg_graph.font_size_axis,
                                         'color': 'black'},
                                'margin': {'l': cfg_graph.margin_left,
                                           'r': cfg_graph.margin_right,
                                           't': cfg_graph.margin_top,
                                           'b': cfg_graph.margin_bottom}},
                        },
                        config={
                            'edits': {
                                'legendPosition': True,
                                'legendText': True
                            },
                            'toImageButtonOptions': {
                                'format': 'svg',
                                'filename': 'custom_image',
                                'height': 1080,
                                'width': 1920,
                                'scale': 1}},
                        style={'height': 'inherit'})

            return graph

    _protect_dashviews(dash_app)

    return dash_app.server


def toggle_possible(x_choice, g_choice, g_items) -> bool:
    """Detect if a toggle of X- and G-Axis is possible.

    Args:
        x_choice (str): User choice for x-axis.
        g_choice (str): User choice for graphs.
        g_items (list): User selected items for graphs.

    Returns:
        bool: True if toggle is possible, False if not.

    """
    if x_choice == 'PRO' or x_choice == 'SHO':
        if g_choice != 'ALL' and len(g_items) != 1:
            return True
    return False


def toggle_data(graph_data) -> list:
    """Toggle the X- and G-Axis in a graph.

    Under some conditions it is possible to toggle the x-axis und graphs data
    of a given graph_data set. This function does the toggle of this data.

    Args:
        graph_data (list):
            A list of dicts with contained data for the graph.

    Returns:
        list:
            A list of dicts with contained data for the graph. X- and G-axis are toggled.

    """
    result = []

    # Build graph axis
    # Gather all x_items, even when they're spread over the datasets
    for dataset in graph_data:
        for x_item in dataset['x']:
            contain = False
            for d in result:
                if x_item in d.values():
                    contain = True
                    break
            if not contain:
                result.append({'type': 'bar', 'name': str(x_item)})

    # Build x- and y-axis
    for graph_r in result:
        x_items = []
        y_items = []
        graph_name = graph_r['name']
        for graph_d in graph_data:
            for i, graph_d_x in enumerate(graph_d['x']):
                if graph_d_x == graph_name:
                    x_items.append(str(graph_d['name']))
                    y_items.append(str(graph_d['y'][i]))
        graph_r['x'] = x_items
        graph_r['y'] = y_items

    return result


def correct_items(x_items, y_items, g_items) -> tuple:
    """Correct special values in all the item choices.

    In some cases, the users menu allows to skip the input of items-values.
    These cases lead to the values None or 'ALL'. For satisfying the input rules
    of the Statistics- and BbHandler, these cases must be corrected to an empty list.

    Args:
        x_items (list): User choice of x-items.
        y_items (list): User choice of y-items.
        g_items (list): User choice of g-items (graphs).

    Returns:
        (list, list, list):
            Corrected lists of the x-, y- and g-items

    """
    if x_items is None:
        x_items = []
    x_items = x_items if isinstance(x_items, list) else [x_items]
    if 'ALL' in x_items:
        x_items = []
    if y_items is None:
        y_items = []
    y_items = y_items if isinstance(y_items, list) else [y_items]
    if 'ALL' in y_items:
        y_items = []
    if g_items is None:
        g_items = []
    g_items = g_items if isinstance(g_items, list) else [g_items]
    if 'ALL' in g_items:
        g_items = []
    return x_items, y_items, g_items


def convert_zin(graph_data) -> list:
    """Convert a iso date format to datetime format.

    The output of the statistics module regarding to data with time values
    comes in the iso format (YYYY-MM-DDTSS-MS). The dash graph expects this to
    be in datetime format (YYYY, MM, DD, SS, MS). This function does the conversion
    for al given graph_data set and returns it converted.

    Args:
        graph_data (list):
            A list of dicts with contained data for the graph.

    Returns:
        list:
            A list of dicts with contained data for the graph. X-axis dates are converted.

    """
    data_list = graph_data
    counter = 0
    for elem in data_list:
        x_dates = elem['x']
        x_dates_new = []
        for single_date in x_dates:
            x_dates_new.append(dateutil.parser.parse(single_date))
        graph_data[counter]['x'] = x_dates_new
        counter += 1
    return graph_data


def convert_kun(graph_data):
    """Convert customer ids to customer names.

    DashOrder does not store customer names (or any other sensible customer data) in its
    database. If the user wants to work with customer names, they get requested by Billbee
    only for the webview and get forgot afterwards (garbage collection). Therefore a
    function to convert customer ids (stored in DashOrder) to customer names (not stored in
    DashOrder) is needed.

    Args:
        graph_data (list):
            A list of dicts with contained data for the graph.

    Returns:
        list:
            A list of dicts with contained data for the graph. Customer ids are converted to names.

    """
    bbhandler = BbHandler()
    customer_names = bbhandler.get_customer_names()
    if len(customer_names) == 0:
        return graph_data
    for elem in graph_data:
        elem['name'] = customer_names[elem['name']]
    return graph_data


def get_div(enable, head, component, div_id, stage, stage_choices=None):
    """Get the HTML code for the menu.

    The user menu inside the dash application is divided into six stages:

    * 'x_A': Choice of x-axis data.
    * 'x_B': Selection of items for the x-axis.
    * 'y_A': Choice of y-axis data.
    * 'y_B': Selection of items for the y-axis.
    * 'g_A': Choice of g-axis (graphs) data.
    * 'g_B': Selection of items for the g-axis (graphs items).

    To reduce code redundance, a 'div_tree' defines the whole structure of the
    menu. The 'div_tree' is inside the config package.

    The input parameters to this function in combination with the 'div_tree'
    builds the fitting dash HTML elements for the given stage.

    Args:
        enable (bool): Shall the html.Div() be empty?.
        head (str): Headline of the returned html.Div().
        component (str): Shall be build a RadioItem or a Dropdown?.
        div_id (str): The HTML id of the Container, where the built html.Div() goes.
        stage (str): Stage to build for (see stages above).
        stage_choices (list): A list of user choices in the given stage.

    Returns:
        html.Div:
            A dash class instance containing the content for the given stage and user choices.

    """
    if not enable:
        if stage == 'g_B':
            return html.Div([html.P(" ", id='graphs_items'),
                             html.Button('Anzeigen', id='graph_button'),
                             html.Div(id='temp_output')])
        if stage == 'x_B':
            return html.Div(html.P(" ", id='x_axis_items'))
        else:
            return html.Div()

    if (stage == 'x_A') or (stage == 'y_A') or (stage == 'g_A'):
        header = html.H4(head)
        data_fields = []
        for s_c in stage_choices:
            data_fields.append({'label': header_dict[s_c], 'value': s_c})

    elif (stage == 'x_B') or (stage == 'y_B') or (stage == 'g_B'):
        header = html.H6(header_dict[head])
        if head == 'PRO':
            data_fields = stats.dbhandler.getArticles()
            data_fields.insert(0, {'label': 'Alles', 'value': 'ALL'})
            multi = True
        elif head == 'SHO':
            data_fields = stats.dbhandler.getShops()
            data_fields.insert(0, {'label': 'Alles', 'value': 'ALL'})
            multi = True
        elif head == 'PLZ':
            data_fields = [
                {'label': '0', 'value': '0'},
                {'label': '1', 'value': '1'},
                {'label': '2', 'value': '2'},
                {'label': '3', 'value': '3'},
                {'label': '4', 'value': '4'},
                {'label': '5', 'value': '5'},
                {'label': '6', 'value': '6'},
                {'label': '7', 'value': '7'},
                {'label': '8', 'value': '8'},
                {'label': '9', 'value': '9'}
            ]
            data_fields.insert(0, {'label': 'Alles', 'value': 'ALL'})
            multi = True
        elif head == 'ZIN':
            data_fields = [
                {'label': 'Alles', 'value': 'ALL'}
            ]
            multi = False
        elif head == 'KUN':
            data_fields = stats.dbhandler.getCustomers()
            bbhandler = BbHandler()
            customer_names = bbhandler.get_customer_names()
            if len(customer_names) > 0:
                for data_dict in data_fields:
                    data_dict['label'] = customer_names[data_dict['value']]
            data_fields.insert(0, {'label': 'Alles', 'value': 'ALL'})
            multi = True
        elif head == 'TAG':
            data_fields = stats.dbhandler.getTags()
            data_fields.insert(0, {'label': 'Alles', 'value': 'ALL'})
            multi = True
        elif head == 'KAT':
            data_fields = stats.dbhandler.getCategories()
            data_fields.insert(0, {'label': 'Alles', 'value': 'ALL'})
            multi = True

    if stage == 'x_A':
        stage_div = [html.Div(),
                     html.Div(id='x_axis_B'),
                     html.Div(id='y_axis_A')]
        stage_id = "cross-filter-options"
        stage_cn = "pretty_container three columns"
    elif stage == 'x_B':
        stage_div = [html.Div(),
                     html.Div(),
                     html.Div()]
        stage_id = ""
        stage_cn = ""
    elif stage == 'y_A':
        stage_div = [html.Div(),
                     html.Div(id='y_axis_B'),
                     html.Div(id='graphs_A')]
        stage_id = ""
        stage_cn = ""
    elif stage == 'g_A':
        stage_div = [html.Div(),
                     html.Div(),
                     html.Div(id='graphs_B')]
        stage_id = ""
        stage_cn = ""
    elif stage == 'g_B':
        stage_div = [html.P(" "),
                     html.Button('Anzeigen', id='graph_button'),
                     html.Div(id='temp_output')]
        stage_id = ""
        stage_cn = ""

    if component == 'dropdown':
        response = html.Div(
                        [
                           header,
                           dcc.Dropdown(
                               id=div_id,
                               multi=multi,
                               options=data_fields,
                               value='ALL'
                           ),
                           stage_div[0],
                           stage_div[1],
                           stage_div[2]
                        ],
                        id=stage_id,
                        className=stage_cn
                    )
        return response

    elif component == 'radioitems':
        response = html.Div(
                       [
                           header,
                           dcc.RadioItems(
                               id=div_id,
                               options=data_fields,
                               value=data_fields[0]['value'],
                               labelStyle={'display': 'inline-block'}
                           ),
                           stage_div[0],
                           stage_div[1],
                           stage_div[2]
                       ],
                       id=stage_id,
                       className=stage_cn
                   )
        return response
