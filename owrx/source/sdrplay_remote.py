from typing import List

from owrx.source.soapy_remote import SoapyRemoteSource, SoapyRemoteDeviceDescription
from owrx.source.sdrplay import SdrplayDeviceDescription
from owrx.form.input import Input, CheckboxInput, NumberInput
from owrx.form.input.device import BiasTeeInput, GainInput
from owrx.form.input.validator import Range, RangeValidator


SDRPLAY_SETTINGS = {
    "bias_tee": "biasT_ctrl",
    "rf_notch": "rfnotch_ctrl",
    "dab_notch": "dabnotch_ctrl",
    "iq_correction": "iqcorr_ctrl",
    "rfgain_sel": "rfgain_sel",
    "agc_setpoint": "agc_setpoint",
}


class SdrplayRemoteSource(SoapyRemoteSource):
    soapySettings = SDRPLAY_SETTINGS

    def buildSoapyDeviceParameters(self, parsed, values):
        # The dedicated source always selects the remote SDRplay driver.
        return super().buildSoapyDeviceParameters(parsed, {**values, "remote_driver": "sdrplay"})


class SdrplayRemoteDeviceDescription(SoapyRemoteDeviceDescription):
    def getName(self):
        return "SDRplay device connected to a SoapyRemote server"

    def getInputs(self) -> List[Input]:
        inputs = [i for i in super().getInputs()
                  if i.id not in ("rf_gain", "remote_driver")]
        return inputs + [
            GainInput("rf_gain", "IF gain reduction", has_agc=self.hasAgc()),
            NumberInput(
                "rfgain_sel", "RF gain reduction",
                infotext="LNA gain state. Valid values depend on model and frequency.",
                validator=RangeValidator(0, 27),
            ),
            NumberInput(
                "agc_setpoint", "AGC setpoint", append="dBFS",
                infotext="Hardware AGC target level. Default: -30 dBFS.",
                validator=RangeValidator(-60, 0),
            ),
            CheckboxInput("iq_correction", "Enable IQ correction"),
            BiasTeeInput(),
            CheckboxInput("rf_notch", "Enable RF notch filter"),
            CheckboxInput("dab_notch", "Enable DAB notch filter"),
        ]

    def getDeviceOptionalKeys(self):
        keys = [k for k in super().getDeviceOptionalKeys() if k != "remote_driver"]
        return keys + list(SDRPLAY_SETTINGS)

    def getProfileOptionalKeys(self):
        return super().getProfileOptionalKeys() + list(SDRPLAY_SETTINGS)

    def getSampleRateRanges(self) -> List[Range]:
        return SdrplayDeviceDescription().getSampleRateRanges()
