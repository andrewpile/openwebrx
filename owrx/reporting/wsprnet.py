from owrx.reporting.reporter import FilteredReporter, QueueWorker
from owrx.version import openwebrx_version
from owrx.config import Config
from owrx.locator import Locator
from owrx.metrics import Metrics, CounterMetric
from urllib import request, parse
from datetime import datetime, timezone


class WsprnetReporter(FilteredReporter):
    def __init__(self):
        # max 100 entries
        self.worker = QueueWorker("wsprnet-uploader", 100, self.uploadSpot)
        self.worker.start()

        # metrics
        metrics = Metrics.getSharedInstance()
        self.spotCounter = CounterMetric()
        metrics.addMetric("wsprnet.spots", self.spotCounter)

    def stop(self):
        self.worker.stop()

    def spot(self, spot):
        if self.worker.put(spot):
            self.spotCounter.inc()

    def getSupportedModes(self):
        return ["WSPR", "FST4W"]

    def _getMode(self, spot):
        interval = round(spot["interval"] / 60)
        # FST4W modes are mapped not to conflict with WSPR modes 2 and 15:
        if spot["mode"] != "WSPR" and interval in [2, 15]:
            return interval + 1
        return interval

    def uploadSpot(self, spot):
        config = Config.get()
        # function=wspr&date=210114&time=1732&sig=-15&dt=0.5&drift=0&tqrg=7.040019&tcall=DF2UU&tgrid=JN48&dbm=37&version=2.3.0-rc3&rcall=DD5JFK&rgrid=JN58SC&rqrg=7.040047&mode=2
        # {'timestamp': 1610655960000, 'db': -23.0, 'dt': 0.3, 'freq': 7040048, 'drift': -1, 'msg': 'LA3JJ JO59 37', 'callsign': 'LA3JJ', 'locator': 'JO59', 'mode': 'WSPR'}
        date = datetime.fromtimestamp(spot["timestamp"] / 1000, tz=timezone.utc)
        data = parse.urlencode(
            {
                "function": "wspr",
                "date": date.strftime("%y%m%d"),
                "time": date.strftime("%H%M"),
                "sig": spot["db"],
                "dt": spot["dt"],
                # FST4W does not have drift
                "drift": spot["drift"] if "drift" in spot else 0,
                "tqrg": spot["freq"] / 1e6,
                "tcall": spot["callsign"],
                "tgrid": spot["locator"],
                "dbm": spot["dbm"],
                "version": openwebrx_version,
                "rcall": config["wsprnet_callsign"],
                "rgrid": Locator.fromCoordinates(config["receiver_gps"]),
                "mode": self._getMode(spot),
            }
        ).encode()
        request.urlopen("http://wsprnet.org/post/", data, timeout=60)
