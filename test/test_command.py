from owrx.command import Argument, CommandMapper, Flag, Option
from unittest import TestCase
import shlex


class CommandMapperTest(TestCase):
    def map(self, values):
        mappings = {"device": Option("-d"), "gain": Option("--gain").setSpacer("="), "swap": Flag("-i"), "file": Argument()}
        return CommandMapper().setBase("test").setMappings(mappings).map(values)

    def testPlainValuesAreLeftAlone(self):
        values = {"device": "driver=airspyhf,serial=5", "gain": -1.5, "swap": True, "file": "a.iq"}
        self.assertEqual(self.map(values), "test -d driver=airspyhf,serial=5 --gain=-1.5 -i a.iq")

    def testValuesStayInOnePiece(self):
        for value in ["with space", 'a "quoted" name', "it's", "a;b|c$(d)`e`"]:
            with self.subTest(value=value):
                self.assertEqual(shlex.split(self.map({"device": value, "file": value})), ["test", "-d", value, value])
