from abc import ABCMeta
from owrx.command import Option
from owrx.source.connector import ConnectorSource, ConnectorDeviceDescription
from typing import List
from owrx.form.input import Input, NumberInput, TextInput
from owrx.form.input.validator import Range, RangeValidator
from owrx.form.input.device import GainInput
from owrx.soapy import SoapySettings


class SoapyConnectorSource(ConnectorSource, metaclass=ABCMeta):
    # to be set by child classes, to be able to build a driver-based device selector by default.
    # must be the corresponding soapy driver identifier.
    driver = None

    # to be set by child classes that have device-specific settings.
    # maps the names of our properties to the names of the soapy settings.
    soapySettings = {}

    def getCommandMapper(self):
        return (
            super()
            .getCommandMapper()
            .setBase("soapy_connector")
            .setMappings(
                {
                    "antenna": Option("-a"),
                    "soapy_settings": Option("-t"),
                    "channel": Option("-n"),
                }
            )
        )

    def getDriver(self):
        return self.driver

    def getEventNames(self):
        return super().getEventNames() + list(self.getSoapySettingsMappings().keys())

    def buildSoapyDeviceParameters(self, parsed, values):
        """
        this method always attempts to inject a driver= part into the soapysdr query, depending on what connector was used.
        this prevents the soapy_connector from using the wrong device in scenarios where there's no same-type sdrs.
        """
        parsed = [v for v in parsed if "driver" not in v]
        parsed += [{"driver": self.getDriver()}]
        return parsed

    def getSoapySettingsMappings(self):
        return self.soapySettings

    def buildSoapySettings(self, values):
        settings = {}
        for k, v in self.getSoapySettingsMappings().items():
            if k in values and values[k] is not None:
                settings[v] = self.convertSoapySettingsValue(values[k])
        return settings

    def encodeSoapySettings(self, values):
        return ",".join("{0}={1}".format(k, v) for k, v in self.buildSoapySettings(values).items())

    def convertSoapySettingsValue(self, value):
        if isinstance(value, bool):
            return "true" if value else "false"
        return value

    def getCommandValues(self):
        values = super().getCommandValues()
        # compose device name
        if "device" in values and values["device"] is not None:
            parsed = SoapySettings.parse(values["device"])
        else:
            parsed = []
        modified = self.buildSoapyDeviceParameters(parsed, values)
        values["device"] = SoapySettings.encode(modified)
        # ignore empty antenna type
        if "antenna" in values and not values["antenna"]:
            del values["antenna"]
        # compose Soapy settings line
        settings = self.encodeSoapySettings(values)
        if len(settings):
            values["soapy_settings"] = settings
        return values

    def onPropertyChange(self, changes):
        mappings = self.getSoapySettingsMappings()
        affectsSettings = False
        forward = {}
        for prop, value in changes.items():
            if prop in mappings.keys():
                affectsSettings = True
            else:
                forward[prop] = value
        if affectsSettings:
            forward["settings"] = self.encodeSoapySettings(self.props)
        super().onPropertyChange(forward)


class SoapyConnectorDeviceDescription(ConnectorDeviceDescription):
    # to be set by child classes
    name = None
    sampleRateRanges = None
    gainStages = None

    def getName(self):
        return self.name

    def getSampleRateRanges(self) -> List[Range]:
        return super().getSampleRateRanges() if self.sampleRateRanges is None else self.sampleRateRanges

    def getInputs(self) -> List[Input]:
        inputs = super().getInputs() + [
            TextInput(
                "device",
                "Device identifier",
                infotext='SoapySDR device identifier string (example: "serial=123456789")',
            ),
            GainInput(
                "rf_gain",
                "Device Gain",
                gain_stages=self.getGainStages(),
                has_agc=self.hasAgc(),
            ),
            TextInput(
                "antenna",
                "Antenna",
            ),
        ]
        if self.getNumberOfChannels() > 1:
            inputs += [
                NumberInput(
                    "channel",
                    "Select SoapySDR Channel",
                    validator=RangeValidator(0, self.getNumberOfChannels() - 1)
                )
            ]
        return inputs

    def getNumberOfChannels(self) -> int:
        """
        can be overridden for sdr devices that have multiple channels. will allow the user to select a channel from
        the device selection screen if > 1
        """
        return 1

    def getDeviceOptionalKeys(self):
        return super().getDeviceOptionalKeys() + ["device", "rf_gain", "antenna", "channel"]

    def getProfileOptionalKeys(self):
        return super().getProfileOptionalKeys() + ["antenna"]

    def getGainStages(self):
        return self.gainStages
