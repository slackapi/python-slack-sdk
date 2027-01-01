import _ssl
import ctypes
import logging
import platform
import unittest
from unittest.mock import patch

from slack_sdk.socket_mode.builtin.connection import Connection, ConnectionState
from slack_sdk.socket_mode.builtin.internals import _clear_openssl_error_queue


class TestBuiltinOpenSSLErrorQueue(unittest.TestCase):
    @unittest.skipIf(platform.python_implementation() == "PyPy", "PyPy's _ssl exposes no libcrypto handle")
    def test_clears_an_error_left_on_the_openssl_queue(self):
        openssl = ctypes.CDLL(_ssl.__file__)
        openssl.ERR_peek_error.restype = ctypes.c_ulong
        openssl.BIO_new_file(b"/does-not-exist", b"r")
        self.assertNotEqual(openssl.ERR_peek_error(), 0)

        _clear_openssl_error_queue()

        self.assertEqual(openssl.ERR_peek_error(), 0)

    def test_run_until_completion_clears_the_openssl_error_queue_before_receiving(self):
        connection = Connection(url="wss://localhost/link", logger=logging.getLogger(__name__))
        state = ConnectionState()
        calls = []

        def receive_once(**kwargs):
            calls.append("receive")
            state.terminated = True
            return []

        with patch.object(Connection, "is_active", return_value=True), patch(
            "slack_sdk.socket_mode.builtin.connection._clear_openssl_error_queue",
            side_effect=lambda: calls.append("clear"),
        ), patch("slack_sdk.socket_mode.builtin.connection._receive_messages", side_effect=receive_once):
            connection.run_until_completion(state)

        self.assertEqual(calls, ["clear", "receive"])
