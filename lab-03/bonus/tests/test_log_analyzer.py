import sys
import unittest
from pathlib import Path

BONUS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BONUS_DIR))

from log_analyzer import analyze_logs, parse_log_line


class TestLogAnalyzer(unittest.TestCase):

    def test_valid_log_line(self):
        line = '192.168.1.10 - - [09/Dec/2026:12:00:00 +0200] "GET / HTTP/1.1" 200 123 "-" "Mozilla/5.0"'
        result = parse_log_line(line)
        self.assertIsNotNone(result)
        self.assertEqual(result["ip"], "192.168.1.10")
        self.assertEqual(result["status"], 200)

    def test_invalid_log_line(self):
        self.assertIsNone(parse_log_line("Invalid log line"))

    def test_invalid_date(self):
        line = '192.168.1.10 - - [invalid-date] "GET / HTTP/1.1" 200 123 "-" "Mozilla/5.0"'
        self.assertIsNone(parse_log_line(line))

    def test_analyze_logs(self):
        report = analyze_logs(BONUS_DIR / "sample.log", top_n=3)
        self.assertEqual(report["total_lines"], 8)
        self.assertEqual(report["valid_lines"], 6)
        self.assertEqual(report["invalid_lines"], 2)
        self.assertEqual(report["top_ips"][0]["ip"], "192.168.1.10")
        self.assertEqual(report["status_classes"]["2xx"], 3)
        self.assertEqual(report["peak_hour"], "12:00")


if __name__ == "__main__":
    unittest.main()
