from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input.validator import Range


class LimeSdrSource(SoapyConnectorSource):
    driver = "lime"


class LimeSdrDeviceDescription(SoapyConnectorDeviceDescription):
    name = "LimeSDR device"
    sampleRateRanges = [Range(100000, 65000000)]
    gainStages = ["TIA", "LNA", "PGA"]
