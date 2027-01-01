import itertools
import logging
import socket
import ssl
import struct
import time
import unittest
from unittest.mock import MagicMock, patch, sentinel
from threading import Event, Thread, local

from slack_sdk import WebClient
from slack_sdk.socket_mode import SocketModeClient
from slack_sdk.socket_mode.builtin.connection import Connection, ConnectionState
from slack_sdk.socket_mode.builtin.frame_header import FrameHeader
from slack_sdk.socket_mode.builtin.internals import (
    _generate_sec_websocket_key,
    _to_readable_opcode,
    _build_data_frame_for_sending,
    _parse_connect_response,
    _use_or_create_ssl_context,
)
from slack_sdk.web.legacy_client import LegacyWebClient
from .mock_web_api_handler import MockHandler
from tests.mock_web_api_server import setup_mock_web_api_server, cleanup_mock_web_api_server


def connect_without_network(connection):
    connection.sock = MagicMock()
    connection.sock.recv.side_effect = socket.timeout


class TestBuiltin(unittest.TestCase):
    logger = logging.getLogger(__name__)

    def setUp(self):
        setup_mock_web_api_server(self, MockHandler)
        self.web_client = WebClient(
            token="xoxb-api_test",
            base_url=self.thread.server_url,
        )

    def tearDown(self):
        cleanup_mock_web_api_server(self)

    # ----------------------------------
    # SocketModeClient

    def test_init_close(self):
        on_message_listeners = [lambda message: None]
        client = SocketModeClient(app_token="xapp-A111-222-xyz", on_message_listeners=on_message_listeners)
        try:
            self.assertIsNotNone(client)
            self.assertFalse(client.is_connected())
            self.assertIsNone(client.session_id())  # not yet connected
        finally:
            client.close()

    def test_debug_message_follows_the_effective_log_level(self):
        parent = logging.getLogger(f"{__name__}.debug_guard")
        logger = logging.getLogger(f"{__name__}.debug_guard.client")
        client = SocketModeClient(app_token="xapp-A111-222-xyz", logger=logger)
        try:
            with patch("slack_sdk.socket_mode.builtin.client.debug_redacted_message_string") as redact:
                parent.setLevel(logging.INFO)
                client._on_message("{}")
                redact.assert_not_called()

                parent.setLevel(logging.DEBUG)
                client._on_message("{}")
                redact.assert_called_once_with("{}")
        finally:
            parent.setLevel(logging.NOTSET)
            client.close()

    def test_issue_new_wss_url(self):
        client = SocketModeClient(
            app_token="xapp-A111-222-xyz",
            web_client=self.web_client,
        )
        self.addCleanup(client.close)
        url = client.issue_new_wss_url()
        self.assertTrue(url.startswith("ws://"))

        legacy_client = LegacyWebClient(token="xoxb-api_test", base_url=self.thread.server_url)
        response = legacy_client.apps_connections_open(app_token="xapp-A111-222-xyz")
        self.assertIsNotNone(response["url"])

    def test_connect_to_new_endpoint(self):
        client = SocketModeClient(
            app_token="xapp-A111-222-xyz",
            web_client=self.web_client,
        )
        self.addCleanup(client.close)
        client.connect_to_new_endpoint()
        self.assertFalse(client.is_connected())

    def test_reconnect_does_not_reuse_the_failed_receive_thread(self):
        # Model a TLS read error that stays with the calling thread, even on a healthy socket.
        errors = local()
        disconnected, delivered = Event(), Event()

        def broken_read(size):
            errors.broken = True
            raise BrokenPipeError()

        def healthy_read(size):
            if getattr(errors, "broken", False):
                raise BrokenPipeError()
            if delivered.is_set():
                raise socket.timeout()
            return b"\x81\x02{}"

        first, second = MagicMock(), MagicMock()
        first.recv.side_effect = broken_read
        first.close.side_effect = disconnected.set
        second.recv.side_effect = healthy_read
        sockets = iter([first, second])

        def connect(connection):
            connection.sock = next(sockets)

        client = SocketModeClient(
            app_token="test",
            web_client=self.web_client,
            auto_reconnect_enabled=False,
            on_message_listeners=[lambda message: delivered.set()],
        )
        self.addCleanup(client.close)
        client.wss_uri = "wss://example.com/"
        with patch.object(Connection, "connect", connect):
            client.connect()
            self.assertTrue(disconnected.wait(timeout=3))
            client.connect()
            self.assertTrue(delivered.wait(timeout=3), "the new connection should deliver its first frame")

    def test_raising_error_listener_retires_the_failed_session(self):
        for trace in (False, True):
            with self.subTest(trace=trace):
                closed = Event()
                sock = MagicMock()
                sock.recv.side_effect = BrokenPipeError()
                sock.close.side_effect = closed.set
                listener = MagicMock(side_effect=RuntimeError("listener failed"))

                def connect(connection):
                    connection.sock = sock

                client = SocketModeClient(
                    app_token="test",
                    web_client=self.web_client,
                    trace_enabled=trace,
                    auto_reconnect_enabled=False,
                    on_error_listeners=[listener],
                )
                client.wss_uri = "wss://example.com/"
                try:
                    with patch.object(Connection, "connect", connect):
                        client.connect()
                        self.assertTrue(closed.wait(timeout=3), "the failed socket must not be retried")
                    self.assertTrue(client.current_session_state.terminated)
                    listener.assert_called_once()
                    sock.recv.assert_called_once()
                finally:
                    client.close()

    def test_close_from_receive_error_listener(self):
        closed = Event()

        def close_client(error):
            client.close()
            closed.set()

        client = SocketModeClient(
            app_token="test", web_client=self.web_client, auto_reconnect_enabled=False, on_error_listeners=[close_client]
        )
        client.wss_uri = "wss://example.com/"

        def connect(connection):
            connection.sock = MagicMock()
            connection.sock.recv.side_effect = BrokenPipeError()

        with patch.object(Connection, "connect", connect):
            client.connect()
            self.assertTrue(closed.wait(timeout=3), "close must not join its own receive thread")
        self.assertFalse(client.is_connected())
        self.assertFalse(client.current_session_runner.is_alive())

    def test_overlapping_connect_retires_the_session_that_finished_first(self):
        client = SocketModeClient(app_token="test", web_client=self.web_client, auto_reconnect_enabled=False)
        client.wss_uri = "wss://example.com/"
        started, release = Event(), Event()

        def connect(connection):
            if not started.is_set():
                started.set()
                release.wait(timeout=5)
            connect_without_network(connection)

        slow = Thread(target=client.connect, daemon=True)
        self.addCleanup(client.close)
        with patch.object(Connection, "connect", connect):
            slow.start()
            try:
                self.assertTrue(started.wait(timeout=2))
                client.connect()
                previous, state = client.current_session, client.current_session_state
                self.addCleanup(previous.close)
            finally:
                release.set()
                slow.join(timeout=2)
        self.assertFalse(slow.is_alive())
        self.assertIsNot(previous, client.current_session)
        self.assertTrue(state.terminated)
        self.assertFalse(previous.is_active())
        self.assertTrue(client.is_connected())

    def test_close_during_reconnect_leaves_no_live_session(self):
        client = SocketModeClient(app_token="xapp-A111-222-xyz", web_client=self.web_client)
        reconnecting, release = Event(), Event()

        def slow_issue_new_wss_url():
            reconnecting.set()
            release.wait()
            return "wss://example.com/"

        reconnect = Thread(target=client.connect_to_new_endpoint, daemon=True)
        try:
            with patch.object(client, "issue_new_wss_url", side_effect=slow_issue_new_wss_url):
                with patch.object(Connection, "connect", connect_without_network):
                    reconnect.start()
                    self.assertTrue(reconnecting.wait(timeout=2))
                    client.close()
                    release.set()
                    reconnect.join(timeout=2)

            self.assertFalse(reconnect.is_alive())
            self.assertFalse(client.is_connected())
            self.assertFalse(client.current_app_monitor.is_alive())
        finally:
            release.set()
            client.disconnect()
            client.current_app_monitor.shutdown()

    def test_close_before_monitor_starts_leaves_no_monitor(self):
        client = SocketModeClient(app_token="xapp-A111-222-xyz", web_client=self.web_client)
        client.wss_uri = "wss://example.com/"
        start_monitor = client.current_app_monitor.start
        closer = Thread(target=client.close, daemon=True)

        def close_then_start_monitor():
            closer.start()
            closer.join(timeout=1)
            return start_monitor()

        try:
            with patch.object(client.current_app_monitor, "start", side_effect=close_then_start_monitor):
                with patch.object(Connection, "connect", connect_without_network):
                    client.connect()
            closer.join(timeout=5)

            self.assertFalse(closer.is_alive())
            self.assertFalse(client.is_connected())
            self.assertFalse(client.current_app_monitor.is_alive())
        finally:
            client.disconnect()
            client.current_app_monitor.shutdown()

    def test_enqueue_message(self):
        client = SocketModeClient(
            app_token="xapp-A111-222-xyz",
            web_client=self.web_client,
            on_message_listeners=[lambda message: None],
        )
        self.addCleanup(client.close)
        client.enqueue_message("hello")
        client.process_message()

        client.enqueue_message(
            """{"type":"hello","num_connections":1,"debug_info":{"host":"applink-111-222","build_number":10,"approximate_connection_time":18060},"connection_info":{"app_id":"A111"}}"""
        )
        client.process_message()

    def test_client_with_ssl(self):
        self.web_client.ssl = sentinel.ssl_context
        client = SocketModeClient(
            app_token="xapp-A111-222-xyz",
            web_client=self.web_client,
        )
        self.addCleanup(client.close)
        self.assertEqual(client.web_client.ssl, sentinel.ssl_context)

    # ----------------------------------
    # Connection

    def test_connection_init(self):
        conn = Connection(url="0.0.0.0", logger=self.logger)
        self.assertFalse(conn.is_active())
        state = ConnectionState()

        def run():
            conn.run_until_completion(state)

        t = Thread(target=run)
        t.start()

        time.sleep(0.5)
        state.terminated = True
        t.join(timeout=5)

        self.assertIsNotNone(conn)

    def test_check_state_disconnects_when_no_pong_arrives(self):
        conn = Connection(url="wss://example.com", logger=self.logger, ping_interval=1)
        sock = MagicMock()
        conn.sock = sock
        with patch("slack_sdk.socket_mode.builtin.connection.time") as mock_time:
            mock_time.time.return_value = 1000.0
            conn.check_state()
            self.assertIsNotNone(conn.sock)
            mock_time.time.return_value = 1005.0
            conn.check_state()
        self.assertIsNone(conn.sock)
        sock.close.assert_called_once()
        self.assertIsNone(conn.last_ping_pong_time)

    def test_check_state_uses_last_pong_over_first_ping(self):
        conn = Connection(url="wss://example.com", logger=self.logger, ping_interval=1)
        conn.sock = MagicMock()
        with patch("slack_sdk.socket_mode.builtin.connection.time") as mock_time:
            mock_time.time.return_value = 1000.0
            conn.check_state()
            conn.last_ping_pong_time = 1003.0
            mock_time.time.return_value = 1005.0
            conn.check_state()
        self.assertIsNotNone(conn.sock)

    def test_concurrent_disconnect_raises_nothing(self):
        conn = Connection(url="wss://example.com", logger=self.logger)
        sock = MagicMock()
        conn.sock = sock
        errors = []

        def disconnect_and_record_errors():
            try:
                conn.disconnect()
            except Exception as e:
                errors.append(e)

        racer = Thread(target=disconnect_and_record_errors)

        def close_while_racer_waits():
            racer.start()
            time.sleep(0.1)

        sock.close.side_effect = close_while_racer_waits
        conn.disconnect()
        racer.join(timeout=1)
        self.assertEqual(errors, [])
        self.assertIsNone(conn.sock)

    def test_run_until_completion_returns_once_disconnected(self):
        conn = Connection(url="wss://example.com", logger=self.logger)
        conn.sock = MagicMock()
        conn.sock.recv.side_effect = socket.timeout
        state = ConnectionState()
        runner = Thread(target=conn.run_until_completion, args=(state,), daemon=True)
        runner.start()

        conn.disconnect()
        runner.join(timeout=2)

        self.assertFalse(runner.is_alive())
        self.assertTrue(state.terminated)

    # ----------------------------------
    # FrameHeader

    def test_frame_header(self):
        fh = FrameHeader(0x1)
        self.assertIsNotNone(fh)

    # ----------------------------------
    # internals

    def test_generate_sec_websocket_key(self):
        key = _generate_sec_websocket_key()
        self.assertEqual(len(key), 24)

    def test_to_readable_opcode(self):
        res = _to_readable_opcode(FrameHeader.OPCODE_PONG)
        self.assertEqual(res, "pong")

    def test_build_data_frame_for_sending(self):
        res = _build_data_frame_for_sending("hello!", FrameHeader.OPCODE_TEXT)
        self.assertIsNotNone(res)

    def test_build_data_frame_for_sending_with_16_bit_length(self):
        payload = b"a" * 65535
        frame = _build_data_frame_for_sending(payload, FrameHeader.OPCODE_TEXT)
        self.assertEqual(frame[1], 0b10000000 | 126)
        self.assertEqual(struct.unpack("!H", frame[2:4])[0], 65535)
        self.assertEqual(_unmask(mask_key=frame[4:8], data=frame[8:]), payload)

    def test_build_data_frame_for_sending_with_64_bit_length(self):
        payload = b"a" * 65536
        frame = _build_data_frame_for_sending(payload, FrameHeader.OPCODE_TEXT)
        self.assertEqual(frame[1], 0b10000000 | 127)
        self.assertEqual(struct.unpack("!Q", frame[2:10])[0], 65536)
        self.assertEqual(_unmask(mask_key=frame[10:14], data=frame[14:]), payload)

    def test_parse_connect_response(self):
        sock = socket.socket()
        try:
            sock.connect(("127.0.0.1", self.thread.port))
            sock.send(f"CONNECT 127.0.0.1:{self.thread.port} HTTP/1.0\r\n\r\n".encode("utf-8"))
            status, text = _parse_connect_response(sock)
            self.assertEqual(status, 200)
            self.assertEqual(text, "HTTP/1.1 200 Connection established")
        finally:
            sock.close()

    def test_creating_ssl_context(self):
        ssl_context = _use_or_create_ssl_context(None)
        self.assertTrue(isinstance(ssl_context, ssl.SSLContext))

    def test_using_supplied_ssl_context(self):
        ssl_context = _use_or_create_ssl_context(sentinel.ssl_context)
        self.assertEqual(ssl_context, sentinel.ssl_context)


def _unmask(mask_key: bytes, data: bytes) -> bytes:
    return bytes(byte ^ mask for byte, mask in zip(data, itertools.cycle(mask_key)))
