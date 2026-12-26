from unittest import TestCase
from unittest.mock import Mock

from owrx.property import PropertyCarousel, PropertyLayer, PropertyStack


class PropertySubscriptionsTest(TestCase):
    """Whatever is built on top of a layer may only subscribe to it for as long as it has subscribers itself."""

    def setUp(self):
        self.layer = PropertyLayer(a=1, b=2)

    def check(self, manager):
        self.assertEqual(self.layer.subscribers, [])
        first, second = Mock(), Mock()
        subscriptions = [manager.wire(first), manager.wireProperty("a", second)]
        self.assertEqual(len(self.layer.subscribers), 1)
        self.layer["a"] += 1
        first.assert_called_once_with({"a": self.layer["a"]})
        second.assert_called_with(self.layer["a"])

        subscriptions[0].cancel()
        subscriptions[0].cancel()
        self.assertEqual(len(self.layer.subscribers), 1)
        subscriptions[1].cancel()
        self.assertEqual(self.layer.subscribers, [])
        self.layer["a"] += 1
        first.assert_called_once()
        self.assertEqual(manager["a"], self.layer["a"])

    def testFilter(self):
        filter = self.layer.filter("a")
        self.check(filter)
        self.check(filter)

    def testDelegator(self):
        self.check(self.layer.readonly())

    def testStack(self):
        stack = PropertyStack()
        stack.addLayer(0, self.layer)
        self.check(stack)
        self.check(stack.filter("a"))

    def testStackLayersComeAndGo(self):
        stack = PropertyStack()
        callback = Mock()
        subscription = stack.wire(callback)
        stack.addLayer(0, self.layer)
        self.assertEqual(len(self.layer.subscribers), 1)
        stack.removeLayer(self.layer)
        self.assertEqual(self.layer.subscribers, [])
        stack.addLayer(0, self.layer)
        subscription.cancel()
        self.assertEqual(self.layer.subscribers, [])
        stack.removeLayer(self.layer)

    def testCarousel(self):
        carousel = PropertyCarousel()
        carousel.addLayer("x", self.layer)
        carousel.switch("x")
        self.check(carousel)
        subscription = carousel.wire(Mock())
        carousel.switch()
        self.assertEqual(self.layer.subscribers, [])
        carousel.switch("x")
        self.assertEqual(len(self.layer.subscribers), 1)
        subscription.cancel()
