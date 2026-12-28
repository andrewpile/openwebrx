from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input.validator import Range


class RadioberrySource(SoapyConnectorSource):
    driver = "radioberry"


class RadioberryDeviceDescription(SoapyConnectorDeviceDescription):
    name = "RadioBerry"
    sampleRateRanges = [
        Range(48000),
        Range(96000),
        Range(192000),
        Range(384000),
    ]
