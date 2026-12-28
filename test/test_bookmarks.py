from unittest import TestCase
from unittest.mock import Mock, patch

from owrx.bookmarks import Bookmark, Bookmarks
from owrx.property import PropertyLayer


class BookmarkSubscriptionTest(TestCase):
    def testCancel(self):
        config = PropertyLayer(receiver_country="", bandplan_region=0)
        with patch("owrx.bookmarks.Config.get", return_value=config), \
                patch("owrx.bookmarks.CoreConfig") as core:
            core.return_value.get_data_directory.return_value = "/nonexistent"
            bookmarks = Bookmarks()
        callback = Mock()
        subscription = bookmarks.subscribe((0, 100), callback)
        bookmark = Bookmark({"name": "x", "frequency": 50, "modulation": "am"})
        bookmarks.notifySubscriptions(bookmark)
        callback.assert_called_once()
        subscription.cancel()
        bookmarks.notifySubscriptions(bookmark)
        callback.assert_called_once()
