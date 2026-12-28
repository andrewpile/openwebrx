from csdr.chain.demodulator import ServiceDemodulator, ParsingServiceDemodulator, DialFrequencyReceiver
from csdr.module.toolbox import Rtl433Module, MultimonModule, RedseaModule, CwSkimmerModule, RttySkimmerModule, LameModule
from pycsdr.modules import Convert, FmDemod, RealPart, SnrSquelch
from pycsdr.types import Format
from owrx.toolbox import PageParser, SelCallParser, EasParser, IsmParser, RdsParser, Mp3Recorder
from owrx.skimmer import CwSkimmerParser, RttySkimmerParser
from owrx.transcribe import WhisperTranscriber
from owrx.config import Config

import math
import logging

logger = logging.getLogger(__name__)


class IsmDemodulator(ParsingServiceDemodulator):
    def __init__(self, sampleRate: int = 250000, service: bool = False):
        workers = [
            Rtl433Module(sampleRate, jsonOutput = True),
            IsmParser(service=service),
        ]
        super().__init__(sampleRate, workers)


class MultimonDemodulator(ParsingServiceDemodulator):
    def __init__(self, decoders: list[str], parser):
        workers = [
            # Default analog NFM demodulator includes a few extra blocks
            FmDemod(),
            Convert(Format.FLOAT, Format.SHORT),
            MultimonModule(decoders),
            parser,
        ]
        super().__init__(22050, workers)

    def supportsSquelch(self) -> bool:
        return True

    def _convertToLinear(self, db: float) -> float:
        return float(math.pow(10, db / 10))


class PageDemodulator(MultimonDemodulator):
    def __init__(self, service: bool = False):
        super().__init__(
            ["FLEX", "POCSAG512", "POCSAG1200", "POCSAG2400"],
            PageParser(service=service)
            # Enabling squelch in background mode just to make sure
            # multimon-ng is fed data in large chunks (>=512 samples).
            # POCSAG mode will not work otherwise, due to some issue
            # in multimon-ng. In the interactive mode, similar effect
            # is achieved by the Squelch() module in the main chain.
            # THIS HAS BEEN FIXED:
            # https://github.com/EliasOenal/multimon-ng/pull/214
            #withSquelch = service
        )


class SelCallDemodulator(MultimonDemodulator):
    def __init__(self, service: bool = False):
        super().__init__(
            ["DTMF", "EEA", "EIA", "CCIR"],
            SelCallParser(service=service)
        )


class EasDemodulator(MultimonDemodulator):
    def __init__(self, service: bool = False):
        super().__init__(
            ["EAS"],
            EasParser(service=service)
        )


class ZveiDemodulator(MultimonDemodulator):
    def __init__(self, service: bool = False):
        super().__init__(
            ["ZVEI1", "ZVEI2", "ZVEI3", "DZVEI", "PZVEI"],
            SelCallParser(service=service)
        )


class RdsDemodulator(ParsingServiceDemodulator):
    def __init__(self, sampleRate: int = 171000, rbds: bool = False):
        workers = [
            Convert(Format.FLOAT, Format.SHORT),
            RedseaModule(sampleRate, rbds),
            RdsParser(),
        ]
        super().__init__(sampleRate, workers)


class CwSkimmerDemodulator(ParsingServiceDemodulator):
    def __init__(self, sampleRate: int = 96000, charCount: int = 4, service: bool = False):
        workers = [
            RealPart(),
            CwSkimmerModule(sampleRate, charCount),
            CwSkimmerParser(service),
        ]
        super().__init__(sampleRate, workers)


class RttySkimmerDemodulator(ParsingServiceDemodulator):
    def __init__(self, sampleRate: int = 96000, charCount: int = 4, service: bool = False):
        workers = [
            RealPart(),
            RttySkimmerModule(sampleRate, charCount),
            RttySkimmerParser(service),
        ]
        super().__init__(sampleRate, workers)


class AudioRecorder(ServiceDemodulator, DialFrequencyReceiver):
    def __init__(self, sampleRate: int = 24000, service: bool = False):
        # Get settings
        pm = Config.get()
        squelchLevel = pm["rec_squelch"]
        hangTime = int(sampleRate * pm["rec_hang_time"] / 1000)
        produceSilence = pm["rec_produce_silence"]
        # Initialize state
        self.sampleRate = sampleRate
        self.recorder = Mp3Recorder(service)
        self.squelch = SnrSquelch(Format.FLOAT, 2048, 512, hangTime, 0, 1, produceSilence)
        # Set recording squelch level
        self.setSquelchLevel(squelchLevel)
        workers = [
            self.squelch,
            Convert(Format.FLOAT, Format.SHORT),
            LameModule(sampleRate),
            self.recorder,
        ]
        # Connect all the workers
        super().__init__(workers)

    def setSquelchLevel(self, level: float) -> None:
        self.squelch.setThreshold(level)

    def getFixedAudioRate(self) -> int:
        return self.sampleRate

    def supportsSquelch(self) -> bool:
        return True

    def setDialFrequency(self, frequency: int) -> None:
        # Not restarting LAME, it is ok to continue on a new file
        self.recorder.setDialFrequency(frequency)


class AudioTranscriber(ServiceDemodulator, DialFrequencyReceiver):
    def __init__(self, sampleRate: int = 12000, service: bool = False):
        # Get SNR squelch settings
        pm = Config.get()
        squelchLevel = pm["speech_squelch"]
        hangTime = int(sampleRate * pm["speech_hang_time"] / 1000)
        # Use SNR squelch to avoid sending noise to transcriber
        self.sampleRate = sampleRate
        self.squelch = SnrSquelch(Format.FLOAT, 512, 512, hangTime, 0, 1, False)
        self.transcriber = WhisperTranscriber(sampleRate, service)
        self.setSquelchLevel(squelchLevel)
        workers = [
            self.squelch,
            Convert(Format.FLOAT, Format.SHORT),
            self.transcriber,
        ]
        # Connect all the workers
        super().__init__(workers)

    def setSquelchLevel(self, level: float) -> None:
        self.squelch.setThreshold(level)

    def getFixedAudioRate(self) -> int:
        return self.sampleRate

    def supportsSquelch(self) -> bool:
        return True

    def setDialFrequency(self, frequency: int) -> None:
        self.transcriber.setDialFrequency(frequency)
