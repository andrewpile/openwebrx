from unittest import TestCase
from unittest.mock import patch

from owrx.meshtastic import MeshtasticCache

DAY = 86400


class MeshtasticCacheTest(TestCase):
    def setUp(self):
        for patcher in [patch("owrx.meshtastic.Storage"), patch.object(MeshtasticCache, "saveNodeCache")]:
            self.save = patcher.start()
            self.addCleanup(patcher.stop)
        with patch.object(MeshtasticCache, "loadNodeCache", return_value={}):
            self.cache = MeshtasticCache()

    def testPrune(self):
        now = 1.8e9
        nodes = {1: {"seen": now - DAY}, 2: {"seen": now - 8 * DAY}, 3: {"seen": 12345.6}, 4: {"seen": now + 8 * DAY}}
        with patch("owrx.meshtastic.time.time", return_value=now):
            self.assertEqual(set(self.cache.pruneNodes(nodes)), {1})

    def testDropsOldest(self):
        with patch.object(MeshtasticCache, "CACHE_MAX", 3):
            for node in [1, 2, 3, 1, 4]:
                self.cache.cacheNode(node, {"lat": node})
            self.cache.cacheNode(1, {"lon": 5})
        self.assertEqual(set(self.cache.nodeCache), {1, 3, 4})
        self.assertEqual((self.cache.getNode(1)["lat"], self.cache.getNode(1)["lon"]), (1, 5))

    def testPrunesWhenSaving(self):
        self.cache.nodeCache = {1: {"seen": 0}}
        self.cache.lastSave -= 2 * MeshtasticCache.CACHE_SAVE_INTERVAL
        self.cache.cacheNode(2, {"lat": 1})
        self.save.assert_called_once()
        self.assertEqual(set(self.cache.nodeCache), {2})
