import socket
import threading
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, patch

from owrx.websocket import FrameParser, ProtocolError, WebSocketConnection


def frame(payload: bytes, opcode: int = 1, final: bool = True, masked: bool = True) -> bytes:
    size = len(payload)
    if size > 0xFFFF:
        length, extra = 127, size.to_bytes(8, "big")
    elif size > 125:
        length, extra = 126, size.to_bytes(2, "big")
    else:
        length, extra = size, b""
    key = bytes([1, 2, 3, 4]) if masked else b""
    data = bytes(b ^ key[i % 4] for i, b in enumerate(payload)) if masked else payload
    return bytes([(0x80 if final else 0) | opcode, (0x80 if masked else 0) | length]) + extra + key + data


class FrameParserTest(TestCase):
    def setUp(self):
        self.parser = FrameParser()

    def feed(self, data):
        return list(self.parser.feed(data))

    def testSizes(self):
        for size in [0, 1, 5, 125, 126, 65535, 65536, 200000]:
            payload = bytes(i % 251 for i in range(size))
            for masked in [True, False]:
                self.assertEqual(self.feed(frame(payload, masked=masked)), [(1, payload)])

    def testArrivesInPieces(self):
        data = frame(b"x" * 300) + frame(b"second", 2)
        result = []
        for i in range(len(data)):
            result += self.feed(data[i:i + 1])
        self.assertEqual(result, [(1, b"x" * 300), (2, b"second")])

    def testMessageInParts(self):
        data = frame(b"one ", final=False) + frame(b"ping", 9) + frame(b"two ", 0, False) + frame(b"three", 0)
        self.assertEqual(self.feed(data), [(9, b"ping"), (1, b"one two three")])

    def assertFails(self, code, data):
        with self.assertRaises(ProtocolError) as context:
            self.feed(data)
        self.assertEqual(context.exception.code, code)

    def testTooLong(self):
        self.assertFails(1009, bytes([0x81, 0xFF]) + (2 ** 40).to_bytes(8, "big"))

    def testTooLongInParts(self):
        part = b"x" * 600000
        self.assertEqual(self.feed(frame(part, final=False)), [])
        self.assertFails(1009, frame(part, 0, False))

    def testPartsOutOfOrder(self):
        self.assertFails(1002, frame(b"x", 0))


class SilentConnectionTest(TestCase):
    def setUp(self):
        for name, value in [("pingInterval", 0.1), ("pingTimeout", 0.2), ("checkInterval", 0.02)]:
            patcher = patch.object(WebSocketConnection, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        server, self.client = socket.socketpair()
        self.addCleanup(self.client.close)
        self.addCleanup(server.close)
        self.client.settimeout(2)
        handler = SimpleNamespace(
            connection=server, rfile=server.makefile("rb"), wfile=server.makefile("wb", buffering=0),
            headers={"Upgrade": "websocket", "Sec-WebSocket-Key": "x"},
        )
        connection = WebSocketConnection(handler, MagicMock(timeout=None))
        self.client.recv(4096)
        self.thread = threading.Thread(target=connection.handle, daemon=True)
        self.thread.start()

    def testClosedWithoutAnswer(self):
        self.assertEqual(self.client.recv(2), b"\x89\x00")
        self.thread.join(2)
        self.assertFalse(self.thread.is_alive())

    def testStaysOpenWithAnswers(self):
        for _ in range(4):
            self.assertEqual(self.client.recv(2), b"\x89\x00")
            self.client.sendall(frame(b"", 10))
        self.assertTrue(self.thread.is_alive())
        self.client.sendall(frame(b"", 8))
        self.thread.join(2)
        self.assertFalse(self.thread.is_alive())
