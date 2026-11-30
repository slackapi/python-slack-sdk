import os
import tempfile
import unittest

from slack_sdk.oauth.installation_store import Installation
from slack_sdk.oauth.installation_store.async_cacheable_installation_store import (
    AsyncCacheableInstallationStore,
)
from slack_sdk.oauth.installation_store.file import FileInstallationStore
from slack_sdk.oauth.installation_store.sqlite3 import SQLite3InstallationStore
from tests.helpers import async_test


def build_installation(*, user_id: str, bot_token: str, team_id: str = "T111") -> Installation:
    return Installation(
        app_id="A111",
        enterprise_id="E111",
        team_id=team_id,
        user_id=user_id,
        bot_id="B111",
        bot_token=bot_token,
        bot_scopes=["chat:write"],
        bot_user_id="UB111",
    )


class TestCacheable(unittest.TestCase):
    @async_test
    async def test_save_and_find(self):
        sqlite3_store = SQLite3InstallationStore(database="logs/cacheable.db", client_id="111.222")
        sqlite3_store.init()
        store = AsyncCacheableInstallationStore(sqlite3_store)

        installation = Installation(
            app_id="A111",
            enterprise_id="E111",
            team_id="T111",
            user_id="U111",
            bot_id="B111",
            bot_token="xoxb-111",
            bot_scopes=["chat:write"],
            bot_user_id="U222",
        )
        await store.async_save(installation)

        bot = await store.async_find_bot(enterprise_id="E111", team_id="T111")
        self.assertIsNotNone(bot)

        os.remove("logs/cacheable.db")

        bot = await sqlite3_store.async_find_bot(enterprise_id="E111", team_id="T111")
        self.assertIsNone(bot)
        bot = await store.async_find_bot(enterprise_id="E111", team_id="T111")
        self.assertIsNotNone(bot)

    @async_test
    async def test_save_and_find_token_rotation(self):
        sqlite3_store = SQLite3InstallationStore(database="logs/cacheable.db", client_id="111.222")
        sqlite3_store.init()
        store = AsyncCacheableInstallationStore(sqlite3_store)

        installation = Installation(
            app_id="A111",
            enterprise_id="E111",
            team_id="T111",
            user_id="U111",
            bot_id="B111",
            bot_token="xoxb-initial",
            bot_scopes=["chat:write"],
            bot_user_id="U222",
            bot_refresh_token="xoxe-1-initial",
            bot_token_expires_in=43200,
        )
        await store.async_save(installation)

        bot = await store.async_find_bot(enterprise_id="E111", team_id="T111")
        self.assertIsNotNone(bot)
        self.assertEqual(bot.bot_refresh_token, "xoxe-1-initial")

        installation = Installation(
            app_id="A111",
            enterprise_id="E111",
            team_id="T111",
            user_id="U111",
            bot_id="B111",
            bot_token="xoxb-refreshed",
            bot_scopes=["chat:write"],
            bot_user_id="U222",
            bot_refresh_token="xoxe-1-refreshed",
            bot_token_expires_in=43200,
        )
        await store.async_save(installation)

        bot = await store.async_find_bot(enterprise_id="E111", team_id="T111")
        self.assertIsNotNone(bot)
        self.assertEqual(bot.bot_refresh_token, "xoxe-1-refreshed")

        os.remove("logs/cacheable.db")

        bot = await sqlite3_store.async_find_bot(enterprise_id="E111", team_id="T111")
        self.assertIsNone(bot)
        bot = await store.async_find_bot(enterprise_id="E111", team_id="T111")
        self.assertIsNotNone(bot)

    @async_test
    async def test_save_evicts_stale_installations(self):
        base_dir = tempfile.TemporaryDirectory()
        self.addCleanup(base_dir.cleanup)
        file_store = FileInstallationStore(base_dir=base_dir.name, client_id="111.222")
        store = AsyncCacheableInstallationStore(file_store)

        await store.async_save(build_installation(user_id="U111", bot_token="xoxb-initial"))
        await store.async_find_installation(enterprise_id="E111", team_id="T111")
        await store.async_find_installation(enterprise_id="E111", team_id="T111", user_id="U111")

        await store.async_save(build_installation(user_id="U111", bot_token="xoxb-refreshed"))
        i = await store.async_find_installation(enterprise_id="E111", team_id="T111")
        self.assertEqual(i.bot_token, "xoxb-refreshed")
        i = await store.async_find_installation(enterprise_id="E111", team_id="T111", user_id="U111")
        self.assertEqual(i.bot_token, "xoxb-refreshed")

        await store.async_save(build_installation(user_id="U222", bot_token="xoxb-u222"))
        i = await store.async_find_installation(enterprise_id="E111", team_id="T111", user_id="U111")
        self.assertEqual(i.bot_token, "xoxb-u222")

    @async_test
    async def test_save_bot_evicts_stale_installations(self):
        base_dir = tempfile.TemporaryDirectory()
        self.addCleanup(base_dir.cleanup)
        file_store = FileInstallationStore(base_dir=base_dir.name, client_id="111.222")
        store = AsyncCacheableInstallationStore(file_store)

        await store.async_save(build_installation(user_id="U111", bot_token="xoxb-initial"))
        await store.async_find_installation(enterprise_id="E111", team_id="T111", user_id="U111")
        await store.async_save(build_installation(user_id="U111", bot_token="xoxb-other-team", team_id="T1111"))
        await store.async_find_installation(enterprise_id="E111", team_id="T1111", user_id="U111")

        await store.async_save_bot(build_installation(user_id="U111", bot_token="xoxb-refreshed").to_bot())
        i = await store.async_find_installation(enterprise_id="E111", team_id="T111", user_id="U111")
        self.assertEqual(i.bot_token, "xoxb-refreshed")
        self.assertIn("E111-T1111-U111", store.cached_installations)
