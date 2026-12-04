import threading
import unittest

from slack_sdk.rtm_v2 import RTMClient
from slack_sdk import errors as e
from tests.rtm.mock_web_api_server import (
    setup_mock_web_api_server,
    cleanup_mock_web_api_server,
)
from tests.slack_sdk.socket_mode.mock_socket_mode_server import start_socket_mode_server, stop_socket_mode_server


class TestRTMClient(unittest.TestCase):
    def setUp(self):
        setup_mock_web_api_server(self)
        self.rtm = RTMClient(
            token="xoxp-1234",
            base_url=self.thread.server_url,
            auto_reconnect_enabled=False,
        )

    def tearDown(self):
        self.rtm.close()
        cleanup_mock_web_api_server(self)

    def running_threads(self):
        runners = (self.rtm.current_session_runner, self.rtm.current_app_monitor, self.rtm.message_processor)
        return [runner.thread for runner in runners if runner.is_alive()]

    def assert_stopped(self, threads):
        for thread in threads:
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())

    def connect_to_mock_server(self):
        start_socket_mode_server(self)
        self.addCleanup(stop_socket_mode_server, self)
        self.rtm.bot_id = "B111"
        self.rtm.wss_uri = f"{self.sm_thread.server_url}/link"
        self.rtm.connect()

    def test_close_before_connect_stops_background_threads(self):
        threads = self.running_threads()

        self.rtm.close()

        self.assert_stopped(threads)

    def test_close_after_connect_stops_background_threads(self):
        self.connect_to_mock_server()
        self.assertTrue(self.rtm.is_connected())
        threads = self.running_threads()

        self.rtm.close()

        self.assertFalse(self.rtm.is_connected())
        self.assert_stopped(threads)

    def test_close_from_a_listener_thread_does_not_raise(self):
        threads = self.running_threads()

        self.rtm.message_workers.submit(self.rtm.close).result(timeout=5)

        self.assert_stopped(threads)

    def test_close_from_an_on_message_listener_does_not_raise(self):
        errors = []
        listener_done = threading.Event()

        def close_on_message(message):
            try:
                self.rtm.close()
            except Exception as e:
                errors.append(e)
            listener_done.set()

        self.rtm.on_message_listeners.append(close_on_message)
        self.connect_to_mock_server()
        threads = self.running_threads()

        self.rtm.send({"type": "ping"})

        self.assertTrue(listener_done.wait(timeout=5))
        self.assertEqual(errors, [])
        self.assert_stopped(threads)

    def test_run_on_returns_callback(self):
        def fn1(client, payload):
            pass

        @self.rtm.on("message")
        def fn2(client, payload):
            pass

        self.assertIsNotNone(fn1)
        self.assertIsNotNone(fn2)
        self.assertEqual(fn2.__name__, "fn2")

    def test_run_on_annotation_sets_callbacks(self):
        @self.rtm.on("message")
        def say_run_on(client, payload):
            pass

        self.assertTrue(len(self.rtm.message_listeners) == 2)

    def test_on_sets_callbacks(self):
        def say_on(client, payload):
            pass

        self.rtm.on("message")(say_on)
        self.assertTrue(len(self.rtm.message_listeners) == 2)

    def test_on_accepts_a_list_of_callbacks(self):
        def say_on(client, payload):
            pass

        def say_off(client, payload):
            pass

        self.rtm.on("message")(say_on)
        self.rtm.on("message")(say_off)
        self.assertEqual(len(self.rtm.message_listeners), 3)

    def test_on_raises_when_not_callable(self):
        invalid_callback = "a"

        with self.assertRaises(e.SlackClientError) as context:
            self.rtm.on("message")(invalid_callback)

        expected_error = "The listener 'a' is not a Callable (actual: str)"
        error = str(context.exception)
        self.assertIn(expected_error, error)

    def test_on_raises_when_kwargs_not_accepted(self):
        def invalid_cb():
            pass

        with self.assertRaises(e.SlackClientError) as context:
            self.rtm.on("message")(invalid_cb)

        error = str(context.exception)
        self.assertIn(
            "The listener 'invalid_cb' must accept two args: client, event (actual: )",
            error,
        )

    def test_send_over_websocket_raises_when_not_connected(self):
        with self.assertRaises(e.SlackClientError) as context:
            self.rtm.send(payload={})

        expected_error = "The RTM client is not connected to the Slack servers"
        error = str(context.exception)
        self.assertIn(expected_error, error)

    def test_start_raises_an_error_if_rtm_ws_url_is_not_returned(self):
        with self.assertRaises(e.SlackApiError) as context:
            RTMClient(token="xoxp-1234", auto_reconnect_enabled=False).start()

        expected_error = (
            "The request to the Slack API failed. (url: https://slack.com/api/auth.test)\n"
            "The server responded with: {'ok': False, 'error': 'invalid_auth'}"
        )
        self.assertIn(expected_error, str(context.exception))
