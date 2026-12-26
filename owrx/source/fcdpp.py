from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input.validator import Range


class FcdppSource(SoapyConnectorSource):
    driver = "fcdpp"


class FcdppDeviceDescription(SoapyConnectorDeviceDescription):
    name = "FunCube Dongle Pro+"
    sampleRateRanges = [
        Range(96000),
        Range(192000),
    ]
