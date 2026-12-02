import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import api_monitor


class ApiMonitorTests(unittest.TestCase):

    @patch("api_monitor.urllib.request.urlopen")
    def test_successful_response(self, mock_urlopen):
        mock_urlopen.return_value.__enter__.return_value.status = 200

        target = {
            "name": "Test",
            "url": "https://example.com",
            "expected_status": 200,
            "timeout": 5,
            "max_response_time": 10
        }

        result = api_monitor.check_target(target)

        self.assertIsNone(result["failure_type"])
        self.assertEqual(result["status"], 200)

    @patch("api_monitor.urllib.request.urlopen")
    def test_unexpected_status(self, mock_urlopen):
        mock_urlopen.side_effect = HTTPError(
            "https://example.com", 418, "Error", {}, None
        )

        target = {
            "name": "Test",
            "url": "https://example.com",
            "expected_status": 200,
            "timeout": 5,
            "max_response_time": 10
        }

        result = api_monitor.check_target(target)

        self.assertEqual(result["failure_type"], "unexpected_status")
        self.assertEqual(result["status"], 418)


if __name__ == "__main__":
    unittest.main()
