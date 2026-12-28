from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input.validator import Range


class BladerfSource(SoapyConnectorSource):
    driver = "bladerf"


class BladerfDeviceDescription(SoapyConnectorDeviceDescription):
    name = "Blade RF"
    sampleRateRanges = [Range(160000, 40000000)]
