from io import BytesIO
from unittest import TestCase

from owrx.controllers import BodySizeError, Controller, RequestError
from owrx.property.validators import RangeValidator


class Handler:
    def __init__(self, body, length=None):
        self.rfile = BytesIO(body)
        self.headers = {"Content-Length": str(len(body)) if length is None else length}


class RequestBodyTest(TestCase):
    def read(self, *args):
        return Controller(Handler(*args), None, {}).read_json()

    def testJson(self):
        self.assertEqual(self.read(b'{"a": 1}'), {"a": 1})

    def testNoJson(self):
        for body in [b"", b"{", b"\xff"]:
            with self.assertRaises(RequestError):
                self.read(body)

    def testBadLength(self):
        for length in ["", "-1", "many"]:
            with self.assertRaises(RequestError):
                self.read(b"{}", length)
        with self.assertRaises(BodySizeError):
            self.read(b"{}", "99999999999")


class RangeValidatorTest(TestCase):
    def testRange(self):
        validator = RangeValidator(10, 20)
        self.assertEqual([v for v in [9, 10, 20, 21, True, "15", 15.0] if validator.isValid(v)], [10, 20])
