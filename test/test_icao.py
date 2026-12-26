from unittest import TestCase

from owrx.aircraft.icao import IcaoCountry, IcaoRegistration


class IcaoTest(TestCase):
    def testRegistration(self):
        cases = [
            # United States
            (0xA00001, "N1"), (0xA00002, "N1A"), (0xADF7C7, "N99999"), (0xA061D9, "N12345"),
            # Japan
            (0x840000, "JA0000"), (0x84000A, "JA000A"), (0x840154, "JA00AA"), (0x86CE6C, "JA801A"), (0x840000 + 216015, "JA99ZZ"),
            # South Korea
            (0x71BA00, "HL7200"), (0x71C000, "HL8000"), (0x71C299, "HL8299"),
            # Numbers
            (0x140000, "RA-00000"), (0x140000 + 85684, "RA-85684"), (0x0B03E8, "CU-T1000"),
            # Letters
            (0x390000, "F-GAAA"), (0x3C4421, "D-AAAA"), (0xC00001, "C-FAAA"), (0xC044A9, "C-GAAA"),
            (0x4B8421, "TC-AAA"), (0x460000, "OH-AAA"),
            # Not known
            (0x83FFFF, None), (0x840000 + 229840, None), (0xA00000, None), (0xADF7C8, None), (0, None),
        ]
        for icao, registration in cases:
            with self.subTest(icao=hex(icao)):
                self.assertEqual(IcaoRegistration.find(icao), registration)

    def testCountry(self):
        for icao, code in [(0xA00001, "US"), (0x840000, "JP"), (0x71BA00, "KR"), (0x3C4421, "DE"), (0xC00001, "CA")]:
            with self.subTest(icao=hex(icao)):
                self.assertEqual(IcaoCountry.find(icao)[1], code)
