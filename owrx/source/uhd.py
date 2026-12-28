from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input.validator import Range


class UhdSource(SoapyConnectorSource):
    driver = "uhd"


class UhdDeviceDescription(SoapyConnectorDeviceDescription):
    name = "Ettus Research USRP device"
    # not sure since this depends of the specific model
    sampleRateRanges = [Range(0, 64000000)]
