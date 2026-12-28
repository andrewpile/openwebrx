from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription


class EladSource(SoapyConnectorSource):
    driver = "elad"


class EladDeviceDescription(SoapyConnectorDeviceDescription):
    name = "ELAD FDM-S2"
