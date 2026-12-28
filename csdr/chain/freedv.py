from csdr.chain.demodulator import BaseDemodulatorChain, FixedIfSampleRateChain, FixedAudioRateChain
from csdr.module.freedv import FreeDVModule, RADEModule
from pycsdr.modules import RealPart, Agc, Convert
from pycsdr.types import Format


class SpeechDecoderChain(BaseDemodulatorChain, FixedIfSampleRateChain, FixedAudioRateChain):
    def __init__(self, decoder):
        agc = Agc(Format.SHORT)
        agc.setMaxGain(30)
        agc.setInitialGain(3)
        workers = [
            RealPart(),
            Agc(Format.FLOAT),
            Convert(Format.FLOAT, Format.SHORT),
            decoder,
            agc,
        ]
        super().__init__(workers)

    def getFixedIfSampleRate(self) -> int:
        return 8000

    def getFixedAudioRate(self) -> int:
        return 8000

    def supportsSquelch(self) -> bool:
        return False


class FreeDV(SpeechDecoderChain):
    def __init__(self):
        super().__init__(FreeDVModule())


class RADE(SpeechDecoderChain):
    def __init__(self):
        super().__init__(RADEModule())
