import os
import sqlite3
import tempfile
import unittest

from slack_sdk.oauth.state_store.sqlite3 import SQLite3OAuthStateStore
from tests.helpers import record_return_values


class TestSQLite3(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = os.path.join(directory.name, "test.db")

    def test_instance(self):
        store = SQLite3OAuthStateStore(
            database=self.database,
            expiration_seconds=10,
        )
        self.assertIsNotNone(store)

    def test_issue_and_consume(self):
        store = SQLite3OAuthStateStore(
            database=self.database,
            expiration_seconds=10,
        )
        state = store.issue()
        result = store.consume(state)
        self.assertTrue(result)
        result = store.consume(state)
        self.assertFalse(result)

    def test_consume_on_existing_database(self):
        state = SQLite3OAuthStateStore(database=self.database, expiration_seconds=10).issue()

        restarted = SQLite3OAuthStateStore(database=self.database, expiration_seconds=10)

        self.assertTrue(restarted.consume(state))

    def test_closes_every_connection(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        store = SQLite3OAuthStateStore(database=f"{directory.name}/test.db", expiration_seconds=10)

        with record_return_values(sqlite3, "connect") as connections:
            store.consume(store.issue())

        self.assertGreater(len(connections), 0)
        for connection in connections:
            with self.assertRaises(sqlite3.ProgrammingError):
                connection.execute("select 1")
