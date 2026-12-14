import json
import logging
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler
from unittest import TestCase

from tests.mock_web_api_server.mock_server_thread import MockServerThread


class MockHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    default_request_version = "HTTP/1.1"
    logger = logging.getLogger(__name__)

    def is_valid_token(self):
        return "authorization" in self.headers and str(self.headers["authorization"]).startswith("Bearer xoxb-")

    def is_invalid_rtm_start(self):
        return (
            "authorization" in self.headers
            and str(self.headers["authorization"]).startswith("Bearer xoxb-rtm.start")
            and str(self.path) != "/rtm.start"
        )

    def set_common_headers(self):
        self.send_header("content-type", "application/json;charset=utf-8")
        self.send_header("connection", "close")
        self.end_headers()

    def rtm_start_success(self):
        return {
            "ok": True,
            "url": getattr(self.server, "rtm_url", "ws://127.0.0.1:1"),
            "self": {"id": "U01234ABC", "name": "robotoverlord"},
            "team": {
                "domain": "exampledomain",
                "id": "T123450FP",
                "name": "ExampleName",
            },
        }

    rtm_start_failure = {
        "ok": False,
        "error": "invalid_auth",
    }

    def _handle(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if self.is_invalid_rtm_start():
            self.send_response(HTTPStatus.BAD_REQUEST)
            self.set_common_headers()
            return

        self.send_response(HTTPStatus.OK)
        self.set_common_headers()
        body = self.rtm_start_success() if self.is_valid_token() else self.rtm_start_failure
        self.wfile.write(json.dumps(body).encode("utf-8"))
        self.wfile.close()

    def do_GET(self):
        self._handle()

    def do_POST(self):
        self._handle()


def setup_mock_web_api_server(test: TestCase):
    test.thread = MockServerThread(handler=MockHandler)
    test.thread.start()


def cleanup_mock_web_api_server(test: TestCase):
    test.thread.stop()
    test.thread = None
