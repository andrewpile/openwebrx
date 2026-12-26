from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input.validator import Range


class AirspyhfSource(SoapyConnectorSource):
    driver = "airspyhf"


class AirspyhfDeviceDescription(SoapyConnectorDeviceDescription):
    name = "Airspy HF+ or Discovery"
    sampleRateRanges = [
        Range(192000),
        Range(256000),
        Range(384000),
        Range(456000),
        Range(512000),
        Range(650000),
        Range(768000),
        Range(912000),
        Range(1024000),
        Range(1475000),
    ]

    def supportsPpm(self):
        # not currently supported by the SoapySDR module.
        return False
