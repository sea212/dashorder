activate_this = '/var/www/vhosts/dashorder.de/venvdash/bin/activate_this.py'
with open(activate_this) as file_:
    exec(file_.read(), dict(__file__=activate_this))

import sys  # noqa: E402

from Dashorder.webapp import create_app  # noqa: E402

PROJECT_DIR = '/var/www/vhosts/dashorder.de/httpdocs/Dashorder/webapp'
sys.path.append(PROJECT_DIR)

application = create_app()
