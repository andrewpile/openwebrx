from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input import Input
from owrx.form.input.device import BiasTeeInput, DirectSamplingInput
from owrx.form.input.validator import Range
from typing import List


class RtlSdrSoapySource(SoapyConnectorSource):
    driver = "rtlsdr"
    soapySettings = {"direct_sampling": "direct_samp", "bias_tee": "biastee"}


class RtlSdrSoapyDeviceDescription(SoapyConnectorDeviceDescription):
    name = "RTL-SDR device (via SoapySDR)"
    sampleRateRanges = [Range(250000, 3200000)]

    def getInputs(self) -> List[Input]:
        return super().getInputs() + [BiasTeeInput(), DirectSamplingInput()]

    def getDeviceOptionalKeys(self):
        return super().getDeviceOptionalKeys() + ["bias_tee", "direct_sampling"]

    def getProfileOptionalKeys(self):
        return super().getProfileOptionalKeys() + ["bias_tee", "direct_sampling"]
