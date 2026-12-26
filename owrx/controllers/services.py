from owrx.controllers.admin import AuthorizationMixin
from owrx.controllers.template import WebpageController
from owrx.service import Services
from owrx.web.receivers import Receivers
from owrx.web.repeaters import Repeaters
from owrx.web.eibi import EIBI
from owrx.markup import join, render
from datetime import datetime

import time
import re

import logging

logger = logging.getLogger(__name__)


class ServiceController(AuthorizationMixin, WebpageController):
    timeStarted = time.time()

    def indexAction(self):
        self.serve_template("services.html", **self.template_variables())

    def template_variables(self):
        variables = super().template_variables()
        variables["services"] = self.renderServices()
        return variables

    @staticmethod
    def renderServices():
        return render("""
                <table class='table'>
                    <tr>
                        <th>Service</th>
                        <th>SDR Profile</th>
                        <th>Frequency</th>
                    </tr>
                    {services}
                    <tr>
                        <td colspan=3>{status}</td>
                    </tr>
                </table>
        """,
            services=join(ServiceController.renderService(c) for c in Services.listAll()),
            status=ServiceController.renderStatus()
        )

    # Get last started timestamp
    @staticmethod
    def lastStarted():
        return ServiceController.timeStarted

    @staticmethod
    def lastBooted():
        try:
            with open('/proc/uptime', 'r') as f:
                return time.time() - float(f.readline().split()[0])
        except:
            return 0

    @staticmethod
    def renderTime(ts):
        ts = datetime.fromtimestamp(ts)
        td = str(datetime.now() - ts).split(".", 1)[0]
        ts = ts.astimezone().strftime("%H:%M:%S %Z, %d %b %Y")
        return ts + ", " + td + " ago"

    @staticmethod
    def renderStatus():
        def line(text, good):
            color = "#00FF00" if good else "#FF0000"
            return render("<div style='color:{0};text-align:center;'>{1}</div>\n", color, text)

        def started(what, ts):
            return line("{0} at {1}.".format(what, ServiceController.renderTime(ts)), True) if ts > 0 else ""

        def downloaded(what, ts):
            return started(what + " downloaded", ts) or line(what + " not downloaded.", False)

        return join([
            started("System booted", ServiceController.lastBooted()),
            started("Server started", ServiceController.lastStarted()),
            downloaded("Shortwave schedule", EIBI.getSharedInstance().lastDownloaded()),
            downloaded("Repeaters database", Repeaters.getSharedInstance().lastDownloaded()),
            downloaded("Receivers database", Receivers.getSharedInstance().lastDownloaded()),
        ])

    @staticmethod
    def renderService(c):
        # Choose units based on frequency
        freq = c["freq"]
        if freq >= 1000000000:
            freq = freq / 1000000000
            unit = "GHz"
        elif freq >= 30000000:
            freq = freq / 1000000
            unit = "MHz"
        elif freq >= 1000:
            freq = freq / 1000
            unit = "kHz"
        else:
            unit = "Hz"
        # Removing trailing zeros, converting mode to upper case
        freq = re.sub(r"\.?0+$", "", "{0}".format(freq))
        # Format row
        return render("<tr><td>{0}</td><td>{1} {2}</td><td>{3}{4}</td></tr>",
            c["mode"].upper(), c["sdr"], c["band"], freq, unit
        )
