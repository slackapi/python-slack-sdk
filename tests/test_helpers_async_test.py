import asyncio
import unittest

from tests.helpers import async_test


class TestAsyncTest(unittest.TestCase):
    def test_set_up_test_and_tear_down_share_one_loop_that_is_closed_afterwards(self):
        loops = []

        class Sample(unittest.TestCase):
            @async_test
            async def setUp(self):
                loops.append(asyncio.get_running_loop())

            @async_test
            async def test_sample(self):
                loops.append(asyncio.get_running_loop())

            @async_test
            async def tearDown(self):
                loops.append(asyncio.get_running_loop())

        result = unittest.TestResult()
        Sample("test_sample").run(result)

        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        self.assertEqual(len(loops), 3)
        self.assertTrue(all(loop is loops[0] for loop in loops))
        self.assertTrue(loops[0].is_closed())

    def test_each_test_gets_its_own_loop(self):
        loops = []

        class Sample(unittest.TestCase):
            @async_test
            async def test_sample(self):
                loops.append(asyncio.get_running_loop())

        for _ in range(2):
            Sample("test_sample").run(unittest.TestResult())

        self.assertEqual(len(loops), 2)
        self.assertIsNot(loops[0], loops[1])
