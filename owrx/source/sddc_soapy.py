from owrx.source.soapy import SoapyConnectorSource, SoapyConnectorDeviceDescription
from owrx.form.input import Input, CheckboxInput, NumberInput
from owrx.form.input.validator import Range
from typing import List


class SddcSoapySource(SoapyConnectorSource):
    driver = "SDDC"
    soapySettings = {
        "bias_tee_hf": "UpdBiasT_HF",
        "bias_tee_vhf": "UpdBiasT_VHF",
        "adc_frequency": "adc_frequency"
    }


class SddcSoapyDeviceDescription(SoapyConnectorDeviceDescription):
    name = "BBRF103 / RX666 / RX888 / RX888 mkII (SDDC) device (via SoapySDR)"
    sampleRateRanges = [
        Range(2000000),
        Range(4000000),
        Range(8000000),
        Range(16000000),
        Range(32000000),
        Range(64000000),
    ]
    gainStages = ["RF", "IF"]

    def getInputs(self) -> List[Input]:
        return super().getInputs() + [
            CheckboxInput(
                "bias_tee_hf",
                "Enable BIAS-T for HF antenna port"
            ),
            CheckboxInput(
                "bias_tee_vhf",
                "Enable BIAS-T for VHF antenna port"
            ),
            NumberInput(
                "adc_frequency",
                "ADC Frequency (Hz)",
                infotext="ADC sampling frequency in Hz. Default 128000000 for RX-888 mkII, 64000000 for other devices. Range: 50000000-140000000 (high-ADC), 50000000-64000000 (standard)."
            ),
        ]

    def getDeviceOptionalKeys(self):
        return super().getDeviceOptionalKeys() + [
            "bias_tee_hf", "bias_tee_vhf", "adc_frequency"
        ]

    def hasAgc(self):
        return False
