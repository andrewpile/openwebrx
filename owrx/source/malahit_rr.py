from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input import Input, CheckboxInput, NumberInput
from owrx.form.input.validator import Range, RangeValidator
from typing import List


class MalahitRrSource(SoapyConnectorSource):
    driver = "malahitrr"
    soapySettings = {
        "biasT"       : "biasT",
        "highZ"       : "highZ",
        "lna"         : "lna",
        "attenuator"  : "attenuator"
    }


class MalahitRrDeviceDescription(SoapyConnectorDeviceDescription):
    name = "Malahit Remote Radio device"
    sampleRateRanges = [ Range(650000), Range(744192), Range(912000) ]

    def getInputs(self) -> List[Input]:
        return super().getInputs() + [
            CheckboxInput(
                "biasT",
                "External antenna power output (Bias-T)",
            ),
            CheckboxInput(
                "highZ",
                "High-impedance antenna input",
            ),
            CheckboxInput(
                "lna",
                "Low-noise amplifier (LNA)",
            ),
            NumberInput(
                "attenuator",
                "Attenuation level",
                validator=RangeValidator(0, 30),
            ),
        ]

    def hasAgc(self):
        return False

    def getDeviceOptionalKeys(self):
        return super().getDeviceOptionalKeys() + ["biasT", "highZ", "lna", "attenuator"]

    def getProfileOptionalKeys(self):
        return super().getProfileOptionalKeys() + ["biasT", "highZ", "lna", "attenuator"]
