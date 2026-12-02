import logging
import time
import unittest
from random import randint
from threading import Thread
from unittest.mock import patch

import pytest

from slack_sdk.errors import SlackClientConfigurationError, SlackClientNotConnectedError
from slack_sdk.socket_mode.builtin.connection import ConnectionState
from slack_sdk.socket_mode.request import SocketModeRequest

from slack_sdk.socket_mode.client import BaseSocketModeClient

from slack_sdk import WebClient
from slack_sdk.socket_mode import SocketModeClient
from tests.slack_sdk.socket_mode.mock_socket_mode_server import (
    start_socket_mode_server,
    socket_mode_envelopes,
    socket_mode_hello_message,
    stop_socket_mode_server,
)
from tests.slack_sdk.socket_mode.mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server

import sys


class SlowConnectionState(ConnectionState):
    def __init__(self):
        time.sleep(0.5)
        super().__init__()


class TestInteractionsBuiltin(unittest.TestCase):
    logger = logging.getLogger(__name__)

    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)
        self.web_client = WebClient(
            token="xoxb-api_test",
            base_url="http://localhost:8888",
        )
        start_socket_mode_server(self, 3011)

    def tearDown(self):
        cleanup_mock_web_api_server(self)
        stop_socket_mode_server(self)

    def test_buffer_size_validation(self):
        try:
            SocketModeClient(app_token="xapp-A111-222-xyz", receive_buffer_size=1)
            self.fail("SlackClientConfigurationError is expected here")
        except SlackClientConfigurationError:
            pass

    def test_interactions(self):
        default_recursion_limit = sys.getrecursionlimit()  # will restore later
        # This built-in WebSocket client internally has recursive method calls of _fetch_messages method.
        # In this test, the method calls can result in the following error when giving a quite small buffer size.
        # RecursionError: maximum recursion depth exceeded while calling a Python object
        # (the default recursion depth in Python is 1500)
        # Since the default buffer size is set to 1024, and it's enough to prevent the same situation happening,
        # we believe that the same situation never happens in the production usage.
        sys.setrecursionlimit(10000)

        try:
            buffer_size_list = [1024, 9000, 35, 49] + list([randint(16, 128) for _ in range(10)])
            for buffer_size in buffer_size_list:
                self.reset_server_state()

                received_messages = []
                received_socket_mode_requests = []

                def message_handler(message):
                    self.logger.info(f"Raw Message: {message}")
                    time.sleep(randint(50, 200) / 1000)
                    received_messages.append(message)

                def socket_mode_request_handler(client: BaseSocketModeClient, request: SocketModeRequest):
                    self.logger.info(f"Socket Mode Request: {request}")
                    time.sleep(randint(50, 200) / 1000)
                    received_socket_mode_requests.append(request)

                self.logger.info(f"Started testing with buffer size: {buffer_size}")
                client = SocketModeClient(
                    app_token="xapp-A111-222-xyz",
                    web_client=self.web_client,
                    on_message_listeners=[message_handler],
                    receive_buffer_size=buffer_size,
                    auto_reconnect_enabled=False,
                    trace_enabled=True,
                )
                try:
                    client.socket_mode_request_listeners.append(socket_mode_request_handler)
                    client.wss_uri = "ws://0.0.0.0:3011/link"
                    client.connect()
                    self.assertTrue(client.is_connected())
                    time.sleep(2)  # wait for the message receiver

                    repeat = 2
                    for _ in range(repeat):
                        client.send_message("foo")
                        client.send_message("bar")
                        client.send_message("baz")
                    self.assertTrue(client.is_connected())

                    expected = socket_mode_envelopes + [socket_mode_hello_message] + ["foo", "bar", "baz"] * repeat
                    expected.sort()

                    count = 0
                    while count < 5 and len(received_messages) < len(expected):
                        time.sleep(0.1)
                        self.logger.debug(f"Received messages: {len(received_messages)}")
                        count += 0.1

                    received_messages.sort()
                    self.assertEqual(len(received_messages), len(expected))
                    self.assertEqual(received_messages, expected)

                    self.assertEqual(len(socket_mode_envelopes), len(received_socket_mode_requests))
                finally:
                    client.close()
                self.logger.info(f"Passed with buffer size: {buffer_size}")

        finally:
            # Restore the default value
            sys.setrecursionlimit(default_recursion_limit)

        self.logger.info(f"Passed with buffer size: {buffer_size_list}")

    def test_send_message_while_disconnection(self):
        try:
            self.reset_server_state()
            client = SocketModeClient(
                app_token="xapp-A111-222-xyz",
                web_client=self.web_client,
                auto_reconnect_enabled=False,
                trace_enabled=True,
            )
            client.wss_uri = "ws://0.0.0.0:3011/link"
            client.connect()
            time.sleep(1)  # wait for the connection
            client.send_message("foo")

            client.disconnect()
            time.sleep(1)  # wait for the connection
            with pytest.raises(SlackClientNotConnectedError):
                client.send_message("foo")

            client.connect()
            time.sleep(1)  # wait for the connection
            client.send_message("foo")
        finally:
            client.close()

    def test_close_reaps_current_session_runner(self):
        # Regression for #1873: close() must reap current_session_runner without hanging.
        client = SocketModeClient(
            app_token="xapp-A111-222-xyz",
            web_client=self.web_client,
            auto_reconnect_enabled=False,
            trace_enabled=True,
        )
        try:
            client.wss_uri = "ws://0.0.0.0:3011/link"
            client.connect()
            self.assertTrue(client.is_connected())
            time.sleep(1)

            client.close()

            self.assertFalse(client.current_session_runner.is_alive())
            self.assertFalse(client.current_app_monitor.is_alive())
            self.assertFalse(client.message_processor.is_alive())
        finally:
            client.close()

    def test_close_after_reconnect_does_not_hang(self):
        client = SocketModeClient(
            app_token="xapp-A111-222-xyz",
            web_client=self.web_client,
            auto_reconnect_enabled=False,
        )
        stale_state = client.current_session_state
        try:
            client.wss_uri = "ws://0.0.0.0:3011/link"
            client.connect()
            time.sleep(1)
            client.disconnect()
            time.sleep(1)

            stale_state = client.current_session_state
            with patch("slack_sdk.socket_mode.builtin.client.ConnectionState", SlowConnectionState):
                client.connect()
            time.sleep(1)

            closer = Thread(target=client.close, daemon=True)
            closer.start()
            closer.join(15)

            self.assertFalse(closer.is_alive(), "close() hung joining current_session_runner")
        finally:
            stale_state.terminated = True
            client.close()
