import subprocess
from unittest import TestCase
from unittest.mock import patch

from owrx.storage import Storage


class ConvertImageTest(TestCase):
    config = {
        "image_compress": True,
        "image_compress_level": 9,
        "image_compress_filter": 5,
        "image_quantize": True,
        "image_quantize_colors": 256,
    }

    def testCommandIsAllText(self):
        with patch("owrx.storage.Config.get", return_value=self.config), \
                patch("owrx.storage.os.unlink"), \
                patch.object(subprocess, "check_call") as call:
            Storage.convertImage("/tmp/picture.bmp")
        params = call.call_args[0][0]
        self.assertTrue(all(isinstance(p, str) for p in params), params)
        self.assertEqual(params[-1], "/tmp/picture.png")
