import sys
import unittest
from http.client import IncompleteRead
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "loaders"))
import tekken_replays


class TekkenRetry(unittest.TestCase):
    def test_a_connection_cut_mid_reply_is_retried(self):
        cut, good = MagicMock(), MagicMock()
        cut.__enter__.return_value.read.side_effect = IncompleteRead(b"[")
        good.__enter__.return_value.read.return_value = b"[]"
        good.__enter__.return_value.headers = {}
        with (
            patch("tekken_replays.urllib.request.urlopen", side_effect=[cut, good]) as urlopen,
            patch("tekken_replays.time.sleep"),
        ):
            self.assertEqual(tekken_replays.fetch_window(700), [])
        self.assertEqual(urlopen.call_count, 2)


if __name__ == "__main__":
    unittest.main()
