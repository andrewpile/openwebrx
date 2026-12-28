from csdr.chain.demodulator import ServiceDemodulator
from csdr.module.satellite import SatDumpModule
from owrx.config.core import CoreConfig

from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class SatDumpDemodulator(ServiceDemodulator):
    def __init__(self, mode: str, name: str, sampleRate: int, options: Optional[dict] = None, **kwargs):
        d = datetime.utcnow()
        self.outFolder = "{0}/satdump/{1}-{2}".format(
            CoreConfig().get_temporary_directory(),
            name,
            d.strftime('%y%m%d-%H%M%S')
        )
        self.sampleRate = sampleRate
        workers = [
            SatDumpModule(mode = mode,
                sampleRate = sampleRate,
                outFolder  = self.outFolder,
                options    = { **(options or {}), "start_timestamp" : int(d.timestamp()) },
                **kwargs
            )
        ]
        super().__init__(workers)

    def getFixedAudioRate(self) -> int:
        return self.sampleRate

    def supportsSquelch(self) -> bool:
        return False


class NoaaAptDemodulator(SatDumpDemodulator):
    def __init__(self, satellite: int = 19, service: bool = False):
        super().__init__("noaa_apt", "NOAA{0}".format(satellite), 50000, options = { "satellite_number" : satellite })


class MeteorLrptDemodulator(SatDumpDemodulator):
    def __init__(self, symbolrate: int = 72, service: bool = False):
        mode = "meteor_m2-x_lrpt_80k" if symbolrate == 80 else "meteor_m2-x_lrpt"
        super().__init__(mode, "METEOR", 150000)


class ElektroLritDemodulator(SatDumpDemodulator):
    def __init__(self, symbolrate: int = 72, service: bool = False):
        super().__init__("elektro_lrit", "ELEKTRO", 400000, frequency = 1691000000)
