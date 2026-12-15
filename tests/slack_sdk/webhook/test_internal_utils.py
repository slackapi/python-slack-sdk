import unittest

from slack_sdk.webhook.internal_utils import _redact_url_for_logging


class TestInternalUtils(unittest.TestCase):
    def test_redact_url_for_logging(self):
        self.assertEqual(
            _redact_url_for_logging("https://hooks.slack.com/services/T000/B000/XXXX"),
            "https://hooks.slack.com/(redacted)",
        )
        self.assertEqual(
            _redact_url_for_logging("https://user:pass@hooks.slack.com:443/actions/T000/1/XXXX"),
            "https://hooks.slack.com:443/(redacted)",
        )
        self.assertEqual(_redact_url_for_logging("https://[bad/services/T000"), "(redacted)")
