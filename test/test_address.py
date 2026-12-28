from unittest import TestCase

from owrx.address import clientIp, parseIp


class ClientIpTest(TestCase):
    def check(self, expected, *args):
        self.assertEqual(clientIp(*args), parseIp(expected))

    def testDirect(self):
        self.check("93.184.216.34", "93.184.216.34")
        self.check("192.168.1.5", "::ffff:192.168.1.5")

    def testPublicPeerCannotClaimAnotherAddress(self):
        self.check("93.184.216.34", "93.184.216.34", ["10.0.0.1"])

    def testLocalProxy(self):
        self.check("93.184.216.34", "127.0.0.1", ["93.184.216.34"])
        self.check("93.184.216.34", "127.0.0.1", ["10.0.0.1, 93.184.216.34"])
        self.check("93.184.216.34", "127.0.0.1", ["10.0.0.1", "93.184.216.34"])

    def testTrustedProxies(self):
        trusted = ["172.67.1.1", "10.0.0.2"]
        self.check("93.184.216.34", "172.67.1.1", ["10.9.9.9, 93.184.216.34", "10.0.0.2"], trusted)
        self.check("10.0.0.7", "10.0.0.7", ["93.184.216.34"], trusted)
        self.check("93.184.216.34", "127.0.0.1", ["93.184.216.34"], trusted)

    def testInvalidText(self):
        self.assertIsNone(clientIp("127.0.0.1", ["<b>"]))
        self.assertIsNone(parseIp("<b>"))

    def testPorts(self):
        self.check("93.184.216.34", "127.0.0.1", ["93.184.216.34:5678"])
        self.check("2001:4860::1", "127.0.0.1", ["[2001:4860::1]:5678"])
        self.check("2001:4860::1", "127.0.0.1", ["2001:4860::1"])
