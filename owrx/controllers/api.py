from . import Controller
from owrx.feature import FeatureDetector


class ApiController(Controller):
    def indexAction(self):
        self.send_json(FeatureDetector().feature_report())
