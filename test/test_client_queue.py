from queue import Queue
from unittest import TestCase

from owrx.connection import Client


class TestClient(Client):
    def handleTextMessage(self, conn, message):
        pass

    def handleClose(self):
        pass


class Connection:
    def __init__(self):
        self.sent = Queue()

    def send(self, data):
        if data == "bad":
            raise ValueError("Out of range float values are not JSON compliant")
        self.sent.put(data)
        return True

    def close(self, socketError):
        pass


class ClientQueueTest(TestCase):
    def testGoesOnAfterBadMessage(self):
        connection = Connection()
        client = TestClient(connection)
        with self.assertLogs("owrx.connection", "ERROR"):
            for data in ["first", "bad", "last"]:
                client.mp_send(data)
            self.assertEqual([connection.sent.get(timeout=5) for _ in range(2)], ["first", "last"])
        client.close()
