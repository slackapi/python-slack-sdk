import tempfile
import unittest

from slack_sdk.oauth.state_store import FileOAuthStateStore


class TestFile(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base_dir = directory.name

    def test_instance(self):
        store = FileOAuthStateStore(base_dir=self.base_dir, expiration_seconds=10)
        self.assertIsNotNone(store)

    def test_issue_and_consume(self):
        store = FileOAuthStateStore(base_dir=self.base_dir, expiration_seconds=10)
        state = store.issue()
        result = store.consume(state)
        self.assertTrue(result)
        result = store.consume(state)
        self.assertFalse(result)

    def test_kwargs(self):
        store = FileOAuthStateStore(base_dir=self.base_dir, expiration_seconds=10)
        store.issue(foo=123, bar="baz")
