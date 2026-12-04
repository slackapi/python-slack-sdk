import threading
import unittest

from slack_sdk.socket_mode.interval_runner import IntervalRunner


class TestIntervalRunner(unittest.TestCase):
    def test_shutdown_stops_the_thread(self):
        runner = IntervalRunner(lambda: None, 0.01).start()
        thread = runner.thread

        runner.shutdown()

        self.assertFalse(thread.is_alive())

    def test_shutdown_from_its_own_target_does_not_raise(self):
        errors = []
        stopped = threading.Event()

        def shut_itself_down():
            try:
                runner.shutdown()
            except Exception as e:
                errors.append(e)
            stopped.set()

        runner = IntervalRunner(shut_itself_down, 0.01)
        thread = runner.thread
        runner.start()

        self.assertTrue(stopped.wait(timeout=5))
        self.assertEqual(errors, [])
        thread.join(timeout=5)
        self.assertFalse(thread.is_alive())
