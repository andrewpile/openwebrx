from owrx.source.airspy import AirspySource, AirspyDeviceDescription
from owrx.form.input.validator import Range


# case sensitive, be careful changing it
class HydrasdrSource(AirspySource):
    driver = "hydrasdr"


class HydrasdrDeviceDescription(AirspyDeviceDescription):
    name = "HydraSDR RFone"
    # Device only supports 2.5, 5, and 10 MSPS for now, mfg suggests it may
    # be able to do up to 80 MSPS "with custom firmware"
    sampleRateRanges = [
        Range(2500000),
        Range(5000000),
        Range(10000000),
    ]
