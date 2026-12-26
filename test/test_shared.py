import threading
import time
from unittest import TestCase

from owrx.shared import Shared


class SharedTest(TestCase):
    def testOneInstancePerClass(self):
        class First(Shared):
            pass

        class Second(First):
            pass

        self.assertIs(First.getSharedInstance(), First.getSharedInstance())
        self.assertIsInstance(Second.getSharedInstance(), Second)
        self.assertIsNot(First.getSharedInstance(), Second.getSharedInstance())

    def testManyThreadsGetTheSame(self):
        class Slow(Shared):
            def __init__(self):
                time.sleep(0.01)

        found = []
        threads = [threading.Thread(target=lambda: found.append(Slow.getSharedInstance())) for _ in range(20)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(len(found), 20)
        self.assertEqual(len(set(map(id, found))), 1)

    def testCreatedInItsOwnWay(self):
        class Named(Shared):
            def __init__(self, name):
                self.name = name

            @classmethod
            def createShared(cls):
                return cls("x")

        self.assertEqual(Named.getSharedInstance().name, "x")
