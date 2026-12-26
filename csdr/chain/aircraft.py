from csdr.chain.demodulator import ParsingServiceDemodulator
from csdr.module.aircraft import DumpHfdlModule, DumpVdl2Module, Dump1090Module, Dump978Module, AcarsDecModule
from owrx.aircraft import HfdlParser, Vdl2Parser, AdsbParser, AcarsParser, UatParser
from pycsdr.modules import Convert, Agc
from pycsdr.types import Format

import os
import logging

logger = logging.getLogger(__name__)


class HfdlDemodulator(ParsingServiceDemodulator):
    def __init__(self, service: bool = False):
        workers = [
            Agc(Format.COMPLEX_FLOAT),
            DumpHfdlModule(12000, jsonOutput = True),
            HfdlParser(service=service),
        ]
        super().__init__(12000, workers)


class Vdl2Demodulator(ParsingServiceDemodulator):
    def __init__(self, service: bool = False):
        workers = [
            Agc(Format.COMPLEX_FLOAT),
            Convert(Format.COMPLEX_FLOAT, Format.COMPLEX_SHORT),
            DumpVdl2Module(105000, jsonOutput = True),
            Vdl2Parser(service=service),
        ]
        super().__init__(105000, workers)


class AdsbDemodulator(ParsingServiceDemodulator):
    def __init__(self, service: bool = False, jsonFile: str = "/tmp/dump1090/aircraft.json"):
        jsonFolder = os.path.dirname(jsonFile) if jsonFile else None
        workers = [
            Convert(Format.COMPLEX_FLOAT, Format.COMPLEX_SHORT),
            Dump1090Module(rawOutput = True, jsonFolder = jsonFolder),
            AdsbParser(service=service, jsonFile=jsonFile),
        ]
        super().__init__(2400000, workers)


class UatDemodulator(ParsingServiceDemodulator):
    def __init__(self, service: bool = False, jsonFile: str = "/tmp/dump978/aircraft.json"):
        workers = [
            Dump978Module(jsonOutput = True),
            UatParser(service=service),
        ]
        super().__init__(2083334, workers)


class AcarsDemodulator(ParsingServiceDemodulator):
    def __init__(self, service: bool = False):
        workers = [
            AcarsDecModule(12000, jsonOutput = True),
            AcarsParser(service=service),
        ]
        super().__init__(12000, workers)
