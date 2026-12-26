from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input.validator import Range


class IqfileSource(SoapyConnectorSource):
    driver = "iqfile"


class IqfileDeviceDescription(SoapyConnectorDeviceDescription):
    name = "IQ File / FIFO source (SoapyIQFile)"
    sampleRateRanges = [Range(525000, 1775000)]
