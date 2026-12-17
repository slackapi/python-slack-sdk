import logging
import unittest

from slack_sdk.webhook.internal_utils import _debug_log_response, _redact_url_for_logging, _redact_url_in_text
from slack_sdk.webhook.webhook_response import WebhookResponse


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
        self.assertEqual(_redact_url_for_logging("/services/T000/B000/XXXX"), "(redacted)")

    def test_redact_url_in_text_without_a_url(self):
        self.assertEqual(_redact_url_in_text("Connection refused", ""), "Connection refused")

    def test_debug_log_response_redacts_the_location_header(self):
        logger = logging.getLogger("slack_sdk.webhook.test_internal_utils")
        resp = WebhookResponse(
            url="http://hooks.slack.com/services/T000/B000/XXXX",
            status_code=307,
            body="",
            headers={"Location": "https://hooks.slack.com/services/T000/B000/XXXX", "Content-Length": "0"},
        )
        with self.assertLogs(logger, level=logging.DEBUG) as cm:
            _debug_log_response(logger, resp)
        log_line = cm.output[0]
        self.assertNotIn("XXXX", log_line)
        self.assertIn("'Location': 'https://hooks.slack.com/(redacted)'", log_line)
        self.assertIn("'Content-Length': '0'", log_line)
